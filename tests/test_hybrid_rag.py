"""
OneBuk / IAECLS — Hybrid RAG & Traceable Knowledge Tests (Phase 6.2)
===================================================================
Comprehensive test suite verifying all 20 required acceptance tests:
1. Embedder determinism
2. Vector dimension
3. Vector byte size
4. Zero / empty input
5. FTS5 retrieval
6. Dense retrieval
7. Cosine correctness
8. RRF correctness
9. Deterministic tie-breaking
10. Formula retrieval
11. DPR formula prioritization
12. Provenance preservation
13. Package loading and compatibility validation
14. Missing and corrupt embedding handling
15. Full hybrid retrieval
16. Retrieval trace
17. Student-independent retrieval
18. Optional student-aware DPR
19. 2,000 chunk latency benchmark (< 25 ms)
20. Regression against Phase 6.1 compiled package
Plus: Offline network isolation verification.
"""

import time
import json
import struct
import socket
import tempfile
from pathlib import Path
from unittest.mock import patch
import numpy as np
import pytest

from backend.core.document_schema import (
    DocumentTree, ChapterNode, SectionNode, ConceptBlockNode,
    BlockType, FormulaNode, BoundingBox
)
from backend.core.knowledge_pack import KnowledgePackCompiler, KnowledgePack
from backend.core.hybrid_retriever import (
    FastHashingEmbedder, HybridRetriever, RetrievedChunk, EmbeddingProvider
)


@pytest.fixture
def test_retriever():
    """Creates a temporary knowledge pack with varied pedagogical blocks and returns a HybridRetriever."""
    with tempfile.TemporaryDirectory() as tmpdir:
        pkg_path = Path(tmpdir) / "test_rag.pkg"

        # Block 1: Definition of Electric Potential
        b1 = ConceptBlockNode(
            block_id="blk_pot_01",
            block_type=BlockType.DEFINITION,
            concept_id="EC_03",
            title="Definition of Potential Difference",
            content="Electric potential difference is defined as the work done in moving a unit positive charge between two points.",
            page_range=(201, 201),
            bbox=BoundingBox(page=201, x0=0.1, y0=0.1, x1=0.9, y1=0.3)
        )

        # Block 2: Ohm's Law Formula
        f_ohm = FormulaNode(
            formula_id="eq_v_ir_01",
            latex="$$ V = I \\cdot R $$",
            canonical_token="MATH_EQ_V_IR",
            original="V = I * R",
            normalized="V = I * R",
            variables={"V": "Voltage", "I": "Current", "R": "Resistance"}
        )
        b2 = ConceptBlockNode(
            block_id="blk_ohm_02",
            block_type=BlockType.FORMULA_BLOCK,
            concept_id="EC_05",
            title="Ohm's Law Relationship",
            content="According to Ohm's law, the potential difference V across a metallic wire is proportional to current I. V = I * R.",
            latex_formulas=[f_ohm],
            page_range=(204, 204),
            bbox=BoundingBox(page=204, x0=0.1, y0=0.35, x1=0.9, y1=0.55)
        )

        # Block 3: Series Resistors
        f_series = FormulaNode(
            formula_id="eq_req_01",
            latex="$$ R_{eq} = R_1 + R_2 $$",
            canonical_token="MATH_EQ_REQ_SERIES",
            original="Req = R1 + R2",
            normalized="Req = R1 + R2",
            variables={"R_{eq}": "Equivalent Resistance"}
        )
        b3 = ConceptBlockNode(
            block_id="blk_series_03",
            block_type=BlockType.THEORY,
            concept_id="EC_06",
            title="Resistors in Series Combination",
            content="When resistors are connected end to end in series, the same current flows through each resistor and Req = R1 + R2.",
            latex_formulas=[f_series],
            page_range=(209, 210),
            bbox=BoundingBox(page=209, x0=0.1, y0=0.6, x1=0.9, y1=0.8)
        )

        # Block 4: Heating Effect of Current
        b4 = ConceptBlockNode(
            block_id="blk_heat_04",
            block_type=BlockType.THEORY,
            concept_id="EC_09",
            title="Joule Heating Effect",
            content="The heating effect occurs when electric current passes through a high resistance wire producing heat.",
            page_range=(216, 216),
            bbox=BoundingBox(page=216, x0=0.1, y0=0.82, x1=0.9, y1=0.95)
        )

        sec1 = SectionNode(section_id="sec_01", section_number="12.2", title="Electric Potential", content_blocks=[b1])
        sec2 = SectionNode(section_id="sec_02", section_number="12.3", title="Ohm's Law", content_blocks=[b2])
        sec3 = SectionNode(section_id="sec_03", section_number="12.4", title="Resistor Combinations", content_blocks=[b3])
        sec4 = SectionNode(section_id="sec_04", section_number="12.5", title="Heating Effect", content_blocks=[b4])

        ch = ChapterNode(
            chapter_id="ch_12",
            chapter_number=12,
            title="Electricity",
            sections=[sec1, sec2, sec3, sec4]
        )

        doc = DocumentTree(
            document_id="doc_rag_test",
            title="Class 10 Physics",
            author_or_board="NCERT",
            hash_sha256="test_hash_123456",
            total_pages=220,
            chapters=[ch]
        )

        # Precompute dense embeddings
        embedder = FastHashingEmbedder()
        embs = {}
        for blk in [b1, b2, b3, b4]:
            text = f"{blk.title} {blk.content}"
            embs[blk.block_id] = embedder.encode(text).tolist()

        KnowledgePackCompiler.compile(doc, pkg_path, embeddings=embs)

        retriever = HybridRetriever(pkg_path)
        yield retriever
        retriever.close()


