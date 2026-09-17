"""
OneBuk / IAECLS — Standalone Knowledge Pack (.pkg) Compiler & Store (Phase 6.1)
===========================================================================
Encapsulates ingested DocumentTree ASTs, normalized formulas, tables, figures,
provenance, and concept graphs into standalone, portable SQLite .pkg database bundles.
Features:
1. Complete structural provenance (Chapters, Sections, Blocks, Formulas, Tables, Figures).
2. SQLite FTS5 lexical index with equation tokenization for sub-millisecond retrieval.
3. Strict SQLite schema with WAL mode, foreign keys, and integrity verification.
4. Comprehensive versioning metadata (pack_id, schema_version, source_hash, extractor_version).
5. Binary dense embedding store (float32 BLOBs) prepared for Phase 6.2.
6. Portable and zero-copy read performance on edge devices (Raspberry Pi 4) and workstations.
"""

import json
import re
import sqlite3
import struct
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple, Set

from backend.core.document_schema import (
    DocumentTree, ChapterNode, SectionNode, ConceptBlockNode,
    BlockType, FormulaNode, TableNode, FigureNode, BoundingBox
)

SCHEMA_VERSION = "6.1.0"
EXTRACTOR_VERSION = "6.1.0"
CHUNKING_VERSION = "6.1.0"


def re_sanitize_fts_query(query: str) -> str:
    """Sanitizes raw natural language queries for safe SQLite FTS5 matching."""
    clean_tokens = [re.sub(r'[^\w_]', '', t) for t in query.split() if re.sub(r'[^\w_]', '', t)]
    if not clean_tokens:
        return '""'
    return " OR ".join(f'"{t}"*' for t in clean_tokens)


