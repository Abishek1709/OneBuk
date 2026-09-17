"""
OneBuk / IAECLS — Document Intelligence & Knowledge Packaging Tests (Phase 6.1)
=============================================================================
Verifies:
1. Pydantic DocumentTree AST schema validation & coordinate clamping.
2. Multi-column XY-Cut reading order sorting.
3. Equation detection, normalization, and canonical token generation.
4. Standalone SQLite .pkg bundle compilation.
5. FTS5 BM25 lexical querying, formula token lookups, and embedding round-trips.
"""

import os
import tempfile
from pathlib import Path
import pytest

from backend.core.document_schema import (
    DocumentTree, ChapterNode, SectionNode, ConceptBlockNode,
    BlockType, FormulaNode, BoundingBox
)
from backend.core.pdf_extractor import LayoutAwarePDFExtractor
from backend.core.knowledge_pack import KnowledgePackCompiler, KnowledgePack


class TestDocumentSchemaAST:
    """Validates structural constraints and serialization of DocumentTree AST."""

    def test_bounding_box_validation_and_clamping(self):
        # Valid box
        bbox = BoundingBox(page=1, x0=0.1, y0=0.2, x1=0.5, y1=0.6)
        assert bbox.page == 1
        assert bbox.x0 == 0.1
        assert bbox.x1 == 0.5

        # Inverted coordinates should clamp x1 to x0, y1 to y0
        inverted = BoundingBox(page=2, x0=0.8, y0=0.9, x1=0.2, y1=0.1)
        assert inverted.x1 >= inverted.x0
        assert inverted.y1 >= inverted.y0

    def test_ast_hierarchy_and_flattening(self):
        f = FormulaNode(
            formula_id="eq_ohm_01",
            latex="$$ V = I \\cdot R $$",
            canonical_token="MATH_EQ_V_IR",
            variables={"V": "Voltage", "I": "Current", "R": "Resistance"}
        )
        blk = ConceptBlockNode(
            block_id="blk_0001",
            block_type=BlockType.FORMULA_BLOCK,
            concept_id="EC_05",
            title="Ohm's Law",
            content="The potential difference V is directly proportional to current I.",
            latex_formulas=[f]
        )
        sec = SectionNode(
            section_id="sec_01",
            section_number="12.3",
            title="Ohm's Law",
            content_blocks=[blk]
        )
        ch = ChapterNode(
            chapter_id="ch_01",
            chapter_number=12,
            title="Electricity",
            sections=[sec]
        )
        doc = DocumentTree(
            document_id="doc_test_12",
            title="Class 10 Physics",
            hash_sha256="abcdef1234567890",
            total_pages=1,
            chapters=[ch]
        )

        blocks = doc.get_all_blocks()
        assert len(blocks) == 1
        assert blocks[0][0] == "Electricity"
        assert blocks[0][1] == "Ohm's Law"
        assert blocks[0][2].block_id == "blk_0001"

        formulas = doc.get_all_formulas()
        assert len(formulas) == 1
        assert formulas[0][1].canonical_token == "MATH_EQ_V_IR"


