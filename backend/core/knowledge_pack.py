"""
OneBuk / IAECLS — Standalone Knowledge Pack (.pkg) Compiler & Store (Phase 6)
===========================================================================
Encapsulates ingested DocumentTree ASTs, normalized formulas, and concept graphs
into standalone, portable SQLite .pkg database bundles.
Features:
1. Complete structural provenance (Chapters, Sections, Blocks, Formulas, Tables).
2. SQLite FTS5 lexical index with equation tokenization for sub-millisecond retrieval.
3. Binary dense embedding store (float32 BLOBs) for hybrid semantic search.
4. Fast indexed access for edge deployment on Raspberry Pi 4 and local workstations.
"""

import json
import sqlite3
import struct
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple

from backend.core.document_schema import (
    DocumentTree, ChapterNode, SectionNode, ConceptBlockNode,
    BlockType, FormulaNode, BoundingBox
)


class KnowledgePackCompiler:
    """
    Compiles a DocumentTree AST and optional concept graph into a standalone .pkg SQLite file.
    """

    @staticmethod
    def _create_schema(conn: sqlite3.Connection) -> None:
        """Initializes tables and FTS5 indices in the .pkg file."""
        cursor = conn.cursor()

        # Metadata table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS pack_metadata (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
        """)

        # Structural hierarchy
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
                bbox_json TEXT,
                keywords_json TEXT,
                embedding_blob BLOB,
                FOREIGN KEY(section_id) REFERENCES sections(section_id)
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

        # Formula index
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
        concept_edges: Optional[List[Dict[str, Any]]] = None
    ) -> Path:
        """
        Compiles the complete DocumentTree AST into the target SQLite .pkg bundle.
        """
        output_pkg_path = Path(output_pkg_path)
        output_pkg_path.parent.mkdir(parents=True, exist_ok=True)

        if output_pkg_path.exists():
            output_pkg_path.unlink()

        conn = sqlite3.connect(str(output_pkg_path))
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA synchronous = NORMAL;")

        cls._create_schema(conn)
        cursor = conn.cursor()

        # Count total blocks and formulas
        all_blocks = document_tree.get_all_blocks()
        all_formulas = document_tree.get_all_formulas()

        # Write metadata
        metadata = {
            "pack_id": document_tree.document_id,
            "title": document_tree.title,
            "subject": document_tree.subject,
            "grade_level": document_tree.grade_level,
            "author_or_board": document_tree.author_or_board,
            "version": document_tree.version,
            "hash_sha256": document_tree.hash_sha256,
            "created_at": document_tree.created_at,
            "total_pages": str(document_tree.total_pages),
            "block_count": str(len(all_blocks)),
            "formula_count": str(len(all_formulas))
        }
        for k, v in metadata.items():
            cursor.execute("INSERT INTO pack_metadata (key, value) VALUES (?, ?)", (k, v))

        # Write chapters, sections, chunks, formulas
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
                        embedding_blob = struct.pack(f"{len(vec)}f", *vec)

                    cursor.execute("""
                        INSERT INTO chunks (
                            block_id, section_id, chapter_id, block_type, concept_id,
                            title, content, difficulty_estimate, start_page, end_page,
                            bbox_json, keywords_json, embedding_blob
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        blk.block_id, sec.section_id, ch.chapter_id, blk.block_type.value,
                        blk.concept_id, blk.title or sec.title, blk.content,
                        blk.difficulty_estimate, blk.page_range[0], blk.page_range[1],
                        bbox_json, keywords_json, embedding_blob
                    ))

                    # Formula tokens for FTS5 indexing
                    formula_tokens_list = []
                    for f_idx, f in enumerate(blk.latex_formulas):
                        formula_tokens_list.append(f.canonical_token)
                        formula_tokens_list.extend(f.variables.keys())
                        # Also add clean symbols from latex
                        formula_tokens_list.append(f.latex.replace("$", "").replace("\\", "").replace("{", "").replace("}", ""))

                        formula_unique_id = f"{blk.block_id}_{f.formula_id}_{f_idx}"
                        cursor.execute("""
                            INSERT OR REPLACE INTO formula_index (formula_id, block_id, latex, canonical_token, variables_json)
                            VALUES (?, ?, ?, ?, ?)
                        """, (
                            formula_unique_id, blk.block_id, f.latex, f.canonical_token,
                            json.dumps(f.variables)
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
        conn.close()
        return output_pkg_path


class KnowledgePack:
    """
    Reader interface for querying a standalone SQLite .pkg Knowledge Pack.
    Designed for zero-copy read performance and thread-safety.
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

    def get_metadata(self) -> Dict[str, str]:
        """Returns all pack metadata key-value pairs."""
        cursor = self._conn.cursor()
        cursor.execute("SELECT key, value FROM pack_metadata;")
        return {row["key"]: row["value"] for row in cursor.fetchall()}

    def get_block(self, block_id: str) -> Optional[Dict[str, Any]]:
        """Fetches a specific block with full chapter, section, and formula details."""
        cursor = self._conn.cursor()
        cursor.execute("""
            SELECT c.*, s.title AS section_title, s.section_number, ch.title AS chapter_title, ch.chapter_number
            FROM chunks c
            JOIN sections s ON c.section_id = s.section_id
            JOIN chapters ch ON c.chapter_id = ch.chapter_id
            WHERE c.block_id = ?
        """, (block_id,))
        row = cursor.fetchone()
        if not row:
            return None

        data = dict(row)
        if data.get("bbox_json"):
            data["bbox"] = json.loads(data["bbox_json"])
        if data.get("keywords_json"):
            data["keywords"] = json.loads(data["keywords_json"])

        # Fetch associated formulas
        cursor.execute("SELECT * FROM formula_index WHERE block_id = ?", (block_id,))
        formulas = []
        for frow in cursor.fetchall():
            fitem = dict(frow)
            if fitem.get("variables_json"):
                fitem["variables"] = json.loads(fitem["variables_json"])
            formulas.append(fitem)
        data["formulas"] = formulas

        return data

    def search_lexical(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Executes BM25 full-text search against chunks_fts virtual table.
        Sanitizes input query to prevent syntax errors with raw punctuation.
        """
        cleaned = re_sanitize_fts_query(query)
        if not cleaned:
            return []

        cursor = self._conn.cursor()
        try:
            cursor.execute("""
                SELECT 
                    f.block_id,
                    f.rank AS bm25_score,
                    snippet(chunks_fts, 2, '<b>', '</b>', '...', 15) AS snippet,
                    c.section_id,
                    c.chapter_id,
                    c.block_type,
                    c.concept_id,
                    c.title,
                    c.content,
                    c.difficulty_estimate,
                    c.start_page,
                    c.end_page,
                    c.bbox_json
                FROM chunks_fts f
                JOIN chunks c ON f.block_id = c.block_id
                WHERE chunks_fts MATCH ?
                ORDER BY f.rank
                LIMIT ?;
            """, (cleaned, limit))
        except sqlite3.OperationalError:
            # Fallback to simple token prefix match
            simple_tokens = " ".join([f'"{t}"*' for t in cleaned.split() if t.isalnum()])
            if not simple_tokens:
                return []
            cursor.execute("""
                SELECT 
                    f.block_id,
                    f.rank AS bm25_score,
                    snippet(chunks_fts, 2, '<b>', '</b>', '...', 15) AS snippet,
                    c.section_id,
                    c.chapter_id,
                    c.block_type,
                    c.concept_id,
                    c.title,
                    c.content,
                    c.difficulty_estimate,
                    c.start_page,
                    c.end_page,
                    c.bbox_json
                FROM chunks_fts f
                JOIN chunks c ON f.block_id = c.block_id
                WHERE chunks_fts MATCH ?
                ORDER BY f.rank
                LIMIT ?;
            """, (simple_tokens, limit))

        results = []
        for r in cursor.fetchall():
            item = dict(r)
            if item.get("bbox_json"):
                item["bbox"] = json.loads(item["bbox_json"])
            results.append(item)
        return results

    def get_all_blocks(self) -> List[Dict[str, Any]]:
        """Returns all chunks with their IDs, titles, block types, and page numbers."""
        cursor = self._conn.cursor()
        cursor.execute("SELECT block_id, section_id, chapter_id, block_type, concept_id, title, content, start_page, end_page FROM chunks;")
        return [dict(r) for r in cursor.fetchall()]

    def get_all_embeddings(self) -> Dict[str, List[float]]:
        """Loads all stored float32 dense embeddings from the package."""
        cursor = self._conn.cursor()
        cursor.execute("SELECT block_id, embedding_blob FROM chunks WHERE embedding_blob IS NOT NULL;")
        embeddings = {}
        for row in cursor.fetchall():
            blob = row["embedding_blob"]
            num_floats = len(blob) // 4
            embeddings[row["block_id"]] = list(struct.unpack(f"{num_floats}f", blob))
        return embeddings

    def get_formulas_by_token(self, token: str) -> List[Dict[str, Any]]:
        """Finds all occurrences of a canonical equation token (e.g. MATH_EQ_V_IR)."""
        cursor = self._conn.cursor()
        cursor.execute("SELECT * FROM formula_index WHERE canonical_token = ?", (token,))
        return [dict(r) for r in cursor.fetchall()]


def re_sanitize_fts_query(query: str) -> str:
    """Sanitizes user input into valid FTS5 MATCH terms."""
    import re
    tokens = re.findall(r'[A-Za-z0-9_]+', query)
    if not tokens:
        return ""
    return " ".join([f'"{t}"*' for t in tokens if len(t) > 0])
