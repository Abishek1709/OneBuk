"""
OneBuk / IAECLS — Traceable Knowledge Store & Edge Hybrid RAG (Phase 6.2)
========================================================================
Implements a low-latency, deterministic, offline retrieval engine combining:
1. SQLite FTS5 BM25 lexical search with equation tokenization.
2. Dense semantic retrieval accelerated via in-process NumPy vector cosine similarity.
3. Canonical Reciprocal Rank Fusion (RRF) for multi-modal ranking integration.
4. Deterministic Pedagogical Reranking (DPR) optimizing for student prerequisite gaps.
5. Coordinate-level bounding-box and page provenance citations.
Designed for sub-25ms execution on edge ARM64 CPUs without heavy GPU/external infrastructure.
"""

import math
import re
import json
import time
import struct
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple, Set
import numpy as np

from backend.core.knowledge_pack import KnowledgePack, re_sanitize_fts_query


# ============================================================================
# DETERMINISTIC PEDAGOGICAL RERANKING (DPR) WEIGHT CONSTANTS
# ============================================================================
DPR_BOOST_FORMULA_QUERY = 0.25      # Boost when query is formula-seeking and chunk contains formula
DPR_BOOST_FORMULA_MATCH = 0.35      # Boost when query formula token matches chunk formula token
DPR_BOOST_DEFINITION = 0.25         # Boost when query seeks definition and chunk is DEFINITION block
DPR_BOOST_ACTIVE_CONCEPT = 0.20     # Boost when chunk belongs to the active concept
DPR_BOOST_PREREQUISITE_GAP = 0.35   # Boost when chunk remediates student's documented prerequisite gap
DPR_BOOST_HEADING_MATCH = 0.15      # Boost when query terms match chunk or section heading


# ============================================================================
# 13 CANONICAL STEM FORMULA PATTERNS (PHASE 6.1 ESTABLISHED VOCABULARY)
# ============================================================================
CANONICAL_FORMULA_PATTERNS: Dict[str, List[str]] = {
    "OHMS_LAW": [
        r"\bv\s*=\s*i\s*\*?\s*r\b",
        r"\bpotential difference.*current.*resistance\b",
        r"\bvoltage.*current.*resistance\b",
        r"\bcurrent.*resistance.*equation\b",
        r"\bcalculate voltage\b",
        r"\bohms?\s*law\b",
        r"\bv\s*=\s*i\s*r\b",
    ],
    "ELECTRIC_POWER_VI": [
        r"\bp\s*=\s*v\s*\*?\s*i\b",
        r"\bpower.*voltage.*current\b",
        r"\belectric\s*power\b",
    ],
    "ELECTRIC_POWER_I2R": [
        r"\bp\s*=\s*i\^?2\s*\*?\s*r\b",
        r"\bi\s*squared\s*r\b",
    ],
    "ELECTRIC_POWER_V2R": [
        r"\bp\s*=\s*v\^?2\s*/\s*r\b",
        r"\bv\s*squared\s*/\s*r\b",
    ],
    "RESISTANCE_RESISTIVITY": [
        r"\br\s*=\s*(?:rho|ρ)\s*\*?\s*l\s*/\s*a\b",
        r"\bresistivity\b",
        r"\bresistance\s+depends?\s+on\s+length\b",
    ],
    "JOULE_HEATING": [
        r"\bh\s*=\s*i\^?2\s*\*?\s*r\s*\*?\s*t\b",
        r"\bjoules?\s*(?:law|heating)\b",
        r"\bheating\s*effect\b",
    ],
    "SERIES_RESISTANCE": [
        r"\br_?s\s*=\s*r1\s*\+\s*r2\b",
        r"\bseries\s*(?:circuit|resistors?|combination)\b",
        r"\bresistors?\s+in\s+series\b",
    ],
    "PARALLEL_RESISTANCE": [
        r"1\s*/\s*r_?p\s*=\s*1\s*/\s*r1\b",
        r"\bparallel\s*(?:circuit|resistors?|combination)\b",
        r"\bresistors?\s+in\s+parallel\b",
    ],
    "ELECTRIC_CURRENT": [
        r"\bi\s*=\s*q\s*/\s*t\b",
        r"\brate\s+of\s+flow\s+of\s+(?:electric\s+)?charge\b",
        r"\bdefinition\s+of\s+(?:electric\s+)?current\b",
    ],
    "ELECTRIC_POTENTIAL": [
        r"\bv\s*=\s*w\s*/\s*q\b",
        r"\bwork\s+done\s+in\s+moving\s+a?\s*unit\s+charge\b",
        r"\bdefinition\s+of\s+(?:potential\s+difference|electric\s+potential)\b",
    ],
    "RESISTIVITY_FORMULA": [
        r"\b(?:rho|ρ)\s*=\s*r\s*\*?\s*a\s*/\s*l\b",
    ],
    "WORK_DONE_POTENTIAL": [
        r"\bw\s*=\s*v\s*\*?\s*q\b",
    ],
    "POWER_ENERGY_TIME": [
        r"\bp\s*=\s*e\s*/\s*t\b",
        r"\belectric\s*energy\b",
    ]
}