class TestLayoutAndExtraction:
    """Validates multi-column XY-Cut sorting, equation normalization, and classification."""

    def test_xycut_two_column_sorting(self):
        extractor = LayoutAwarePDFExtractor()
        # Simulate a 2-column page (width = 600)
        # 1. Header spanning across the page
        # 2. Right column block at y=100 (should be ordered AFTER left column block at y=150)
        # 3. Left column block at y=150
        # 4. Left column block at y=250
        # 5. Right column block at y=200
        raw_blocks = [
            {"x0": 50, "y0": 20, "x1": 550, "y1": 50, "text": "Header across page"},
            {"x0": 350, "y0": 100, "x1": 550, "y1": 140, "text": "Right column top"},
            {"x0": 50, "y0": 150, "x1": 250, "y1": 190, "text": "Left column middle"},
            {"x0": 50, "y0": 80, "x1": 250, "y1": 120, "text": "Left column top"},
            {"x0": 350, "y0": 200, "x1": 550, "y1": 240, "text": "Right column bottom"},
        ]

        sorted_blocks = extractor.sort_reading_order_xycut(raw_blocks, page_width=600.0)
        texts = [b["text"] for b in sorted_blocks]

        # Spanning header must come first
        assert texts[0] == "Header across page"
        # Left column items must precede right column items
        assert texts[1] == "Left column top"
        assert texts[2] == "Left column middle"
        assert texts[3] == "Right column top"
        assert texts[4] == "Right column bottom"

    def test_equation_extraction_and_tokens(self):
        extractor = LayoutAwarePDFExtractor()
        sample_text = "According to Ohm's law, V = I * R where V is potential and R is resistance. Also P = V * I."
        formulas = extractor.extract_equations(sample_text)
        tokens = [f.canonical_token for f in formulas]

        assert "MATH_EQ_V_IR" in tokens
        assert "MATH_EQ_P_VI" in tokens

    def test_pedagogical_classification(self):
        extractor = LayoutAwarePDFExtractor()
        assert extractor.classify_block_type("Electric potential is defined as the work done to move unit charge.") == BlockType.DEFINITION
        assert extractor.classify_block_type("Example 12.1: A current of 0.5 A is drawn by a filament of an electric bulb for 10 minutes.") == BlockType.WORKED_EXAMPLE
        assert extractor.classify_block_type("Activity 12.2: Set up a circuit with a battery and a nichrome wire.") == BlockType.ACTIVITY
        assert extractor.classify_block_type("What you have learnt: Electric current is the flow of electric charges.") == BlockType.SUMMARY


class TestKnowledgePackCompilationAndQuery:
    """Validates creation of SQLite .pkg bundle, FTS5 lexical search, and metadata."""

    @pytest.fixture
    def sample_pkg(self):
        content = """# Chapter 1: Electricity
## 1.1 Electric Current
Electric current is expressed by the amount of charge flowing per unit time. I = Q / t. The unit is ampere.
## 1.2 Ohm's Law
The potential difference across ends of a conductor is directly proportional to current. V = I * R.
Resistance is measured in ohms."""

        extractor = LayoutAwarePDFExtractor()
        doc_tree = extractor.parse_text_or_markdown(content, title="Test Electricity")

        with tempfile.TemporaryDirectory() as tmpdir:
            pkg_path = Path(tmpdir) / "test_electricity.pkg"
            mock_embeddings = {
                "blk_0001": [0.1, 0.2, 0.3, 0.4],
                "blk_0002": [0.5, 0.6, 0.7, 0.8]
            }
            KnowledgePackCompiler.compile(doc_tree, pkg_path, embeddings=mock_embeddings)
            yield pkg_path

    def test_pack_metadata_and_structure(self, sample_pkg):
        with KnowledgePack(sample_pkg) as pack:
            meta = pack.get_metadata()
            assert meta["title"] == "Test Electricity"
            assert int(meta["block_count"]) >= 2

            blocks = pack.get_all_blocks()
            assert len(blocks) >= 2

            # Query specific block
            blk1 = pack.get_block(blocks[0]["block_id"])
            assert blk1 is not None
            assert blk1["chapter_title"] == "Chapter 1: Electricity"
            assert blk1["section_title"] == "Electric Current"

    def test_pack_fts5_lexical_search(self, sample_pkg):
        with KnowledgePack(sample_pkg) as pack:
            # Natural language query
            results = pack.search_lexical("ampere unit", limit=5)
            assert len(results) >= 1
            assert "ampere" in results[0]["content"].lower()

            # Formula token query
            eq_results = pack.search_lexical("MATH_EQ_V_IR", limit=5)
            assert len(eq_results) >= 1
            assert "V = I * R" in eq_results[0]["content"]

    def test_pack_embeddings_roundtrip(self, sample_pkg):
        with KnowledgePack(sample_pkg) as pack:
            embeddings = pack.get_all_embeddings()
            assert len(embeddings) >= 2
            assert "blk_0001" in embeddings
            assert len(embeddings["blk_0001"]) == 4
            assert abs(embeddings["blk_0001"][0] - 0.1) < 1e-5
