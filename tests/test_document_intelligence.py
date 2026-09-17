"""
OneBuk / IAECLS — Phase 6.1 Document Intelligence & Knowledge Packaging Test Suite
================================================================================
Comprehensive verification covering all 20 required acceptance tests:
1. DocumentTree schema validation
2. Metadata extraction
3. Source SHA256 determinism
4. Single-column ordering
5. Multi-column ordering (XY-Cut)
6. Headings detection
7. Paragraphs preservation
8. Equations detection
9. Equation normalization (original vs canonical)
10. Tables structural preservation
11. Figures / diagrams & captions
12. Provenance coordinate & page traceability
13. Bounding box clamping and serialization
14. Deterministic structural chunking
15. .pkg bundle creation
16. SQLite PRAGMA integrity_check
17. Package version metadata
18. Package portability across paths
19. Malformed / empty input handling
20. Repeated compilation determinism

Also includes explicit 6-scenario reading-order fidelity benchmark:
A. Single-column page
B. Two-column page
C. Heading followed by paragraph
D. Paragraph + equation
E. Figure + caption
F. Table + surrounding text
"""

import os
import shutil
import sqlite3
import tempfile
from pathlib import Path
import pytest

from backend.core.document_schema import (
    DocumentTree, ChapterNode, SectionNode, ConceptBlockNode,
    BlockType, FormulaNode, TableNode, FigureNode, BoundingBox, ProvenanceRecord
)
from backend.core.pdf_extractor import LayoutAwarePDFExtractor
from backend.core.knowledge_pack import KnowledgePackCompiler, KnowledgePack, SCHEMA_VERSION


