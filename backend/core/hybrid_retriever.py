"""
OneBuk / IAECLS — Traceable Knowledge Store & Edge Hybrid RAG (Phase 6.2)
========================================================================
Implements a low-latency, deterministic retrieval engine combining:
1. SQLite FTS5 BM25 lexical search with equation tokenization.
2. Dense semantic retrieval accelerated via NumPy vector cosine similarity.
3. Reciprocal Rank Fusion (RRF) for robust multi-modal ranking.
4. Deterministic Pedagogical Reranking (DPR) optimizing for student prerequisite gaps.
5. Coordinate-level bounding-box and page provenance citations.
Designed for sub-25ms execution on edge ARM64 CPUs without heavy GPU infrastructure.
"""

import math
import re
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
import numpy as np

from backend.core.knowledge_pack import KnowledgePack, re_sanitize_fts_query


@dataclass
class RetrievedChunk:
    """A verified, traceable context passage with full curricular provenance."""
    block_id: str
    chapter_title: str
    section_title: str
    section_number: str
    block_type: str
    concept_id: Optional[str]
    title: str
    content: str
    page_range: Tuple[int, int]
    bbox: Optional[Dict[str, Any]]
    formulas: List[Dict[str, Any]]
    lexical_score: float = 0.0
    dense_score: float = 0.0
    rrf_score: float = 0.0
    pedagogical_score: float = 0.0
    citation: str = ""

    def to_citation_dict(self) -> Dict[str, Any]:
        """Serializable citation payload for API and frontend display."""
        return {
            "block_id": self.block_id,
            "citation": self.citation,
            "chapter": self.chapter_title,
            "section": f"{self.section_number} {self.section_title}".strip(),
            "pages": f"pp. {self.page_range[0]}-{self.page_range[1]}" if self.page_range[0] != self.page_range[1] else f"p. {self.page_range[0]}",
            "block_type": self.block_type,
            "concept_id": self.concept_id,
            "pedagogical_score": round(self.pedagogical_score, 4),
            "formulas": [f.get("latex") for f in self.formulas if f.get("latex")]
        }


class FastHashingEmbedder:
    """
    Lightweight, 100% deterministic, zero-dependency sub-word n-gram embedder.
    Computes a 256-dimensional unit-norm dense vector in < 0.2ms.
    Ensures edge devices (Pi 4) run dense semantic search without PyTorch / HuggingFace.
    """
    def __init__(self, dim: int = 256):
        self.dim = dim

    def encode(self, text: str) -> np.ndarray:
        vec = np.zeros(self.dim, dtype=np.float32)
        clean = text.lower().strip()
        if not clean:
            return vec

        # Generate character trigrams and words
        words = re.findall(r'[a-z0-9_]+', clean)
        tokens = list(words)
        for w in words:
            if len(w) >= 3:
                for i in range(len(w) - 2):
                    tokens.append(w[i:i+3])

        # Feature hashing (MurmurHash-style polynomial rolling hash)
        for tok in tokens:
            h = 0
            for char in tok:
                h = (h * 31 + ord(char)) & 0xFFFFFFFF
            idx = h % self.dim
            sign = 1.0 if ((h >> 8) & 1) == 0 else -1.0
            vec[idx] += sign

        # L2 normalization
        norm = np.linalg.norm(vec)
        if norm > 1e-6:
            vec = vec / norm
        return vec