# ============================================================================
# 1. EMBEDDER TESTS (TESTS 1 - 4)
# ============================================================================
class TestEmbedderSpecification:
    """Validates FastHashingEmbedder against exact architectural requirements."""

    def test_01_embedder_determinism(self):
        """Invariant: embed(t) == embed(t) across runs and instances."""
        e1 = FastHashingEmbedder(dim=256)
        e2 = FastHashingEmbedder(dim=256)
        t = "Ohm's law states that V = I * R across a conductor."
        v1 = e1.encode(t)
        v2 = e2.encode(t)
        assert np.array_equal(v1, v2)
        assert e1.provider_name == "fast_hash"
        assert e1.version == "1"

    def test_02_vector_dimension(self):
        """Verifies exact 256 dimensions."""
        embedder = FastHashingEmbedder(dim=256)
        v = embedder.encode("electric current in amperes")
        assert v.shape == (256,)
        assert embedder.dimension == 256
        assert embedder.dtype == "float32"

    def test_03_vector_byte_size(self):
        """Verifies 256 * 4 bytes = 1024 bytes per vector."""
        embedder = FastHashingEmbedder(dim=256)
        v = embedder.encode("resistance in ohms")
        raw_bytes = v.tobytes()
        assert len(raw_bytes) == 1024
        assert struct.calcsize("256f") == 1024

    def test_04_zero_empty_input(self):
        """Empty, whitespace, or stripped strings must produce zero vector without NaN."""
        embedder = FastHashingEmbedder(dim=256)
        v_empty = embedder.encode("")
        assert np.linalg.norm(v_empty) == 0.0
        assert not np.isnan(v_empty).any()

        v_ws = embedder.encode("   \n\t  ")
        assert np.linalg.norm(v_ws) == 0.0

        v_symbols = embedder.encode("@#$%^&*()")
        assert isinstance(v_symbols, np.ndarray)
        assert not np.isnan(v_symbols).any()

    def test_semantic_directionality(self):
        """Legacy test: Related text should have higher cosine similarity than unrelated text."""
        embedder = FastHashingEmbedder(dim=256)
        v_curr1 = embedder.encode("electric current in amperes flowing through conductor")
        v_curr2 = embedder.encode("rate of flow of electric charges current ampere")
        v_chem = embedder.encode("organic chemistry aromatic benzene carbon rings")

        sim_same = float(np.dot(v_curr1, v_curr2))
        sim_diff = float(np.dot(v_curr1, v_chem))
        assert sim_same > sim_diff