FORMULA_ALIASES: Dict[str, str] = {
    "OHMS_LAW": "MATH_EQ_V_IR",
    "MATH_EQ_V_IR": "OHMS_LAW",
    "SERIES_RESISTANCE": "MATH_EQ_REQ_SERIES",
    "MATH_EQ_REQ_SERIES": "SERIES_RESISTANCE",
    "PARALLEL_RESISTANCE": "MATH_EQ_REQ_PARALLEL",
    "MATH_EQ_REQ_PARALLEL": "PARALLEL_RESISTANCE",
}


def detect_query_formula_tokens(query: str) -> List[str]:
    """Detects canonical STEM formula tokens within a student query."""
    q_lower = query.lower()
    matched = set()
    for token, patterns in CANONICAL_FORMULA_PATTERNS.items():
        for pat in patterns:
            if re.search(pat, q_lower):
                matched.add(token)
                if token in FORMULA_ALIASES:
                    matched.add(FORMULA_ALIASES[token])
                break
    return list(matched)


# ============================================================================
# EMBEDDING PROVIDER ABSTRACTION & FAST HASHING EMBEDDER
# ============================================================================
class EmbeddingProvider(ABC):
    """Abstract interface for all OneBuk embedding models."""

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Unique identifier of the embedding provider."""
        pass

    @property
    @abstractmethod
    def version(self) -> str:
        """Version of the embedding model/algorithm."""
        pass

    @property
    @abstractmethod
    def dimension(self) -> int:
        """Fixed dimensionality of embedding vectors."""
        pass

    @property
    @abstractmethod
    def dtype(self) -> str:
        """NumPy data type string for vectors (e.g. 'float32')."""
        pass

    @abstractmethod
    def encode(self, text: str) -> np.ndarray:
        """Encodes text into a unit-normalized dense vector."""
        pass


class FastHashingEmbedder(EmbeddingProvider):
    """
    Deterministic, offline, zero-dependency sub-word and token feature-hashing embedder.
    Computes a 256-dimensional unit-norm dense vector in < 0.2ms.
    Designed for low-resource CPU and ARM64 Raspberry Pi 4 edge execution.
    NOTE: This is a fast retrieval representation, NOT a neural semantic model.
    """
    def __init__(self, dim: int = 256, version: str = "1"):
        self.dim = dim
        self._version = str(version)

    @property
    def provider_name(self) -> str:
        return "fast_hash"

    @property
    def version(self) -> str:
        return self._version

    @property
    def dimension(self) -> int:
        return self.dim

    @property
    def dtype(self) -> str:
        return "float32"

    def encode(self, text: str) -> np.ndarray:
        vec = np.zeros(self.dim, dtype=np.float32)
        if not text:
            return vec

        clean = text.lower().strip()
        clean = re.sub(r'\s+', ' ', clean)
        if not clean:
            return vec

        # Extract words (including Greek Unicode characters like rho, omega)
        words = re.findall(r'[a-zA-Z0-9_\u0370-\u03ff]+', clean)
        tokens = list(words)
        for w in words:
            if len(w) >= 3:
                for i in range(len(w) - 2):
                    tokens.append(w[i:i+3])

        # Extract mathematical operators
        operators = re.findall(r'[+\-*/=^]', clean)
        tokens.extend(operators)

        # FNV-1a 32-bit polynomial rolling hash (deterministic across platforms)
        for tok in tokens:
            h = 2166136261
            for char in tok:
                h = ((h ^ ord(char)) * 16777619) & 0xFFFFFFFF
            idx = h % self.dim
            sign = 1.0 if ((h >> 16) & 1) == 0 else -1.0
            vec[idx] += sign

        # L2 Unit Normalization for cosine similarity
        norm = float(np.linalg.norm(vec))
        if norm > 1e-6:
            vec = vec / norm
        else:
            vec = np.zeros(self.dim, dtype=np.float32)

        vec = vec.astype(np.float32)
        assert vec.shape == (self.dim,)
        assert len(vec.tobytes()) == self.dim * 4
        return vec


# ============================================================================
# RETRIEVED CHUNK DATA STRUCTURE & PROVENANCE
# ============================================================================
@dataclass
class RetrievedChunk:
    """A verified, traceable context passage with full curricular provenance."""
    chunk_id: str
    score: float
    rank: int
    text: str
    chapter: str
    section: str
    page: int
    bbox: Optional[List[float]]
    source_document_hash: str
    retrieval_sources: List[str]
    formula_matches: List[str] = field(default_factory=list)

    # Extended pedagogical fields
    block_id: str = ""
    block_type: str = "THEORY"
    concept_id: Optional[str] = None
    title: str = ""
    page_range: Tuple[int, int] = (1, 1)
    formulas: List[Dict[str, Any]] = field(default_factory=list)
    lexical_score: float = 0.0
    dense_score: float = 0.0
    rrf_score: float = 0.0
    pedagogical_score: float = 0.0
    citation: str = ""
    source_filename: str = ""

    def __post_init__(self):
        if not self.block_id:
            self.block_id = self.chunk_id
        if not self.chunk_id:
            self.chunk_id = self.block_id

    def to_dict(self) -> Dict[str, Any]:
        """Structured traceable dictionary representation matching exact prompt specification."""
        return {
            "chunk_id": self.chunk_id,
            "score": round(self.score, 4),
            "rank": self.rank,
            "text": self.text,
            "chapter": self.chapter,
            "section": self.section,
            "page": self.page,
            "bbox": self.bbox,
            "source_document_hash": self.source_document_hash,
            "retrieval_sources": self.retrieval_sources,
            "formula_matches": self.formula_matches
        }

    def to_citation_dict(self) -> Dict[str, Any]:
        """Backwards-compatible citation payload for API and frontend display."""
        return {
            "block_id": self.block_id,
            "citation": self.citation,
            "chapter": self.chapter,
            "section": self.section,
            "pages": f"pp. {self.page_range[0]}-{self.page_range[1]}" if self.page_range[0] != self.page_range[1] else f"p. {self.page_range[0]}",
            "block_type": self.block_type,
            "concept_id": self.concept_id,
            "pedagogical_score": round(self.pedagogical_score, 4),
            "formulas": [f.get("latex") for f in self.formulas if f.get("latex")]
        }


# ============================================================================
# HYBRID RETRIEVER ENGINE
# ============================================================================
class HybridRetriever:
    """
    Hybrid RAG retrieval engine executing FTS5 sparse search + dense vector search + RRF + DPR.
    """

    def __init__(self, pkg_path: Path, embedder: Optional[EmbeddingProvider] = None):
        self.pkg_path = Path(pkg_path).resolve()
        if not self.pkg_path.exists():
            raise FileNotFoundError(f"Knowledge pack file not found: {self.pkg_path}")

        self.pack = KnowledgePack(self.pkg_path)
        self.embedder = embedder or FastHashingEmbedder()
        self._doc_embeddings: Dict[str, np.ndarray] = {}
        self._bids: List[str] = []
        self._matrix: np.ndarray = np.empty((0, self.embedder.dimension), dtype=np.float32)
        self.last_trace: Optional[Dict[str, Any]] = None

        try:
            # Verify package compatibility and load dense vectors
            self._verify_pack_compatibility()
            self._load_dense_embeddings()
        except Exception:
            self.pack.close()
            raise

    def _verify_pack_compatibility(self):
        """Verifies package schema version, embedding metadata, and FTS5 table presence."""
        meta = self.pack.get_metadata()

        # 1. Check schema version
        schema_ver = meta.get("schema_version", "6.1.0")
        if not (schema_ver.startswith("1.") or schema_ver.startswith("6.")):
            raise ValueError(f"Incompatible schema version: {schema_ver}. Expected 1.x or 6.x")

        # 2. Check embedding metadata if present
        pack_emb_dim = meta.get("embedding_dimension")
        if pack_emb_dim and int(pack_emb_dim) != self.embedder.dimension:
            raise ValueError(
                f"Incompatible embedding dimension: pack has {pack_emb_dim}, embedder expects {self.embedder.dimension}"
            )

        pack_emb_ver = meta.get("embedding_version")
        if pack_emb_ver and pack_emb_ver != self.embedder.version:
            raise ValueError(
                f"Incompatible embedding version: pack has {pack_emb_ver}, embedder has {self.embedder.version}"
            )

        # 3. Check FTS5 virtual table presence
        cursor = self.pack._conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='chunks_fts';")
        if not cursor.fetchone():
            raise ValueError("Missing required FTS5 index table 'chunks_fts' in knowledge pack")

    def _load_dense_embeddings(self):
        """Loads stored float32 vectors or precomputes them deterministically."""
        raw_bytes_dict = self.pack.get_all_raw_embedding_bytes()
        expected_bytes = self.embedder.dimension * 4

        if raw_bytes_dict:
            for bid, raw in raw_bytes_dict.items():
                if len(raw) != expected_bytes:
                    raise ValueError(
                        f"Corrupt embedding bytes for block '{bid}': expected {expected_bytes} bytes, got {len(raw)}"
                    )
                vec = np.frombuffer(raw, dtype=np.float32).copy()
                if np.isnan(vec).any() or np.isinf(vec).any():
                    raise ValueError(f"Corrupt embedding vector contains NaN or Inf in block '{bid}'")
                self._doc_embeddings[bid] = vec
        else:
            # Fallback: compute deterministic embeddings for all chunks on the fly
            blocks = self.pack.get_all_blocks()
            for b in blocks:
                content_to_embed = f"{b.get('title', '')} {b.get('content', '')}".strip()
                self._doc_embeddings[b["block_id"]] = self.embedder.encode(content_to_embed)

        self._bids = sorted(self._doc_embeddings.keys())
        if self._bids:
            self._matrix = np.vstack([self._doc_embeddings[bid] for bid in self._bids])
        else:
            self._matrix = np.empty((0, self.embedder.dimension), dtype=np.float32)

    def close(self):
        """Closes the underlying knowledge pack connection."""
        if self.pack:
            self.pack.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def _sparse_search(self, query: str, top_n: int = 25) -> List[Tuple[str, float]]:
        """
        Queries chunks_fts via SQLite FTS5 BM25.
        Returns list of (block_id, score) with deterministic tie-breaking.
        """
        if hasattr(self.pack, "search_lexical_ids"):
            ranked = self.pack.search_lexical_ids(query, limit=top_n)
        else:
            fts_results = self.pack.search_lexical(query, limit=top_n)
            ranked = []
            for r in fts_results:
                raw_rank = r.get("rank", 0.0)
                score = abs(raw_rank) if raw_rank != 0.0 else 0.001
                ranked.append((r["block_id"], score))

        # Deterministic ordering: score DESC, chunk_id ASC
        ranked.sort(key=lambda x: (-x[1], x[0]))
        return ranked

    def _dense_search(self, query: str, top_n: int = 25) -> List[Tuple[str, float]]:
        """
        Executes in-process vector cosine similarity search over chunk embeddings.
        Guarantees deterministic tie-breaking (score DESC, chunk_id ASC).
        """
        if not self._doc_embeddings or len(self._bids) == 0:
            return []

        q_vec = self.embedder.encode(query)
        q_norm = float(np.linalg.norm(q_vec))
        if q_norm < 1e-6:
            return []

        # Cosine similarity: dot product of unit-norm vectors with pre-stacked matrix
        scores = np.dot(self._matrix, q_vec)
        scores = np.nan_to_num(scores, nan=0.0, posinf=0.0, neginf=0.0)

        scored_pairs = [(self._bids[i], float(scores[i])) for i in range(len(self._bids))]
        # Deterministic tie-breaking: score DESC, chunk_id ASC
        scored_pairs.sort(key=lambda x: (-x[1], x[0]))

        return [(bid, score) for bid, score in scored_pairs[:top_n] if score > 0.0]

    @staticmethod
    def reciprocal_rank_fusion(
        sparse_hits: List[Tuple[str, float]],
        dense_hits: List[Tuple[str, float]],
        k: int = 60
    ) -> Dict[str, Dict[str, Any]]:
        """
        Canonical Reciprocal Rank Fusion:
            RRF(d) = sum_{m in {sparse, dense}} (1.0 / (k + rank_m(d)))
        where rank_m(d) is 1-indexed. Handles dense-only, sparse-only, and mutual appearances.
        """
        scores: Dict[str, Dict[str, Any]] = {}

        # 1. Sparse hits
        seen_sparse: Set[str] = set()
        sparse_rank = 1
        for bid, raw_score in sparse_hits:
            if bid in seen_sparse:
                continue
            seen_sparse.add(bid)
            if bid not in scores:
                scores[bid] = {
                    "rrf": 0.0,
                    "sparse_score": raw_score,
                    "dense_score": 0.0,
                    "sparse_rank": sparse_rank,
                    "dense_rank": None,
                    "sources": ["fts5"]
                }
            else:
                scores[bid]["sparse_score"] = raw_score
                scores[bid]["sparse_rank"] = sparse_rank
                if "fts5" not in scores[bid]["sources"]:
                    scores[bid]["sources"].append("fts5")
            scores[bid]["rrf"] += 1.0 / (k + sparse_rank)
            sparse_rank += 1

        # 2. Dense hits
        seen_dense: Set[str] = set()
        dense_rank = 1
        for bid, raw_score in dense_hits:
            if bid in seen_dense:
                continue
            seen_dense.add(bid)
            if bid not in scores:
                scores[bid] = {
                    "rrf": 0.0,
                    "sparse_score": 0.0,
                    "dense_score": raw_score,
                    "sparse_rank": None,
                    "dense_rank": dense_rank,
                    "sources": ["dense"]
                }
            else:
                scores[bid]["dense_score"] = raw_score
                scores[bid]["dense_rank"] = dense_rank
                if "dense" not in scores[bid]["sources"]:
                    scores[bid]["sources"].append("dense")
            scores[bid]["rrf"] += 1.0 / (k + dense_rank)
            dense_rank += 1

        return scores

    def _pedagogical_rerank(
        self,
        candidate_scores: Dict[str, Dict[str, Any]],
        query: str,
        detected_formula_tokens: List[str],
        active_concept_id: Optional[str] = None,
        prerequisite_gaps: Optional[List[str]] = None
    ) -> List[RetrievedChunk]:
        """
        Deterministic Pedagogical Reranking (DPR):
        Reranks RRF candidates using deterministic educational heuristics.
        Adds formula/definition boosts, prerequisite gap weighting, and builds citations.
        """
        q_lower = query.lower()
        is_formula_query = bool(re.search(
            r'\b(calculate|formula|equation|value|current|voltage|resistance|power|ohm|joule|heat)\b',
            q_lower
        ))
        is_definition_query = bool(re.search(
            r'\b(what is|define|definition|meaning|state|called)\b',
            q_lower
        ))

        prereq_set = set(prerequisite_gaps or [])
        meta = self.pack.get_metadata()
        board = meta.get("author_or_board", meta.get("author", "NCERT"))
        grade = meta.get("grade_level", meta.get("grade", "Class 10"))
        subject = meta.get("subject", "Physics")
        source_hash = meta.get("source_document_hash", "unknown")
        source_filename = meta.get("source_filename", "document.pdf")

        reranked_chunks: List[RetrievedChunk] = []

        for bid, score_dict in candidate_scores.items():
            bdata = self.pack.get_block(bid)
            if not bdata:
                continue

            base_rrf = score_dict["rrf"]
            boost = 0.0
            matched_formulas = []

            # 1. Formula query boost
            block_type = bdata.get("block_type", "THEORY")
            chunk_formulas = bdata.get("formulas", [])
            chunk_tokens = [f.get("canonical_token") for f in chunk_formulas if f.get("canonical_token")]

            if is_formula_query and (block_type in ("FORMULA_BLOCK", "FORMULA") or len(chunk_formulas) > 0):
                boost += DPR_BOOST_FORMULA_QUERY

            # 2. Exact canonical formula token match boost
            for q_tok in detected_formula_tokens:
                if q_tok in chunk_tokens:
                    boost += DPR_BOOST_FORMULA_MATCH
                    matched_formulas.append(q_tok)

            # 3. Definition boost
            if is_definition_query and block_type in ("DEFINITION",):
                boost += DPR_BOOST_DEFINITION

            # 4. Active concept boost
            cid = bdata.get("concept_id")
            if active_concept_id and cid == active_concept_id:
                boost += DPR_BOOST_ACTIVE_CONCEPT

            # 5. Prerequisite gap boost (highest priority pedagogical remediation)
            if cid and cid in prereq_set:
                boost += DPR_BOOST_PREREQUISITE_GAP

            # 6. Heading match boost
            sec_title = bdata.get("section_title", "")
            title_text = bdata.get("title", "")
            if any(term in sec_title.lower() or term in title_text.lower() for term in q_lower.split() if len(term) >= 4):
                boost += DPR_BOOST_HEADING_MATCH

            # Final combined pedagogical score
            final_pedagogical_score = base_rrf * (1.0 + boost)

            # Provenance extraction
            prov = self.pack.get_provenance(bid)
            page_num = bdata.get("start_page", 1)
            bbox_coords = None
            if prov:
                if prov.get("page_number"):
                    page_num = prov["page_number"]
                bbox_json = prov.get("bbox_json")
                if bbox_json:
                    try:
                        bbox_data = json.loads(bbox_json) if isinstance(bbox_json, str) else bbox_json
                        if isinstance(bbox_data, list):
                            bbox_coords = bbox_data
                        elif isinstance(bbox_data, dict):
                            bbox_coords = [bbox_data.get("x0", 0.0), bbox_data.get("y0", 0.0), bbox_data.get("x1", 1.0), bbox_data.get("y1", 1.0)]
                    except Exception:
                        bbox_coords = None

            # Standard citation string
            ch_num = bdata.get("chapter_number", 1)
            ch_title = bdata.get("chapter_title", "")
            sec_num = bdata.get("section_number", "")
            start_p = bdata.get("start_page", page_num)
            end_p = bdata.get("end_page", page_num)
            page_str = f"p. {start_p}" if start_p == end_p else f"pp. {start_p}-{end_p}"
            citation_str = f"[{board} {grade} {subject} - Ch. {ch_num} {ch_title}, Sec. {sec_num} {sec_title}, {page_str}]"

            chunk = RetrievedChunk(
                chunk_id=bid,
                score=final_pedagogical_score,
                rank=0,  # Assigned after sorting
                text=bdata.get("content", ""),
                chapter=ch_title,
                section=f"{sec_num} {sec_title}".strip(),
                page=page_num,
                bbox=bbox_coords,
                source_document_hash=prov.get("source_document_hash", source_hash) if prov else source_hash,
                retrieval_sources=score_dict.get("sources", ["fts5"]),
                formula_matches=matched_formulas,
                block_id=bid,
                block_type=block_type,
                concept_id=cid,
                title=title_text or sec_title,
                page_range=(start_p, end_p),
                formulas=chunk_formulas,
                lexical_score=score_dict.get("sparse_score", 0.0),
                dense_score=score_dict.get("dense_score", 0.0),
                rrf_score=base_rrf,
                pedagogical_score=final_pedagogical_score,
                citation=citation_str,
                source_filename=prov.get("source_filename", source_filename) if prov else source_filename
            )
            reranked_chunks.append(chunk)

        # Deterministic tie-breaking: score DESC, chunk_id ASC
        reranked_chunks.sort(key=lambda c: (-c.pedagogical_score, c.chunk_id))
        for idx, c in enumerate(reranked_chunks, start=1):
            c.rank = idx
            c.score = c.pedagogical_score

        return reranked_chunks

    def retrieve(
        self,
        query: str,
        top_k: int = 3,
        student_id: Optional[str] = None,
        active_concept_id: Optional[str] = None,
        prerequisite_gaps: Optional[List[str]] = None
    ) -> List[RetrievedChunk]:
        """
        Executes complete hybrid retrieval:
        1. Sanitize & normalize query.
        2. Sparse FTS5 + Dense Cosine search.
        3. Reciprocal Rank Fusion (RRF).
        4. Deterministic Pedagogical Reranking (DPR).
        5. Returns structured, traceable top_k records and records machine-readable trace.
        """
        t_start = time.perf_counter()

        # 1. Sanitize query
        q_clean = query.strip()[:1000]
        q_clean = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', q_clean)
        top_k = max(1, min(100, top_k))

        if not q_clean:
            self.last_trace = {
                "query": query,
                "normalized_query": "",
                "fts_results": [],
                "dense_results": [],
                "rrf_results": [],
                "dpr_results": [],
                "detected_formula_tokens": [],
                "latency_ms": {"total_ms": 0.0},
                "pack_id": self.pack.get_metadata().get("pack_id", "unknown"),
                "pack_version": self.pack.get_metadata().get("pack_version", "1.0.0"),
                "source_hash": self.pack.get_metadata().get("source_document_hash", "unknown")
            }
            return []

        t_norm = time.perf_counter()
        norm_ms = (t_norm - t_start) * 1000.0

        # 2. Formula token detection
        detected_formula_tokens = detect_query_formula_tokens(q_clean)

        # 3. Sparse search
        t_sparse_start = time.perf_counter()
        sparse_hits = self._sparse_search(q_clean, top_n=25)
        fts_ms = (time.perf_counter() - t_sparse_start) * 1000.0

        # 4. Dense search
        t_dense_start = time.perf_counter()
        dense_hits = self._dense_search(q_clean, top_n=25)
        dense_ms = (time.perf_counter() - t_dense_start) * 1000.0

        # If both empty, return empty
        if not sparse_hits and not dense_hits:
            total_ms = (time.perf_counter() - t_start) * 1000.0
            self.last_trace = {
                "query": query,
                "normalized_query": q_clean,
                "fts_results": [],
                "dense_results": [],
                "rrf_results": [],
                "dpr_results": [],
                "detected_formula_tokens": detected_formula_tokens,
                "latency_ms": {
                    "normalization_ms": norm_ms,
                    "fts5_ms": fts_ms,
                    "dense_ms": dense_ms,
                    "rrf_ms": 0.0,
                    "dpr_ms": 0.0,
                    "total_ms": total_ms
                },
                "pack_id": self.pack.get_metadata().get("pack_id", "unknown"),
                "pack_version": self.pack.get_metadata().get("pack_version", "1.0.0"),
                "source_hash": self.pack.get_metadata().get("source_document_hash", "unknown")
            }
            return []

        # 5. Reciprocal Rank Fusion
        t_rrf_start = time.perf_counter()
        rrf_scores = self.reciprocal_rank_fusion(sparse_hits, dense_hits, k=60)
        rrf_ms = (time.perf_counter() - t_rrf_start) * 1000.0

        # Filter candidate scores to top candidates by initial RRF score to avoid unnecessary disk queries
        sorted_rrf = sorted(rrf_scores.items(), key=lambda x: (-x[1]["rrf"], x[0]))
        max_to_rerank = max(top_k * 4, 15)
        top_candidates = dict(sorted_rrf[:max_to_rerank])

        # 6. Deterministic Pedagogical Reranking
        t_dpr_start = time.perf_counter()
        reranked = self._pedagogical_rerank(
            candidate_scores=top_candidates,
            query=q_clean,
            detected_formula_tokens=detected_formula_tokens,
            active_concept_id=active_concept_id,
            prerequisite_gaps=prerequisite_gaps
        )
        dpr_ms = (time.perf_counter() - t_dpr_start) * 1000.0
        total_ms = (time.perf_counter() - t_start) * 1000.0

        final_chunks = reranked[:top_k]

        # 7. Record structured retrieval trace
        meta = self.pack.get_metadata()
        self.last_trace = {
            "query": query,
            "normalized_query": q_clean,
            "fts_results": [{"chunk_id": bid, "score": s, "rank": r} for r, (bid, s) in enumerate(sparse_hits, 1)],
            "dense_results": [{"chunk_id": bid, "score": s, "rank": r} for r, (bid, s) in enumerate(dense_hits, 1)],
            "rrf_results": [{"chunk_id": bid, "rrf_score": s["rrf"]} for bid, s in sorted(rrf_scores.items(), key=lambda x: (-x[1]["rrf"], x[0]))],
            "dpr_results": [{"chunk_id": c.chunk_id, "final_score": c.score, "rank": c.rank} for c in final_chunks],
            "detected_formula_tokens": detected_formula_tokens,
            "latency_ms": {
                "normalization_ms": round(norm_ms, 3),
                "fts5_ms": round(fts_ms, 3),
                "dense_ms": round(dense_ms, 3),
                "rrf_ms": round(rrf_ms, 3),
                "dpr_ms": round(dpr_ms, 3),
                "total_ms": round(total_ms, 3)
            },
            "pack_id": meta.get("pack_id", "unknown"),
            "pack_version": meta.get("pack_version", "1.0.0"),
            "source_hash": meta.get("source_document_hash", "unknown"),
            "embedding_provider": self.embedder.provider_name,
            "embedding_version": self.embedder.version,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

        return final_chunks

    def get_last_trace(self) -> Optional[Dict[str, Any]]:
        """Returns the structured trace from the most recent retrieval invocation."""
        return self.last_trace

    @staticmethod
    def format_rag_context_for_prompt(chunks: List[RetrievedChunk]) -> str:
        """
        Formats retrieved passages into a structured reference context for Socratic coaching.
        """
        if not chunks:
            return "No specific curricular passages retrieved."

        lines = ["--- AUTHORITATIVE CURRICULUM CONTEXT ---"]
        for idx, c in enumerate(chunks, start=1):
            formula_text = ""
            if c.formulas:
                eqs = [f.get("latex", "") for f in c.formulas if f.get("latex")]
                if eqs:
                    formula_text = f"\nRelevant Formulas: {', '.join(eqs)}"

            lines.append(
                f"[{idx}] {c.citation}\n"
                f"Topic: {c.title} (Concept: {c.concept_id or 'General'})\n"
                f"Excerpt: {c.text}{formula_text}\n"
            )
        lines.append("--- END CURRICULUM CONTEXT ---")
        return "\n".join(lines)