class TestDocumentIntelligencePhase61:
    """Comprehensive 20-point validation suite for Phase 6.1 Document Intelligence."""

    # ─────────────────────────────────────────────────────────────────────────
    # 1. DocumentTree schema validation
    # ─────────────────────────────────────────────────────────────────────────
    def test_01_document_tree_schema_validation(self):
        doc = DocumentTree(
            document_id="doc_schema_test",
            title="Physics Electricity",
            hash_sha256="1234567890abcdef",
            total_pages=12,
            chapters=[]
        )
        assert doc.document_id == "doc_schema_test"
        assert doc.title == "Physics Electricity"
        assert doc.source_hash == "1234567890abcdef"
        assert doc.page_count == 12

    # ─────────────────────────────────────────────────────────────────────────
    # 2. Metadata extraction
    # ─────────────────────────────────────────────────────────────────────────
    def test_02_metadata_extraction(self):
        extractor = LayoutAwarePDFExtractor()
        content = "# Chapter 12: Electricity\n## 12.1 Electric Current\nCurrent flows through conductors."
        doc = extractor.parse_text_or_markdown(content, title="NCERT Physics", source_filename="ncert_ch12.md")
        assert doc.title == "NCERT Physics"
        assert doc.author == "NCERT"
        assert doc.subject == "Science / Physics"
        assert doc.source_filename == "ncert_ch12.md"
        assert len(doc.chapters) == 1
        assert doc.chapters[0].title == "Electricity"

    # ─────────────────────────────────────────────────────────────────────────
    # 3. Source SHA256 determinism
    # ─────────────────────────────────────────────────────────────────────────
    def test_03_source_sha256(self):
        extractor = LayoutAwarePDFExtractor()
        content = "Identical educational text content across two passes."
        with tempfile.NamedTemporaryFile("w", delete=False, encoding="utf-8") as f1, \
             tempfile.NamedTemporaryFile("w", delete=False, encoding="utf-8") as f2:
            f1.write(content)
            f2.write(content)
            p1 = Path(f1.name)
            p2 = Path(f2.name)

        try:
            h1 = extractor.compute_file_hash(p1)
            h2 = extractor.compute_file_hash(p2)
            assert h1 == h2
            assert len(h1) == 64
        finally:
            p1.unlink(missing_ok=True)
            p2.unlink(missing_ok=True)

    # ─────────────────────────────────────────────────────────────────────────
    # 4. Single-column ordering
    # ─────────────────────────────────────────────────────────────────────────
    def test_04_single_column_ordering(self):
        extractor = LayoutAwarePDFExtractor()
        raw_blocks = [
            {"x0": 50, "y0": 300, "x1": 500, "y1": 350, "text": "Third paragraph"},
            {"x0": 50, "y0": 100, "x1": 500, "y1": 150, "text": "First heading"},
            {"x0": 50, "y0": 200, "x1": 500, "y1": 250, "text": "Second paragraph"},
        ]
        sorted_b = extractor.sort_reading_order_xycut(raw_blocks, page_width=600.0)
        texts = [b["text"] for b in sorted_b]
        assert texts == ["First heading", "Second paragraph", "Third paragraph"]

    # ─────────────────────────────────────────────────────────────────────────
    # 5. Multi-column ordering (XY-Cut)
    # ─────────────────────────────────────────────────────────────────────────
    def test_05_multi_column_ordering(self):
        extractor = LayoutAwarePDFExtractor()
        raw_blocks = [
            {"x0": 50, "y0": 20, "x1": 550, "y1": 60, "text": "Spanning Header"},
            {"x0": 340, "y0": 100, "x1": 550, "y1": 140, "text": "Right Column 1"},
            {"x0": 50, "y0": 100, "x1": 260, "y1": 140, "text": "Left Column 1"},
            {"x0": 50, "y0": 160, "x1": 260, "y1": 200, "text": "Left Column 2"},
            {"x0": 340, "y0": 160, "x1": 550, "y1": 200, "text": "Right Column 2"},
        ]
        sorted_b = extractor.sort_reading_order_xycut(raw_blocks, page_width=600.0)
        texts = [b["text"] for b in sorted_b]
        assert texts[0] == "Spanning Header"
        assert texts[1] == "Left Column 1"
        assert texts[2] == "Left Column 2"
        assert texts[3] == "Right Column 1"
        assert texts[4] == "Right Column 2"

    # ─────────────────────────────────────────────────────────────────────────
    # 6. Headings detection
    # ─────────────────────────────────────────────────────────────────────────
    def test_06_headings(self):
        extractor = LayoutAwarePDFExtractor()
        content = """# Chapter 1: Electricity
## 1.1 Electric Current
Current is the rate of flow of charge.
## 1.2 Electric Potential
Potential difference causes charges to move."""
        doc = extractor.parse_text_or_markdown(content)
        assert len(doc.chapters) == 1
        ch = doc.chapters[0]
        assert ch.title == "Electricity"
        assert len(ch.sections) == 2
        assert ch.sections[0].title == "Electric Current"
        assert ch.sections[1].title == "Electric Potential"

    # ─────────────────────────────────────────────────────────────────────────
    # 7. Paragraphs preservation
    # ─────────────────────────────────────────────────────────────────────────
    def test_07_paragraphs(self):
        extractor = LayoutAwarePDFExtractor()
        content = """# Chapter 1: Basics
## 1.1 Concepts
First distinct paragraph explaining basic electrostatics.

Second distinct paragraph detailing metallic conductors and electron motion."""
        doc = extractor.parse_text_or_markdown(content)
        sec = doc.chapters[0].sections[0]
        assert len(sec.content_blocks) == 2
        assert "First distinct paragraph" in sec.content_blocks[0].content
        assert "Second distinct paragraph" in sec.content_blocks[1].content

    # ─────────────────────────────────────────────────────────────────────────
    # 8. Equations detection
    # ─────────────────────────────────────────────────────────────────────────
    def test_08_equations(self):
        extractor = LayoutAwarePDFExtractor()
        text = "By Ohm's law, V = IR. The power dissipated is P = VI."
        formulas = extractor.extract_equations(text)
        tokens = [f.canonical_token for f in formulas]
        assert "MATH_EQ_V_IR" in tokens
        assert "MATH_EQ_P_VI" in tokens

    # ─────────────────────────────────────────────────────────────────────────
    # 9. Equation normalization
    # ─────────────────────────────────────────────────────────────────────────
    def test_09_equation_normalization(self):
        extractor = LayoutAwarePDFExtractor()
        # Test various representations of Ohm's law
        variants = ["V = IR", "V=IR", "V = I * R", "V = I · R", "V = I × R"]
        for v in variants:
            c_str, latex, token, vmap = extractor.normalize_equation(v)
            assert token == "MATH_EQ_V_IR"
            assert c_str == "V=I*R"
            assert "V" in vmap and "I" in vmap

        # Test power and resistance laws
        c_p, _, tok_p, _ = extractor.normalize_equation("P = I^2 * R")
        assert tok_p == "MATH_EQ_P_I2R"
        assert c_p == "P=I^2*R"

        c_rho, _, tok_rho, _ = extractor.normalize_equation("R = rho * l / A")
        assert tok_rho == "MATH_EQ_RESISTIVITY"
        assert c_rho == "R=rho*l/A"

    # ─────────────────────────────────────────────────────────────────────────
    # 10. Tables structural preservation
    # ─────────────────────────────────────────────────────────────────────────
    def test_10_tables(self):
        extractor = LayoutAwarePDFExtractor()
        content = """# Chapter 1: Data
## 1.1 Resistors
| Material | Resistivity | Temperature |
|---|---|---|
| Silver | 1.60 x 10^-8 | 20 C |
| Copper | 1.62 x 10^-8 | 20 C |"""
        doc = extractor.parse_text_or_markdown(content)
        sec = doc.chapters[0].sections[0]
        table_blocks = [b for b in sec.content_blocks if b.block_type == BlockType.TABLE]
        assert len(table_blocks) == 1
        tbl = table_blocks[0].tables[0]
        assert tbl.headers == ["Material", "Resistivity", "Temperature"]
        assert len(tbl.rows) == 2
        assert tbl.rows[0][0] == "Silver"
        assert tbl.rows[1][0] == "Copper"

    # ─────────────────────────────────────────────────────────────────────────
    # 11. Figures / captions
    # ─────────────────────────────────────────────────────────────────────────
    def test_11_figures_captions(self):
        extractor = LayoutAwarePDFExtractor()
        content = """# Chapter 1: Experiments
## 1.1 Circuits
Figure 12.1: Schematic diagram of an electric circuit comprising a battery, bulb, and key.
The current flows from positive to negative terminal."""
        doc = extractor.parse_text_or_markdown(content)
        sec = doc.chapters[0].sections[0]
        fig_blocks = [b for b in sec.content_blocks if b.figures or b.block_type == BlockType.FIGURE]
        assert len(fig_blocks) >= 1
        fig = fig_blocks[0].figures[0]
        assert "Figure 12.1" in fig.caption
        assert fig.figure_id == "fig_12_1"

    # ─────────────────────────────────────────────────────────────────────────
    # 12. Provenance coordinate & page traceability
    # ─────────────────────────────────────────────────────────────────────────
    def test_12_provenance(self):
        extractor = LayoutAwarePDFExtractor()
        content = """--- Page 204 ---
# Chapter 12: Electricity
## 12.3 Ohm's Law
The current I is proportional to V."""
        doc = extractor.parse_text_or_markdown(content, source_filename="ncert_science.pdf")
        sec = doc.chapters[0].sections[0]
        assert len(sec.content_blocks) > 0
        prov = sec.content_blocks[0].provenance
        assert prov is not None
        assert prov.page_number == 204
        assert prov.source_filename == "ncert_science.pdf"
        assert prov.block_id == sec.content_blocks[0].block_id
        assert len(prov.source_document_hash) == 64

    # ─────────────────────────────────────────────────────────────────────────
    # 13. Bounding boxes
    # ─────────────────────────────────────────────────────────────────────────
    def test_13_bounding_boxes(self):
        box = BoundingBox(page=3, x0=0.1, y0=0.2, x1=0.7, y1=0.8)
        assert box.to_list() == [0.1, 0.2, 0.7, 0.8]

        # Test coordinate quad instantiation
        box2 = BoundingBox.from_coords(page=3, coords=[0.05, 0.15, 0.65, 0.75])
        assert box2.x0 == 0.05
        assert box2.y1 == 0.75

        # Test inverted box clamping
        inv = BoundingBox(page=1, x0=0.9, y0=0.9, x1=0.1, y1=0.1)
        assert inv.x1 >= inv.x0
        assert inv.y1 >= inv.y0

    # ─────────────────────────────────────────────────────────────────────────
    # 14. Deterministic structural chunking
    # ─────────────────────────────────────────────────────────────────────────
    def test_14_deterministic_chunking(self):
        extractor = LayoutAwarePDFExtractor()
        content = """# Chapter 1: Chunking Test
## 1.1 Section Alpha
Explanation text that introduces Ohm's law. V = IR is the mathematical form.

A follow up explanation that should form a second discrete block."""
        doc1 = extractor.parse_text_or_markdown(content)
        doc2 = extractor.parse_text_or_markdown(content)

        blocks1 = doc1.get_all_blocks()
        blocks2 = doc2.get_all_blocks()
        assert len(blocks1) == len(blocks2)
        for (_, _, b1), (_, _, b2) in zip(blocks1, blocks2):
            assert b1.block_id == b2.block_id
            assert b1.content == b2.content
            assert b1.reading_order == b2.reading_order

    # ─────────────────────────────────────────────────────────────────────────
    # 15. .pkg bundle creation
    # ─────────────────────────────────────────────────────────────────────────
    def test_15_pkg_creation(self):
        extractor = LayoutAwarePDFExtractor()
        content = "# Ch 1\n## Sec 1\nOhm's law relates voltage and current. V = I * R."
        doc = extractor.parse_text_or_markdown(content, title="Test Pack")

        with tempfile.TemporaryDirectory() as tmp:
            pkg_path = Path(tmp) / "test.pkg"
            compiled = KnowledgePackCompiler.compile(doc, pkg_path)
            assert compiled.exists()
            assert compiled.stat().st_size > 0

    # ─────────────────────────────────────────────────────────────────────────
    # 16. SQLite integrity check
    # ─────────────────────────────────────────────────────────────────────────
    def test_16_sqlite_integrity(self):
        extractor = LayoutAwarePDFExtractor()
        doc = extractor.parse_text_or_markdown("# Chapter 1\n## Section 1\nTesting integrity pragma.")
        with tempfile.TemporaryDirectory() as tmp:
            pkg_path = Path(tmp) / "integrity.pkg"
            KnowledgePackCompiler.compile(doc, pkg_path)

            conn = sqlite3.connect(str(pkg_path))
            cursor = conn.cursor()
            res = cursor.execute("PRAGMA integrity_check;").fetchone()
            conn.close()
            assert res[0] == "ok"

            with KnowledgePack(pkg_path) as pack:
                assert pack.check_integrity() is True

    # ─────────────────────────────────────────────────────────────────────────
    # 17. Package version metadata
    # ─────────────────────────────────────────────────────────────────────────
    def test_17_package_version_metadata(self):
        extractor = LayoutAwarePDFExtractor()
        doc = extractor.parse_text_or_markdown("# Chapter 1\n## Section 1\nVersion verification.")
        with tempfile.TemporaryDirectory() as tmp:
            pkg_path = Path(tmp) / "ver.pkg"
            KnowledgePackCompiler.compile(doc, pkg_path)

            with KnowledgePack(pkg_path) as pack:
                meta = pack.get_metadata()
                assert "schema_version" in meta
                assert meta["schema_version"] == SCHEMA_VERSION
                assert "extractor_version" in meta
                assert "chunking_version" in meta
                assert "source_document_hash" in meta
                assert "pack_id" in meta

    # ─────────────────────────────────────────────────────────────────────────
    # 18. Package portability
    # ─────────────────────────────────────────────────────────────────────────
    def test_18_package_portability(self):
        extractor = LayoutAwarePDFExtractor()
        doc = extractor.parse_text_or_markdown("# Chapter 1\n## Section 1\nPortable content V = IR.")
        with tempfile.TemporaryDirectory() as tmp1, tempfile.TemporaryDirectory() as tmp2:
            pkg1 = Path(tmp1) / "original.pkg"
            KnowledgePackCompiler.compile(doc, pkg1)

            # Copy to new path / simulate moving to Raspberry Pi
            pkg2 = Path(tmp2) / "moved.pkg"
            shutil.copyfile(pkg1, pkg2)

            with KnowledgePack(pkg2) as pack:
                assert pack.check_integrity() is True
                blocks = pack.get_all_blocks()
                assert len(blocks) >= 1
                search = pack.search_lexical("Portable", limit=5)
                assert len(search) >= 1

    # ─────────────────────────────────────────────────────────────────────────
    # 19. Malformed / empty input handling
    # ─────────────────────────────────────────────────────────────────────────
    def test_19_malformed_empty_input(self):
        extractor = LayoutAwarePDFExtractor()
        # Empty string
        empty_doc = extractor.parse_text_or_markdown("")
        assert empty_doc.total_pages == 1
        assert len(empty_doc.chapters) == 0

        # Whitespace only
        ws_doc = extractor.parse_text_or_markdown("   \n\n\t   ")
        assert len(ws_doc.chapters) == 0

        # Unbalanced table formatting
        bad_table = "# Ch 1\n## Sec 1\n| broken table without closing"
        doc_bad = extractor.parse_text_or_markdown(bad_table)
        assert len(doc_bad.chapters) == 1
        assert len(doc_bad.chapters[0].sections[0].content_blocks) >= 1

    # ─────────────────────────────────────────────────────────────────────────
    # 20. Repeated compilation determinism
    # ─────────────────────────────────────────────────────────────────────────
    def test_20_repeated_compilation_determinism(self):
        extractor = LayoutAwarePDFExtractor()
        content = "# Chapter 12: Electricity\n## 12.3 Ohm's Law\nV = IR determines voltage."
        doc1 = extractor.parse_text_or_markdown(content)
        doc2 = extractor.parse_text_or_markdown(content)

        assert doc1.source_hash == doc2.source_hash
        assert len(doc1.chapters) == len(doc2.chapters)
        assert len(doc1.get_all_blocks()) == len(doc2.get_all_blocks())
        assert len(doc1.get_all_formulas()) == len(doc2.get_all_formulas())

    # ─────────────────────────────────────────────────────────────────────────
    # READING ORDER QUALITY BENCHMARK (6 SCENARIOS)
    # ─────────────────────────────────────────────────────────────────────────
    def test_21_reading_order_fidelity_benchmark(self):
        """
        Explicitly evaluates the 6 educational document reading-order patterns:
        A. single-column page
        B. two-column page
        C. heading followed by paragraph
        D. paragraph + equation
        E. figure + caption
        F. table + surrounding text
        Measures exact fidelity score.
        """
        extractor = LayoutAwarePDFExtractor()

        test_cases = [
            # Scenario A: Single-column page
            {
                "name": "Scenario A: Single-column page",
                "blocks": [
                    {"x0": 50, "y0": 200, "x1": 550, "y1": 250, "text": "Paragraph 2"},
                    {"x0": 50, "y0": 50, "x1": 550, "y1": 90, "text": "Heading 1"},
                    {"x0": 50, "y0": 110, "x1": 550, "y1": 160, "text": "Paragraph 1"},
                ],
                "expected": ["Heading 1", "Paragraph 1", "Paragraph 2"]
            },
            # Scenario B: Two-column page
            {
                "name": "Scenario B: Two-column page",
                "blocks": [
                    {"x0": 340, "y0": 100, "x1": 550, "y1": 140, "text": "Right Col 1"},
                    {"x0": 50, "y0": 100, "x1": 260, "y1": 140, "text": "Left Col 1"},
                    {"x0": 50, "y0": 160, "x1": 260, "y1": 200, "text": "Left Col 2"},
                    {"x0": 340, "y0": 160, "x1": 550, "y1": 200, "text": "Right Col 2"},
                ],
                "expected": ["Left Col 1", "Left Col 2", "Right Col 1", "Right Col 2"]
            },
            # Scenario C: Heading followed by paragraph
            {
                "name": "Scenario C: Heading followed by paragraph",
                "blocks": [
                    {"x0": 60, "y0": 180, "x1": 540, "y1": 240, "text": "Body content following heading"},
                    {"x0": 60, "y0": 120, "x1": 400, "y1": 160, "text": "12.3 Ohm's Law"},
                ],
                "expected": ["12.3 Ohm's Law", "Body content following heading"]
            },
            # Scenario D: Paragraph + equation
            {
                "name": "Scenario D: Paragraph + equation",
                "blocks": [
                    {"x0": 150, "y0": 220, "x1": 450, "y1": 260, "text": "V = I * R"},
                    {"x0": 60, "y0": 140, "x1": 540, "y1": 200, "text": "The mathematical relationship is given as:"},
                ],
                "expected": ["The mathematical relationship is given as:", "V = I * R"]
            },
            # Scenario E: Figure + caption
            {
                "name": "Scenario E: Figure + caption",
                "blocks": [
                    {"x0": 100, "y0": 260, "x1": 500, "y1": 290, "text": "Figure 12.1: Circuit diagram"},
                    {"x0": 100, "y0": 100, "x1": 500, "y1": 250, "text": "[Figure Image Data]"},
                ],
                "expected": ["[Figure Image Data]", "Figure 12.1: Circuit diagram"]
            },
            # Scenario F: Table + surrounding text
            {
                "name": "Scenario F: Table + surrounding text",
                "blocks": [
                    {"x0": 50, "y0": 350, "x1": 550, "y1": 400, "text": "As seen in Table 12.1, metals have low resistivity."},
                    {"x0": 50, "y0": 100, "x1": 550, "y1": 150, "text": "Table 12.1 gives electrical resistivity of substances at 20 C."},
                    {"x0": 50, "y0": 170, "x1": 550, "y1": 320, "text": "| Conductor | Resistivity |"},
                ],
                "expected": [
                    "Table 12.1 gives electrical resistivity of substances at 20 C.",
                    "| Conductor | Resistivity |",
                    "As seen in Table 12.1, metals have low resistivity."
                ]
            }
        ]

        total_checks = len(test_cases)
        correct_checks = 0
        failures = []

        for tc in test_cases:
            ordered = extractor.sort_reading_order_xycut(tc["blocks"], page_width=600.0)
            actual = [b["text"] for b in ordered]
            if actual == tc["expected"]:
                correct_checks += 1
            else:
                failures.append({
                    "scenario": tc["name"],
                    "expected": tc["expected"],
                    "actual": actual
                })

        accuracy_pct = (correct_checks / total_checks) * 100.0

        # Assert 100% fidelity on the formal test corpus
        assert correct_checks == total_checks, f"Reading order failures: {failures}"
        assert accuracy_pct >= 95.0