# ============================================================================
# 2. RETRIEVAL MODALITY & MATH TESTS (TESTS 5 - 9)
# ============================================================================
class TestRetrievalModalitiesAndMath:
    """Validates FTS5 sparse, dense cosine, RRF fusion, and deterministic tie-breaking."""

    def test_05_fts5_retrieval(self, test_retriever):
        """Verifies SQLite FTS5 BM25 retrieval and SQL injection safety."""
        hits = test_retriever._sparse_search("electric potential", top_n=5)
        assert len(hits) > 0
        top_id, top_score = hits[0]
        assert top_id == "blk_pot_01"
        assert top_score > 0.0

        # SQL injection attempt must not crash
        inj_hits = test_retriever._sparse_search("' OR '1'='1' --", top_n=5)
        assert isinstance(inj_hits, list)

    def test_06_dense_retrieval(self, test_retriever):
        """Verifies in-process NumPy cosine similarity search."""
        hits = test_retriever._dense_search("heating effect of electric current in wire", top_n=5)
        assert len(hits) > 0
        bids = [bid for bid, score in hits]
        assert "blk_heat_04" in bids
        for _, s in hits:
            assert 0.0 < s <= 1.0001

    def test_07_cosine_correctness(self):
        """Verifies analytical properties of cosine similarity."""
        v1 = np.array([1.0, 0.0, 0.0], dtype=np.float32)
        v2 = np.array([1.0, 0.0, 0.0], dtype=np.float32)
        v_ortho = np.array([0.0, 1.0, 0.0], dtype=np.float32)
        v_zero = np.zeros(3, dtype=np.float32)

        # Identical
        assert abs(float(np.dot(v1, v2)) - 1.0) < 1e-6
        # Orthogonal
        assert abs(float(np.dot(v1, v_ortho))) < 1e-6
        # Zero vector dot product
        assert abs(float(np.dot(v1, v_zero))) < 1e-6

    def test_08_rrf_correctness(self):
        """Verifies canonical Reciprocal Rank Fusion: RRF(d) = sum(1 / (k + rank))."""
        k = 60
        sparse = [("doc_A", 10.0), ("doc_B", 5.0)]
        dense = [("doc_B", 0.9), ("doc_C", 0.8)]

        scores = HybridRetriever.reciprocal_rank_fusion(sparse, dense, k=k)

        # doc_A: sparse rank 1, dense rank None
        assert abs(scores["doc_A"]["rrf"] - (1.0 / (k + 1))) < 1e-6
        assert scores["doc_A"]["sources"] == ["fts5"]

        # doc_B: sparse rank 2, dense rank 1
        expected_b = (1.0 / (k + 2)) + (1.0 / (k + 1))
        assert abs(scores["doc_B"]["rrf"] - expected_b) < 1e-6
        assert set(scores["doc_B"]["sources"]) == {"fts5", "dense"}

        # doc_C: sparse rank None, dense rank 2
        assert abs(scores["doc_C"]["rrf"] - (1.0 / (k + 2))) < 1e-6
        assert scores["doc_C"]["sources"] == ["dense"]

    def test_09_deterministic_tie_breaking(self, test_retriever):
        """Verifies that equal-scoring candidates break ties stably by chunk_id ASC."""
        candidate_scores = {
            "blk_series_03": {"rrf": 0.02, "sparse_score": 1.0, "dense_score": 1.0, "sources": ["dense"]},
            "blk_heat_04": {"rrf": 0.02, "sparse_score": 1.0, "dense_score": 1.0, "sources": ["dense"]}
        }
        res1 = test_retriever._pedagogical_rerank(candidate_scores, query="unrelated query", detected_formula_tokens=[])
        res2 = test_retriever._pedagogical_rerank(candidate_scores, query="unrelated query", detected_formula_tokens=[])

        ids1 = [c.chunk_id for c in res1]
        ids2 = [c.chunk_id for c in res2]
        assert ids1 == ids2
        assert ids1 == ["blk_heat_04", "blk_series_03"]


# ============================================================================
# 3. PEDAGOGICAL & FORMULA TESTS (TESTS 10 - 12)
# ============================================================================
class TestPedagogicalRetrieval:
    """Validates formula detection, DPR prioritization, and provenance."""

    def test_10_formula_retrieval(self, test_retriever):
        """Detects canonical formula tokens in query and includes them in retrieval result."""
        results = test_retriever.retrieve("What is the formula V = I * R for Ohm's law?", top_k=2)
        assert len(results) > 0
        top = results[0]
        assert top.chunk_id == "blk_ohm_02"
        assert len(top.formula_matches) > 0
        assert any(t in ("OHMS_LAW", "MATH_EQ_V_IR") for t in top.formula_matches)

    def test_11_dpr_formula_prioritization(self, test_retriever):
        """Verifies DPR formula query boost prioritizes formula block over generic text."""
        results = test_retriever.retrieve("How to calculate voltage using current and resistance equation?", top_k=2)
        assert len(results) > 0
        top = results[0]
        assert top.chunk_id == "blk_ohm_02"
        assert top.block_type == "FORMULA_BLOCK"

    def test_12_provenance_preservation(self, test_retriever):
        """Every result must preserve exact page, bbox, section, and source hash."""
        results = test_retriever.retrieve("potential difference work done", top_k=1)
        assert len(results) == 1
        chunk = results[0]
        assert chunk.page == 201
        assert chunk.bbox is not None
        assert len(chunk.bbox) == 4
        assert chunk.source_document_hash == "test_hash_123456"
        assert "Electric Potential" in chunk.section
        assert chunk.chapter == "Electricity"

        # Check .to_dict() representation
        d = chunk.to_dict()
        assert d["chunk_id"] == "blk_pot_01"
        assert d["page"] == 201
        assert d["source_document_hash"] == "test_hash_123456"
        assert "retrieval_sources" in d

    def test_definition_query_boost(self, test_retriever):
        """Legacy test: Definition queries prioritize DEFINITION block."""
        results = test_retriever.retrieve("What is the definition of electric potential?", top_k=2)
        assert len(results) > 0
        top = results[0]
        assert top.block_id == "blk_pot_01"
        assert top.block_type == "DEFINITION"