class HybridRetriever:
    """
    Hybrid RAG retrieval engine executing FTS5 sparse search + dense vector search + RRF + DPR.
    """

    def __init__(self, pkg_path: Path, embedder: Optional[Any] = None):
        self.pkg_path = Path(pkg_path)
        self.pack = KnowledgePack(self.pkg_path)
        self.embedder = embedder or FastHashingEmbedder()
        self._doc_embeddings: Dict[str, np.ndarray] = {}
        self._load_dense_embeddings()

    def _load_dense_embeddings(self):
        """Loads or precomputes dense vectors for all chunks in the knowledge pack."""
        stored = self.pack.get_all_embeddings()
        if stored:
            for bid, vec in stored.items():
                self._doc_embeddings[bid] = np.array(vec, dtype=np.float32)
        else:
            # Generate deterministic fallback embeddings for all chunks
            blocks = self.pack.get_all_blocks()
            for b in blocks:
                content_to_embed = f"{b.get('title', '')} {b.get('content', '')}"
                self._doc_embeddings[b["block_id"]] = self.embedder.encode(content_to_embed)

    def close(self):
        if self.pack:
            self.pack.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def _sparse_search(self, query: str, top_n: int = 25) -> List[Tuple[str, float]]:
        """
        Queries chunks_fts via SQLite FTS5 BM25.
        Returns list of (block_id, score). Note: FTS5 rank is negative (lower = better),
        so we transform it to positive relevance score.
        """
        fts_results = self.pack.search_lexical(query, limit=top_n)
        ranked = []
        for r in fts_results:
            # rank is negative in SQLite FTS5 (e.g. -5.2), convert to positive score
            raw_rank = r.get("bm25_score", 0.0)
            score = max(0.01, abs(raw_rank))
            ranked.append((r["block_id"], score))
        return ranked

    def _dense_search(self, query: str, top_n: int = 25) -> List[Tuple[str, float]]:
        """
        Executes vector cosine similarity search over chunk embeddings.
        """
        if not self._doc_embeddings:
            return []

        q_vec = self.embedder.encode(query)
        q_norm = np.linalg.norm(q_vec)
        if q_norm < 1e-6:
            return []

        bids = list(self._doc_embeddings.keys())
        matrix = np.vstack([self._doc_embeddings[bid] for bid in bids])

        # Cosine similarity (both query and matrix are unit-norm)
        scores = np.dot(matrix, q_vec)

        # Get top_n indices
        top_indices = np.argsort(-scores)[:top_n]
        return [(bids[idx], float(scores[idx])) for idx in top_indices if scores[idx] > 0.0]

    @staticmethod
    def _reciprocal_rank_fusion(
        sparse_hits: List[Tuple[str, float]],
        dense_hits: List[Tuple[str, float]],
        k: int = 60
    ) -> Dict[str, Dict[str, float]]:
        """
        Merges sparse and dense ranked lists using Reciprocal Rank Fusion (RRF).
        RRF_score(d) = sum(1 / (k + rank_m(d)))
        """
        scores: Dict[str, Dict[str, float]] = {}

        for rank, (bid, raw_score) in enumerate(sparse_hits, start=1):
            if bid not in scores:
                scores[bid] = {"rrf": 0.0, "sparse": raw_score, "dense": 0.0}
            scores[bid]["sparse"] = raw_score
            scores[bid]["rrf"] += 1.0 / (k + rank)

        for rank, (bid, raw_score) in enumerate(dense_hits, start=1):
            if bid not in scores:
                scores[bid] = {"rrf": 0.0, "sparse": 0.0, "dense": raw_score}
            scores[bid]["dense"] = raw_score
            scores[bid]["rrf"] += 1.0 / (k + rank)

        return scores

    def _pedagogical_rerank(
        self,
        candidate_scores: Dict[str, Dict[str, float]],
        query: str,
        active_concept_id: Optional[str] = None,
        prerequisite_gaps: Optional[List[str]] = None
    ) -> List[RetrievedChunk]:
        """
        Deterministic Pedagogical Reranking (DPR):
        Reranks RRF candidates using deterministic educational heuristics.
        Adds formula/definition boosts, prerequisite gap weighting, and builds citations.
        """
        q_lower = query.lower()
        is_formula_query = bool(re.search(r'\b(calculate|formula|equation|value|current|voltage|resistance|power|ohm)\b', q_lower))
        is_definition_query = bool(re.search(r'\b(what is|define|definition|meaning|state|called)\b', q_lower))

        prereq_set = set(prerequisite_gaps or [])

        reranked_chunks: List[RetrievedChunk] = []

        for bid, score_dict in candidate_scores.items():
            bdata = self.pack.get_block(bid)
            if not bdata:
                continue

            base_rrf = score_dict["rrf"]
            boost = 0.0

            # 1. Formula boost
            if is_formula_query and (bdata.get("block_type") == "FORMULA_BLOCK" or len(bdata.get("formulas", [])) > 0):
                boost += 0.25

            # 2. Definition boost
            if is_definition_query and bdata.get("block_type") == "DEFINITION":
                boost += 0.25

            # 3. Active concept boost
            cid = bdata.get("concept_id")
            if active_concept_id and cid == active_concept_id:
                boost += 0.20

            # 4. Prerequisite gap boost (highest priority pedagogical remediation)
            if cid and cid in prereq_set:
                boost += 0.35

            # Final combined pedagogical score
            final_pedagogical_score = base_rrf + (base_rrf * boost)

            # Build standardized citation string
            meta = self.pack.get_metadata()
            board = meta.get("author_or_board", "NCERT")
            grade = meta.get("grade_level", "Class 10")
            subject = meta.get("subject", "Physics")
            ch_num = bdata.get("chapter_number", 1)
            ch_title = bdata.get("chapter_title", "")
            sec_num = bdata.get("section_number", "")
            sec_title = bdata.get("section_title", "")
            start_p = bdata.get("start_page", 1)
            end_p = bdata.get("end_page", 1)
            page_str = f"p. {start_p}" if start_p == end_p else f"pp. {start_p}-{end_p}"

            citation_str = f"[{board} {grade} {subject} - Ch. {ch_num} {ch_title}, Sec. {sec_num} {sec_title}, {page_str}]"

            chunk = RetrievedChunk(
                block_id=bid,
                chapter_title=ch_title,
                section_title=sec_title,
                section_number=sec_num,
                block_type=bdata.get("block_type", "THEORY"),
                concept_id=cid,
                title=bdata.get("title", sec_title),
                content=bdata.get("content", ""),
                page_range=(start_p, end_p),
                bbox=bdata.get("bbox"),
                formulas=bdata.get("formulas", []),
                lexical_score=score_dict.get("sparse", 0.0),
                dense_score=score_dict.get("dense", 0.0),
                rrf_score=base_rrf,
                pedagogical_score=final_pedagogical_score,
                citation=citation_str
            )
            reranked_chunks.append(chunk)

        # Sort descending by final pedagogical score
        reranked_chunks.sort(key=lambda c: c.pedagogical_score, reverse=True)
        return reranked_chunks

    def retrieve(
        self,
        query: str,
        top_k: int = 3,
        active_concept_id: Optional[str] = None,
        prerequisite_gaps: Optional[List[str]] = None
    ) -> List[RetrievedChunk]:
        """
        Executes complete hybrid retrieval:
        Sparse FTS5 + Dense Cosine + RRF + Pedagogical Reranking -> top_k chunks.
        """
        # Clean query
        q_clean = query.strip()
        if not q_clean:
            return []

        sparse_hits = self._sparse_search(q_clean, top_n=20)
        dense_hits = self._dense_search(q_clean, top_n=20)

        # If both are empty, return empty
        if not sparse_hits and not dense_hits:
            return []

        # Merge with Reciprocal Rank Fusion
        rrf_scores = self._reciprocal_rank_fusion(sparse_hits, dense_hits, k=60)

        # Apply Deterministic Pedagogical Reranking
        reranked = self._pedagogical_rerank(
            candidate_scores=rrf_scores,
            query=q_clean,
            active_concept_id=active_concept_id,
            prerequisite_gaps=prerequisite_gaps
        )

        return reranked[:top_k]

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
                f"Excerpt: {c.content}{formula_text}\n"
            )
        lines.append("--- END CURRICULUM CONTEXT ---")
        return "\n".join(lines)