class KnowledgePackCompiler:
    """
    Compiles a DocumentTree AST and optional concept graph into a standalone .pkg SQLite file.
    """

    @staticmethod
    def _create_schema(conn: sqlite3.Connection) -> None:
        """Initializes tables, foreign keys, and FTS5 indices in the .pkg file."""
        cursor = conn.cursor()

        # Metadata table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS pack_metadata (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
        """)

        # Structural hierarchy: Chapters
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS chapters (
                chapter_id TEXT PRIMARY KEY,
                chapter_number INTEGER NOT NULL,
                title TEXT NOT NULL,
                summary TEXT,
                start_page INTEGER,
                end_page INTEGER
            );
        """)

        # Sections
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sections (
                section_id TEXT PRIMARY KEY,
                chapter_id TEXT NOT NULL,
                section_number TEXT NOT NULL,
                title TEXT NOT NULL,
                start_page INTEGER,
                end_page INTEGER,
                FOREIGN KEY(chapter_id) REFERENCES chapters(chapter_id)
            );
        """)

        # Chunks / Content Blocks
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS chunks (
                block_id TEXT PRIMARY KEY,
                section_id TEXT NOT NULL,
                chapter_id TEXT NOT NULL,
                block_type TEXT NOT NULL,
                concept_id TEXT,
                title TEXT,
                content TEXT NOT NULL,
                difficulty_estimate REAL DEFAULT 1.0,
                start_page INTEGER,
                end_page INTEGER,
                reading_order INTEGER DEFAULT 0,
                bbox_json TEXT,
                keywords_json TEXT,
                embedding_blob BLOB,
                embedding_bytes BLOB,
                FOREIGN KEY(section_id) REFERENCES sections(section_id)
            );
        """)

        # Blocks alias/view table for explicit block-level queries
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS blocks (
                block_id TEXT PRIMARY KEY,
                section_id TEXT NOT NULL,
                chapter_id TEXT NOT NULL,
                block_type TEXT NOT NULL,
                reading_order INTEGER DEFAULT 0,
                page INTEGER DEFAULT 1,
                bbox_json TEXT,
                text TEXT NOT NULL,
                normalized_text TEXT,
                concept_id TEXT,
                FOREIGN KEY(section_id) REFERENCES sections(section_id)
            );
        """)

        # Formulas table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS formulas (
                formula_id TEXT PRIMARY KEY,
                block_id TEXT NOT NULL,
                latex TEXT NOT NULL,
                canonical_token TEXT NOT NULL,
                original TEXT,
                normalized TEXT,
                variables_json TEXT,
                page INTEGER DEFAULT 1,
                bbox_json TEXT,
                FOREIGN KEY(block_id) REFERENCES chunks(block_id)
            );
        """)

        # Formula index for backwards compatibility with earlier queries
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS formula_index (
                formula_id TEXT PRIMARY KEY,
                block_id TEXT NOT NULL,
                latex TEXT NOT NULL,
                canonical_token TEXT NOT NULL,
                variables_json TEXT,
                FOREIGN KEY(block_id) REFERENCES chunks(block_id)
            );
        """)

        # Tables
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tables (
                table_id TEXT PRIMARY KEY,
                block_id TEXT NOT NULL,
                caption TEXT,
                headers_json TEXT NOT NULL,
                rows_json TEXT NOT NULL,
                markdown_table TEXT NOT NULL,
                page INTEGER DEFAULT 1,
                bbox_json TEXT,
                FOREIGN KEY(block_id) REFERENCES chunks(block_id)
            );
        """)

        # Figures / Diagrams
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS figures (
                figure_id TEXT PRIMARY KEY,
                block_id TEXT NOT NULL,
                caption TEXT,
                image_uri TEXT,
                surrounding_text TEXT,
                page INTEGER DEFAULT 1,
                bbox_json TEXT,
                metadata_json TEXT,
                FOREIGN KEY(block_id) REFERENCES chunks(block_id)
            );
        """)

        # Provenance records
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS provenance (
                provenance_id TEXT PRIMARY KEY,
                block_id TEXT NOT NULL,
                source_document_hash TEXT NOT NULL,
                source_filename TEXT NOT NULL,
                page_number INTEGER NOT NULL,
                bbox_json TEXT,
                reading_order INTEGER DEFAULT 0,
                FOREIGN KEY(block_id) REFERENCES chunks(block_id)
            );
        """)

        # Full Text Search via FTS5
        cursor.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
                block_id UNINDEXED,
                title,
                content,
                formula_tokens,
                keywords,
                tokenize='unicode61 remove_diacritics 2'
            );
        """)

        # Concept graph nodes & edges
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS concept_graph_nodes (
                node_id TEXT PRIMARY KEY,
                concept_id TEXT NOT NULL,
                label TEXT NOT NULL,
                description TEXT,
                node_type TEXT
            );
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS concept_graph_edges (
                edge_id TEXT PRIMARY KEY,
                source_id TEXT NOT NULL,
                target_id TEXT NOT NULL,
                relation_type TEXT NOT NULL,
                weight REAL DEFAULT 1.0
            );
        """)

        conn.commit()

    @classmethod
    def compile(
        cls,
        document_tree: DocumentTree,
        output_pkg_path: Path,
        embeddings: Optional[Dict[str, List[float]]] = None,
        concept_nodes: Optional[List[Dict[str, Any]]] = None,
        concept_edges: Optional[List[Dict[str, Any]]] = None,
        embedding_metadata: Optional[Dict[str, Any]] = None
    ) -> Path:
        """
        Compiles the complete DocumentTree AST into the target SQLite .pkg bundle.
        """
        output_pkg_path = Path(output_pkg_path)
        output_pkg_path.parent.mkdir(parents=True, exist_ok=True)

        if output_pkg_path.exists():
            output_pkg_path.unlink()

        conn = sqlite3.connect(str(output_pkg_path))
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA synchronous = NORMAL;")

        cls._create_schema(conn)
        cursor = conn.cursor()

        # Count total elements
        all_blocks = document_tree.get_all_blocks()
        all_formulas = document_tree.get_all_formulas()
        all_tables = document_tree.get_all_tables()
        all_figures = document_tree.get_all_figures()

        # Write versioned metadata
        metadata = {
            "pack_id": document_tree.document_id,
            "pack_version": document_tree.version or "1.0.0",
            "schema_version": SCHEMA_VERSION,
            "source_document_hash": document_tree.source_hash or document_tree.hash_sha256,
            "source_filename": document_tree.source_filename or "document.pdf",
            "created_at": document_tree.created_at,
            "extractor_version": EXTRACTOR_VERSION,
            "chunking_version": CHUNKING_VERSION,
            "title": document_tree.title,
            "subject": document_tree.subject,
            "grade": document_tree.grade or document_tree.grade_level,
            "grade_level": document_tree.grade_level or document_tree.grade,
            "author": document_tree.author or document_tree.author_or_board,
            "author_or_board": document_tree.author_or_board or document_tree.author,
            "language": document_tree.language or "en",
            "total_pages": str(document_tree.total_pages or document_tree.page_count),
            "page_count": str(document_tree.page_count or document_tree.total_pages),
            "block_count": str(len(all_blocks)),
            "formula_count": str(len(all_formulas)),
            "table_count": str(len(all_tables)),
            "figure_count": str(len(all_figures))
        }

        # Embedding metadata
        if embedding_metadata:
            metadata["embedding_provider"] = str(embedding_metadata.get("provider", "fast_hash"))
            metadata["embedding_version"] = str(embedding_metadata.get("version", "1"))
            metadata["embedding_dimension"] = str(embedding_metadata.get("dimension", 256))
            metadata["embedding_dtype"] = str(embedding_metadata.get("dtype", "float32"))
        elif embeddings:
            metadata["embedding_provider"] = "fast_hash"
            metadata["embedding_version"] = "1"
            metadata["embedding_dimension"] = "256"
            metadata["embedding_dtype"] = "float32"

        for k, v in metadata.items():
            cursor.execute("INSERT INTO pack_metadata (key, value) VALUES (?, ?)", (k, v))

        # Write chapters, sections, chunks, formulas, tables, figures, provenance
        for ch in document_tree.chapters:
            cursor.execute("""
                INSERT INTO chapters (chapter_id, chapter_number, title, summary, start_page, end_page)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (ch.chapter_id, ch.chapter_number, ch.title, ch.summary, ch.page_range[0], ch.page_range[1]))

            for sec in ch.sections:
                cursor.execute("""
                    INSERT INTO sections (section_id, chapter_id, section_number, title, start_page, end_page)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (sec.section_id, ch.chapter_id, sec.section_number, sec.title, sec.page_range[0], sec.page_range[1]))

                for blk in sec.content_blocks:
                    bbox_json = blk.bbox.model_dump_json() if blk.bbox else None
                    keywords_json = json.dumps(blk.keywords)

                    # Encode dense embedding if provided
                    embedding_blob = None
                    if embeddings and blk.block_id in embeddings:
                        vec = embeddings[blk.block_id]
                        if hasattr(vec, "tolist"):
                            vec = vec.tolist()
                        if len(vec) != 256:
                            raise ValueError(f"Invalid embedding dimension for block {blk.block_id}: expected 256, got {len(vec)}")
                        embedding_blob = struct.pack(f"{len(vec)}f", *vec)
                        if len(embedding_blob) != 1024:
                            raise ValueError(f"Invalid embedding byte size for block {blk.block_id}: expected 1024 bytes, got {len(embedding_blob)}")

                    # Insert into chunks
                    cursor.execute("""
                        INSERT INTO chunks (
                            block_id, section_id, chapter_id, block_type, concept_id,
                            title, content, difficulty_estimate, start_page, end_page,
                            reading_order, bbox_json, keywords_json, embedding_blob, embedding_bytes
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        blk.block_id, sec.section_id, ch.chapter_id, blk.block_type.value,
                        blk.concept_id, blk.title or sec.title, blk.content,
                        blk.difficulty_estimate, blk.page_range[0], blk.page_range[1],
                        blk.reading_order, bbox_json, keywords_json, embedding_blob, embedding_blob
                    ))

                    # Insert into blocks
                    cursor.execute("""
                        INSERT INTO blocks (
                            block_id, section_id, chapter_id, block_type, reading_order,
                            page, bbox_json, text, normalized_text, concept_id
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        blk.block_id, sec.section_id, ch.chapter_id, blk.block_type.value,
                        blk.reading_order, blk.page_range[0], bbox_json, blk.content,
                        blk.normalized_text or blk.content, blk.concept_id
                    ))

                    # Insert provenance
                    prov = blk.provenance
                    prov_id = f"prov_{blk.block_id}"
                    cursor.execute("""
                        INSERT INTO provenance (
                            provenance_id, block_id, source_document_hash, source_filename,
                            page_number, bbox_json, reading_order
                        ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (
                        prov_id, blk.block_id,
                        prov.source_document_hash if prov else (document_tree.source_hash or document_tree.hash_sha256),
                        prov.source_filename if prov else (document_tree.source_filename or "document.pdf"),
                        prov.page_number if prov else blk.page_range[0],
                        bbox_json,
                        prov.reading_order if prov else blk.reading_order
                    ))

                    # Formula tokens for FTS5 indexing
                    formula_tokens_list = []
                    for f_idx, f in enumerate(blk.latex_formulas):
                        formula_tokens_list.append(f.canonical_token)
                        formula_tokens_list.extend(f.variables.keys())
                        formula_tokens_list.extend(f.variables.values())
                        formula_tokens_list.append(f.latex.replace("$", "").replace("\\", "").replace("{", "").replace("}", ""))
                        if f.normalized:
                            formula_tokens_list.append(f.normalized)

                        formula_unique_id = f"{blk.block_id}_{f.formula_id}_{f_idx}"

                        # Insert into formulas
                        cursor.execute("""
                            INSERT OR REPLACE INTO formulas (
                                formula_id, block_id, latex, canonical_token, original,
                                normalized, variables_json, page, bbox_json
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """, (
                            formula_unique_id, blk.block_id, f.latex, f.canonical_token,
                            f.original, f.normalized, json.dumps(f.variables),
                            f.page or blk.page_range[0],
                            f.bbox.model_dump_json() if f.bbox else bbox_json
                        ))

                        # Insert into legacy formula_index
                        cursor.execute("""
                            INSERT OR REPLACE INTO formula_index (
                                formula_id, block_id, latex, canonical_token, variables_json
                            ) VALUES (?, ?, ?, ?, ?)
                        """, (
                            formula_unique_id, blk.block_id, f.latex, f.canonical_token,
                            json.dumps(f.variables)
                        ))

                    # Tables
                    for t_idx, tbl in enumerate(blk.tables):
                        t_id = f"{blk.block_id}_{tbl.table_id}_{t_idx}"
                        cursor.execute("""
                            INSERT OR REPLACE INTO tables (
                                table_id, block_id, caption, headers_json, rows_json,
                                markdown_table, page, bbox_json
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """, (
                            t_id, blk.block_id, tbl.caption,
                            json.dumps(tbl.headers), json.dumps(tbl.rows),
                            tbl.markdown_table, tbl.page or blk.page_range[0],
                            tbl.bbox.model_dump_json() if tbl.bbox else bbox_json
                        ))

                    # Figures
                    for fig_idx, fig in enumerate(blk.figures):
                        fig_u_id = f"{blk.block_id}_{fig.figure_id}_{fig_idx}"
                        cursor.execute("""
                            INSERT OR REPLACE INTO figures (
                                figure_id, block_id, caption, image_uri, surrounding_text,
                                page, bbox_json, metadata_json
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """, (
                            fig_u_id, blk.block_id, fig.caption, fig.image_uri,
                            fig.surrounding_text, fig.page or blk.page_range[0],
                            fig.bbox.model_dump_json() if fig.bbox else bbox_json,
                            json.dumps(fig.metadata)
                        ))

                    formula_tokens_str = " ".join(set(formula_tokens_list))

                    # Insert into FTS5 virtual table
                    cursor.execute("""
                        INSERT INTO chunks_fts (block_id, title, content, formula_tokens, keywords)
                        VALUES (?, ?, ?, ?, ?)
                    """, (
                        blk.block_id,
                        blk.title or sec.title,
                        blk.content,
                        formula_tokens_str,
                        " ".join(blk.keywords)
                    ))

        # Write concept graph nodes & edges if provided
        if concept_nodes:
            for node in concept_nodes:
                cursor.execute("""
                    INSERT INTO concept_graph_nodes (node_id, concept_id, label, description, node_type)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    node.get("node_id"), node.get("concept_id"),
                    node.get("label", ""), node.get("description", ""),
                    node.get("node_type", "CONCEPT")
                ))

        if concept_edges:
            for edge in concept_edges:
                cursor.execute("""
                    INSERT INTO concept_graph_edges (edge_id, source_id, target_id, relation_type, weight)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    edge.get("edge_id"), edge.get("source_id"), edge.get("target_id"),
                    edge.get("relation_type", "PREREQUISITE_OF"), edge.get("weight", 1.0)
                ))

        conn.commit()

        # Run integrity check before finishing
        integrity_row = cursor.execute("PRAGMA integrity_check;").fetchone()
        if not integrity_row or integrity_row[0] != "ok":
            conn.close()
            raise RuntimeError(f"Package integrity check failed: {integrity_row}")

        conn.close()
        return output_pkg_path


class KnowledgePack:
    """
    Reader interface for querying a standalone SQLite .pkg Knowledge Pack.
    Designed for zero-copy read performance and thread-safety on edge and cloud.
    """

    def __init__(self, pkg_path: Path):
        self.pkg_path = Path(pkg_path)
        if not self.pkg_path.exists():
            raise FileNotFoundError(f"Knowledge Pack not found at {self.pkg_path}")
        self._conn = sqlite3.connect(str(self.pkg_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def close(self):
        if self._conn:
            self._conn.close()
            self._conn = None

    def check_integrity(self) -> bool:
        """Runs PRAGMA integrity_check on the underlying database."""
        cursor = self._conn.cursor()
        row = cursor.execute("PRAGMA integrity_check;").fetchone()
        return bool(row and row[0] == "ok")

    def get_metadata(self) -> Dict[str, str]:
        """Returns all pack metadata key-value pairs."""
        cursor = self._conn.cursor()
        cursor.execute("SELECT key, value FROM pack_metadata;")
        return {r["key"]: r["value"] for r in cursor.fetchall()}

    def get_chapters(self) -> List[Dict[str, Any]]:
        """Returns list of chapters in reading order."""
        cursor = self._conn.cursor()
        cursor.execute("SELECT * FROM chapters ORDER BY chapter_number ASC;")
        return [dict(r) for r in cursor.fetchall()]

    def get_sections(self, chapter_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Returns sections, optionally filtered by chapter_id."""
        cursor = self._conn.cursor()
        if chapter_id:
            cursor.execute("SELECT * FROM sections WHERE chapter_id = ? ORDER BY section_number ASC;", (chapter_id,))
        else:
            cursor.execute("SELECT * FROM sections ORDER BY section_number ASC;")
        return [dict(r) for r in cursor.fetchall()]

    def get_all_blocks(self) -> List[Dict[str, Any]]:
        """Returns all chunks with structural metadata."""
        cursor = self._conn.cursor()
        cursor.execute("""
            SELECT c.*, s.title as section_title, s.section_number, ch.title as chapter_title, ch.chapter_number
            FROM chunks c
            JOIN sections s ON c.section_id = s.section_id
            JOIN chapters ch ON c.chapter_id = ch.chapter_id
            ORDER BY c.start_page ASC, c.reading_order ASC;
        """)
        return [dict(r) for r in cursor.fetchall()]

    def get_block(self, block_id: str) -> Optional[Dict[str, Any]]:
        """Retrieves a single chunk by block_id, including formulas."""
        cursor = self._conn.cursor()
        cursor.execute("""
            SELECT c.*, s.title as section_title, s.section_number, ch.title as chapter_title, ch.chapter_number
            FROM chunks c
            JOIN sections s ON c.section_id = s.section_id
            JOIN chapters ch ON c.chapter_id = ch.chapter_id
            WHERE c.block_id = ?;
        """, (block_id,))
        row = cursor.fetchone()
        if not row:
            return None
        d = dict(row)
        d["formulas"] = self.get_formulas(block_id)
        return d

    def get_formulas(self, block_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Returns extracted formulas, optionally filtered by parent block_id."""
        cursor = self._conn.cursor()
        if block_id:
            cursor.execute("SELECT * FROM formulas WHERE block_id = ?;", (block_id,))
        else:
            cursor.execute("SELECT * FROM formulas;")
        return [dict(r) for r in cursor.fetchall()]

    def get_formulas_by_token(self, canonical_token: str) -> List[Dict[str, Any]]:
        """Returns formulas matching a specific canonical token (e.g. MATH_EQ_V_IR)."""
        cursor = self._conn.cursor()
        cursor.execute("SELECT * FROM formulas WHERE canonical_token = ?;", (canonical_token,))
        return [dict(r) for r in cursor.fetchall()]

    def get_tables(self, block_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Returns extracted tables, optionally filtered by parent block_id."""
        cursor = self._conn.cursor()
        if block_id:
            cursor.execute("SELECT * FROM tables WHERE block_id = ?;", (block_id,))
        else:
            cursor.execute("SELECT * FROM tables;")
        return [dict(r) for r in cursor.fetchall()]

    def get_figures(self, block_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Returns extracted figures, optionally filtered by parent block_id."""
        cursor = self._conn.cursor()
        if block_id:
            cursor.execute("SELECT * FROM figures WHERE block_id = ?;", (block_id,))
        else:
            cursor.execute("SELECT * FROM figures;")
        return [dict(r) for r in cursor.fetchall()]

    def get_provenance(self, block_id: str) -> Optional[Dict[str, Any]]:
        """Retrieves provenance record for a specific block_id."""
        cursor = self._conn.cursor()
        cursor.execute("SELECT * FROM provenance WHERE block_id = ?;", (block_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

    def get_all_embeddings(self) -> Dict[str, List[float]]:
        """Retrieves all pre-computed dense embeddings as float lists."""
        cursor = self._conn.cursor()
        cursor.execute("SELECT block_id, COALESCE(embedding_bytes, embedding_blob) as eb FROM chunks WHERE embedding_bytes IS NOT NULL OR embedding_blob IS NOT NULL;")
        result = {}
        for r in cursor.fetchall():
            blob = r["eb"]
            if blob:
                if len(blob) % 4 != 0:
                    raise ValueError(f"Corrupt embedding bytes for block {r['block_id']}: byte length {len(blob)} not divisible by 4")
                num_floats = len(blob) // 4
                vec = list(struct.unpack(f"{num_floats}f", blob))
                result[r["block_id"]] = vec
        return result

    def get_all_raw_embedding_bytes(self) -> Dict[str, bytes]:
        """Retrieves all pre-computed dense embeddings directly as raw bytes."""
        cursor = self._conn.cursor()
        cursor.execute("SELECT block_id, COALESCE(embedding_bytes, embedding_blob) as eb FROM chunks WHERE embedding_bytes IS NOT NULL OR embedding_blob IS NOT NULL;")
        result = {}
        for r in cursor.fetchall():
            blob = r["eb"]
            if blob:
                if len(blob) % 4 != 0:
                    raise ValueError(f"Corrupt embedding bytes for block {r['block_id']}: byte length {len(blob)} not divisible by 4")
                result[r["block_id"]] = blob
        return result

    STOPWORDS: Set[str] = {
        "what", "is", "how", "does", "why", "the", "a", "an", "and", "or",
        "in", "on", "of", "to", "for", "with", "by", "at", "it", "this",
        "that", "from", "as", "are", "was", "were", "be", "been", "being"
    }

    def search_lexical_ids(self, query: str, limit: int = 25) -> List[Tuple[str, float]]:
        """
        Fast direct FTS5 query returning (block_id, abs_bm25_score) tuples without heavy joins.
        Filters common stopwords to accelerate prefix index scanning.
        """
        raw_tokens = [re.sub(r'[^\w_]', '', t.lower()) for t in query.split()]
        clean_tokens = [t for t in raw_tokens if t and t not in self.STOPWORDS]
        if not clean_tokens:
            clean_tokens = [t for t in raw_tokens if t]
        if not clean_tokens:
            return []

        fts_query = " OR ".join(f'"{t}"*' for t in clean_tokens)
        cursor = self._conn.cursor()
        try:
            cursor.execute("""
                SELECT block_id, bm25(chunks_fts) as rank
                FROM chunks_fts
                WHERE chunks_fts MATCH ?
                ORDER BY rank
                LIMIT ?;
            """, (fts_query, limit))
            results = []
            for r in cursor.fetchall():
                raw_rank = r["rank"]
                score = abs(raw_rank) if raw_rank != 0.0 else 0.001
                results.append((r["block_id"], score))
            return results
        except sqlite3.OperationalError:
            return []

    def search_lexical(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Executes SQLite FTS5 BM25 search across content, titles, formula tokens, and keywords.
        Sanitizes raw query into FTS5 boolean terms.
        """
        clean_tokens = [re.sub(r'[^\w_]', '', t) for t in query.split() if re.sub(r'[^\w_]', '', t)]
        if not clean_tokens:
            return []

        fts_query = " OR ".join(f'"{t}"*' for t in clean_tokens)

        cursor = self._conn.cursor()
        sql = """
            SELECT c.*, s.title as section_title, s.section_number, ch.title as chapter_title, ch.chapter_number, bm25(chunks_fts) as rank
            FROM chunks_fts f
            JOIN chunks c ON f.block_id = c.block_id
            JOIN sections s ON c.section_id = s.section_id
            JOIN chapters ch ON c.chapter_id = ch.chapter_id
            WHERE chunks_fts MATCH ?
            ORDER BY rank
            LIMIT ?;
        """
        try:
            cursor.execute(sql, (fts_query, limit))
            rows = [dict(r) for r in cursor.fetchall()]
            for r in rows:
                r["formulas"] = self.get_formulas(r["block_id"])
            return rows
        except sqlite3.OperationalError:
            cursor.execute("""
                SELECT c.*, s.title as section_title, s.section_number, ch.title as chapter_title, ch.chapter_number, 0.0 as rank
                FROM chunks c
                JOIN sections s ON c.section_id = s.section_id
                JOIN chapters ch ON c.chapter_id = ch.chapter_id
                WHERE c.content LIKE ? OR c.title LIKE ?
                LIMIT ?;
            """, (f"%{query}%", f"%{query}%", limit))
            rows = [dict(r) for r in cursor.fetchall()]
            for r in rows:
                r["formulas"] = self.get_formulas(r["block_id"])
            return rows