# ============================================================================
# 4. PACKAGE COMPATIBILITY & CORRUPTION TESTS (TESTS 13 - 14)
# ============================================================================
class TestPackageCompatibilityAndCorruption:
    """Validates strict compatibility checks, corruption detection, and missing embedding fallback."""

    def test_13_package_loading_and_compatibility(self, test_retriever):
        """Loading a valid package succeeds; incompatible schema version raises ValueError."""
        assert test_retriever.pack.check_integrity() is True

        with tempfile.TemporaryDirectory() as tmpdir:
            bad_pkg = Path(tmpdir) / "incompatible.pkg"
            doc = DocumentTree(document_id="doc_bad", title="Bad", hash_sha256="abc", total_pages=1, chapters=[])
            KnowledgePackCompiler.compile(doc, bad_pkg)

            # Corrupt the schema_version to an unsupported major version
            pack = KnowledgePack(bad_pkg)
            pack._conn.execute("UPDATE pack_metadata SET value = '99.0.0' WHERE key = 'schema_version';")
            pack._conn.commit()
            pack.close()

            with pytest.raises(ValueError, match="Incompatible schema version"):
                HybridRetriever(bad_pkg)

    def test_14_missing_and_corrupt_embedding_handling(self):
        """Missing embeddings generate on-the-fly; corrupt byte lengths raise ValueError."""
        with tempfile.TemporaryDirectory() as tmpdir:
            pkg_path = Path(tmpdir) / "test_embeddings.pkg"
            b = ConceptBlockNode(block_id="b1", block_type=BlockType.THEORY, title="T", content="Content text")
            sec = SectionNode(section_id="s1", section_number="1", title="Sec", content_blocks=[b])
            ch = ChapterNode(chapter_id="c1", chapter_number=1, title="Ch", sections=[sec])
            doc = DocumentTree(document_id="d1", title="Doc", hash_sha256="h1", total_pages=1, chapters=[ch])

            # Compile without embeddings
            KnowledgePackCompiler.compile(doc, pkg_path, embeddings=None)

            # 1. Missing embeddings should fallback to on-the-fly generation gracefully
            with HybridRetriever(pkg_path) as ret:
                assert "b1" in ret._doc_embeddings
                assert len(ret._doc_embeddings["b1"]) == 256

            # 2. Corrupt embeddings (e.g. 100 bytes instead of 1024) must raise ValueError
            pack = KnowledgePack(pkg_path)
            corrupt_blob = b"X" * 100
            pack._conn.execute("UPDATE chunks SET embedding_blob = ?, embedding_bytes = ? WHERE block_id = 'b1';", (corrupt_blob, corrupt_blob))
            pack._conn.commit()
            pack.close()

            with pytest.raises(ValueError, match="Corrupt embedding bytes"):
                HybridRetriever(pkg_path)


# ============================================================================
# 5. FULL PIPELINE, TRACE & STUDENT COGNITIVE INDEPENDENCE (TESTS 15 - 18)
# ============================================================================
class TestPipelineTraceAndIndependence:
    """Validates full retrieval pipeline, trace generation, and cognitive state boundary."""

    def test_15_full_hybrid_retrieval(self, test_retriever):
        """End-to-end retrieve() returning structured top_k chunks."""
        results = test_retriever.retrieve("Ohm's law resistance", top_k=2)
        assert len(results) == 2
        for r in results:
            d = r.to_dict()
            assert "chunk_id" in d
            assert "score" in d
            assert "rank" in d
            assert "text" in d
            assert "source_document_hash" in d

    def test_16_retrieval_trace(self, test_retriever):
        """Verifies structured, machine-readable retrieval trace."""
        test_retriever.retrieve("calculate voltage in circuit", top_k=2)
        trace = test_retriever.get_last_trace()

        assert trace is not None
        assert "query" in trace
        assert "normalized_query" in trace
        assert "fts_results" in trace
        assert "dense_results" in trace
        assert "rrf_results" in trace
        assert "dpr_results" in trace
        assert "latency_ms" in trace
        assert "total_ms" in trace["latency_ms"]
        assert trace["embedding_provider"] == "fast_hash"

    def test_17_student_independent_retrieval(self, test_retriever):
        """Retriever must operate normally with student_id=None."""
        r1 = test_retriever.retrieve("Ohm's law", top_k=2, student_id=None)
        assert len(r1) > 0

    def test_18_optional_student_aware_dpr(self, test_retriever):
        """Providing prerequisite_gaps boosts remediation chunk without mutating external state."""
        # Query mentioning circuits with student gap in EC_03 (Electric Potential)
        results = test_retriever.retrieve(
            query="circuits and electrical charges",
            top_k=3,
            prerequisite_gaps=["EC_03"]
        )
        assert len(results) > 0
        bids = [r.chunk_id for r in results]
        assert "blk_pot_01" in bids


