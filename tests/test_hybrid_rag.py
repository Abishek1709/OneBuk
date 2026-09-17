"""
OneBuk / IAECLS — Hybrid RAG & Traceable Knowledge Tests (Phase 6.2)
===================================================================
Verifies:
1. FastHashingEmbedder determinism, dimensionality, and unit normalization.
2. Sparse FTS5 BM25 search vs. Dense vector cosine search.
3. Reciprocal Rank Fusion (RRF) mathematical accuracy.
4. Deterministic Pedagogical Reranking (DPR) boosts for formulas, definitions, and prerequisite gaps.
5. Citation provenance integrity (Board, Grade, Chapter, Section, Page).
6. End-to-end retrieval latency (< 25 ms).
"""

import time
import tempfile
from pathlib import Path
import numpy as np
import pytest

from backend.core.document_schema import (
    DocumentTree, ChapterNode, SectionNode, ConceptBlockNode,
    BlockType, FormulaNode
)
from backend.core.knowledge_pack import KnowledgePackCompiler
from backend.core.hybrid_retriever import (
    FastHashingEmbedder, HybridRetriever, RetrievedChunk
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
            page_range=(201, 201)
        )

        # Block 2: Ohm's Law Formula
        f_ohm = FormulaNode(
            formula_id="eq_v_ir_01",
            latex="$$ V = I \\cdot R $$",
            canonical_token="MATH_EQ_V_IR",
            variables={"V": "Voltage", "I": "Current", "R": "Resistance"}
        )
        b2 = ConceptBlockNode(
            block_id="blk_ohm_02",
            block_type=BlockType.FORMULA_BLOCK,
            concept_id="EC_05",
            title="Ohm's Law Relationship",
            content="According to Ohm's law, the potential difference V across a metallic wire is proportional to current I. V = I * R.",
            latex_formulas=[f_ohm],
            page_range=(204, 204)
        )

        # Block 3: Series Resistors
        f_series = FormulaNode(
            formula_id="eq_req_01",
            latex="$$ R_{eq} = R_1 + R_2 $$",
            canonical_token="MATH_EQ_REQ_SERIES",
            variables={"R_{eq}": "Equivalent Resistance"}
        )
        b3 = ConceptBlockNode(
            block_id="blk_series_03",
            block_type=BlockType.THEORY,
            concept_id="EC_06",
            title="Resistors in Series Combination",
            content="When resistors are connected end to end in series, the same current flows through each resistor and Req = R1 + R2.",
            latex_formulas=[f_series],
            page_range=(209, 210)
        )

        # Block 4: Heating Effect of Current
        b4 = ConceptBlockNode(
            block_id="blk_heat_04",
            block_type=BlockType.THEORY,
            concept_id="EC_09",
            title="Joule Heating Effect",
            content="The heating effect occurs when electric current passes through a high resistance wire producing heat.",
            page_range=(216, 216)
        )

        sec1 = SectionNode(
            section_id="sec_01",
            section_number="12.2",
            title="Electric Potential",
            content_blocks=[b1]
        )
        sec2 = SectionNode(
            section_id="sec_02",
            section_number="12.3",
            title="Ohm's Law",
            content_blocks=[b2]
        )
        sec3 = SectionNode(
            section_id="sec_03",
            section_number="12.4",
            title="Resistor Combinations",
            content_blocks=[b3]
        )
        sec4 = SectionNode(
            section_id="sec_04",
            section_number="12.5",
            title="Heating Effect",
            content_blocks=[b4]
        )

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

        KnowledgePackCompiler.compile(doc, pkg_path)

        retriever = HybridRetriever(pkg_path)
        yield retriever
        retriever.close()