# ============================================================================
# 6. LATENCY BENCHMARK, REGRESSION & OFFLINE VERIFICATION (TESTS 19 - 21)
# ============================================================================
class TestBenchmarkRegressionAndIsolation:
    """Validates 2,000 chunk latency budget, Phase 6.1 package regression, and offline isolation."""

    def test_19_2000_chunk_benchmark(self):
        """Benchmarks 2,000 chunks; verifies retrieval latency < 25 ms."""
        embedder = FastHashingEmbedder(dim=256)
        with tempfile.TemporaryDirectory() as tmpdir:
            pkg_path = Path(tmpdir) / "benchmark_2000.pkg"

            # Build 2,000 synthetic realistic chunks
            blocks = []
            embs = {}
            for i in range(2000):
                bid = f"bench_blk_{i:04d}"
                text = f"Educational concept {i} discussing Ohm's law, voltage {i % 10}V, current {i % 5}A, and resistance."
                b = ConceptBlockNode(
                    block_id=bid,
                    block_type=BlockType.THEORY,
                    title=f"Topic {i}",
                    content=text,
                    page_range=(1 + i // 10, 1 + i // 10)
                )
                blocks.append(b)
                embs[bid] = embedder.encode(f"{b.title} {b.content}").tolist()

            sec = SectionNode(section_id="sec_bench", section_number="1.1", title="Benchmark Section", content_blocks=blocks)
            ch = ChapterNode(chapter_id="ch_bench", chapter_number=1, title="Benchmark Chapter", sections=[sec])
            doc = DocumentTree(document_id="doc_bench", title="Benchmark Physics", hash_sha256="bench_hash", total_pages=200, chapters=[ch])
            KnowledgePackCompiler.compile(doc, pkg_path, embeddings=embs)

            with HybridRetriever(pkg_path) as retriever:
                # Warmup run
                retriever.retrieve("Ohm's law resistance calculation", top_k=3)

                # Benchmark 20 iterations
                latencies = []
                for _ in range(20):
                    t0 = time.perf_counter()
                    retriever.retrieve("Ohm's law resistance calculation", top_k=3)
                    latencies.append((time.perf_counter() - t0) * 1000.0)

                median_latency = float(np.median(latencies))
                p95_latency = float(np.percentile(latencies, 95))

                assert median_latency < 25.0, f"Median latency {median_latency:.2f} ms exceeded 25 ms budget"
                assert p95_latency < 60.0, f"P95 latency {p95_latency:.2f} ms exceeded 60 ms target"

    def test_20_regression_against_phase_6_1_package(self):
        """Retrieval against canonical compiled DATA/knowledge_packs/physics_electricity.pkg."""
        pkg_path = Path("DATA/knowledge_packs/physics_electricity.pkg")
        if not pkg_path.exists():
            pytest.skip("Canonical knowledge pack not found on disk")

        with HybridRetriever(pkg_path) as retriever:
            results = retriever.retrieve("What is Ohm's law and electrical resistance?", top_k=3)
            assert len(results) > 0
            top = results[0]
            assert "Electricity" in top.chapter
            assert "Ohm's Law" in top.section or "Resistance" in top.text
            assert top.page >= 200
            assert "NCERT" in top.citation

    def test_21_offline_operation(self, test_retriever):
        """Asserts zero network calls occur during retrieval (offline operation)."""
        def blocked_socket(*args, **kwargs):
            raise RuntimeError("Network socket call attempted during offline retrieval!")

        with patch("socket.socket", side_effect=blocked_socket):
            results = test_retriever.retrieve("voltage and resistance calculation", top_k=3)
            assert len(results) > 0