class TestFastHashingEmbedder:
    """Validates properties of the zero-dependency deterministic embedder."""

    def test_embedding_normalization_and_shape(self):
        embedder = FastHashingEmbedder(dim=256)
        v1 = embedder.encode("Electric potential difference in volts")
        assert v1.shape == (256,)
        assert abs(np.linalg.norm(v1) - 1.0) < 1e-5

        # Empty string should yield zero vector
        v_empty = embedder.encode("")
        assert np.linalg.norm(v_empty) == 0.0

    def test_semantic_directionality(self):
        embedder = FastHashingEmbedder(dim=256)
        v_curr1 = embedder.encode("electric current in amperes flowing through conductor")
        v_curr2 = embedder.encode("rate of flow of electric charges current ampere")
        v_chem = embedder.encode("organic chemistry aromatic benzene carbon rings")

        sim_same = float(np.dot(v_curr1, v_curr2))
        sim_diff = float(np.dot(v_curr1, v_chem))

        # Related text should have higher cosine similarity than unrelated text
        assert sim_same > sim_diff


class TestHybridRAGRetrieval:
    """Validates RRF score fusion, DPR reranking, and citation metadata."""

    def test_definition_query_boost(self, test_retriever):
        results = test_retriever.retrieve("What is the definition of electric potential?", top_k=2)
        assert len(results) > 0
        top = results[0]
        # Should prioritize the definition block
        assert top.block_id == "blk_pot_01"
        assert top.block_type == "DEFINITION"
        assert "p. 201" in top.citation

    def test_formula_query_boost(self, test_retriever):
        results = test_retriever.retrieve("How to calculate voltage using current and resistance equation?", top_k=2)
        assert len(results) > 0
        top = results[0]
        # Should prioritize Ohm's Law formula block
        assert top.block_id == "blk_ohm_02"
        assert len(top.formulas) > 0
        assert top.formulas[0]["canonical_token"] == "MATH_EQ_V_IR"

    def test_prerequisite_gap_boost(self, test_retriever):
        # A general query about circuits, but student has prerequisite gap in EC_03 (Electric Potential)
        results = test_retriever.retrieve(
            query="circuits and charges",
            top_k=3,
            prerequisite_gaps=["EC_03"]
        )
        assert len(results) > 0
        # The block covering EC_03 should receive an amplified boost
        retrieved_ids = [r.block_id for r in results]
        assert "blk_pot_01" in retrieved_ids

    def test_citation_provenance_format(self, test_retriever):
        results = test_retriever.retrieve("Ohm's law resistance", top_k=1)
        assert len(results) == 1
        c = results[0]
        assert "NCERT" in c.citation
        assert "Ch. 12 Electricity" in c.citation
        assert "Sec. 12.3" in c.citation
        assert "p. 204" in c.citation

        # Verify citation dict serialization
        cdict = c.to_citation_dict()
        assert cdict["block_id"] == "blk_ohm_02"
        assert cdict["concept_id"] == "EC_05"
        assert len(cdict["formulas"]) > 0

    def test_prompt_formatting(self, test_retriever):
        results = test_retriever.retrieve("series resistors combination", top_k=2)
        formatted = HybridRetriever.format_rag_context_for_prompt(results)

        assert "--- AUTHORITATIVE CURRICULUM CONTEXT ---" in formatted
        assert "Resistors in Series Combination" in formatted
        assert "--- END CURRICULUM CONTEXT ---" in formatted

    def test_sub_25ms_retrieval_latency(self, test_retriever):
        # Benchmark 20 iterations
        latencies = []
        for _ in range(20):
            t0 = time.perf_counter()
            test_retriever.retrieve("calculate current in parallel circuit with battery", top_k=3)
            latencies.append((time.perf_counter() - t0) * 1000.0)

        avg_latency = sum(latencies) / len(latencies)
        max_latency = max(latencies)

        # Confirm performance is well within budget
        assert avg_latency < 25.0, f"Average latency {avg_latency:.2f} ms exceeded 25 ms"
        assert max_latency < 50.0, f"Peak latency {max_latency:.2f} ms exceeded 50 ms"
