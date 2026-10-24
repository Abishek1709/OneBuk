"""
Compiles mathematics_quadrilaterals.pkg and history_french_revolution.pkg
into DATA/knowledge_packs using KnowledgePackCompiler.
"""

import sys
from pathlib import Path
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.core.document_schema import (
    DocumentTree, ChapterNode, SectionNode, ConceptBlockNode, BlockType, BoundingBox, ProvenanceRecord
)
from backend.core.knowledge_pack import KnowledgePackCompiler

ROOT_DIR = Path(__file__).resolve().parent.parent
PKG_DIR = ROOT_DIR / "DATA" / "knowledge_packs"
PKG_DIR.mkdir(parents=True, exist_ok=True)


def build_math_pack():
    pkg_path = PKG_DIR / "mathematics_quadrilaterals.pkg"
    if pkg_path.exists():
        pkg_path.unlink()

    doc = DocumentTree(
        document_id="doc_ncert_math_quadrilaterals",
        title="Class 10 Mathematics: Quadrilaterals & Geometry",
        subject="Mathematics",
        grade="Class 10",
        author="NCERT Mathematics Directorate",
        source_hash="sha256_math_quad_v1",
        source_filename="NCERT_Mathematics_Class_10_Quadrilaterals.pdf",
        page_count=42,
        chapters=[
            ChapterNode(
                chapter_id="ch_quad",
                chapter_number=8,
                title="Quadrilaterals",
                summary="Properties, classifications, and theorems of four-sided polygons.",
                start_page=138,
                end_page=155,
                sections=[
                    SectionNode(
                        section_id="sec_quad_01",
                        section_number="8.1",
                        title="Angle Sum Property of a Quadrilateral",
                        start_page=138,
                        end_page=140,
                        content_blocks=[
                            ConceptBlockNode(
                                block_id="blk_quad_01",
                                block_type=BlockType.THEORY,
                                concept_id="QUAD_01",
                                title="Angle Sum Property",
                                content="The sum of the four interior angles of any quadrilateral is always equal to 360 degrees (∠A + ∠B + ∠C + ∠D = 360°). Drawing a diagonal splits it into two triangles of 180° each.",
                                page_range=(138, 140),
                                provenance=ProvenanceRecord(
                                    source_document_hash="sha256_math_quad_v1",
                                    source_filename="NCERT_Mathematics_Class_10_Quadrilaterals.pdf",
                                    page_number=138,
                                    block_id="blk_quad_01"
                                )
                            )
                        ]
                    ),
                    SectionNode(
                        section_id="sec_quad_02",
                        section_number="8.2",
                        title="Types of Quadrilaterals",
                        start_page=140,
                        end_page=142,
                        content_blocks=[
                            ConceptBlockNode(
                                block_id="blk_quad_02",
                                block_type=BlockType.THEORY,
                                concept_id="QUAD_02",
                                title="Classification of Quadrilaterals",
                                content="A trapezium has one pair of opposite sides parallel. A parallelogram has both pairs of opposite sides parallel. A rhombus has four equal sides. A rectangle has four right angles. A square has four equal sides and four right angles.",
                                page_range=(140, 142),
                                provenance=ProvenanceRecord(
                                    source_document_hash="sha256_math_quad_v1",
                                    source_filename="NCERT_Mathematics_Class_10_Quadrilaterals.pdf",
                                    page_number=140,
                                    block_id="blk_quad_02"
                                )
                            )
                        ]
                    ),
                    SectionNode(
                        section_id="sec_quad_03",
                        section_number="8.3",
                        title="Properties of a Parallelogram",
                        start_page=142,
                        end_page=146,
                        content_blocks=[
                            ConceptBlockNode(
                                block_id="blk_quad_03",
                                block_type=BlockType.THEORY,
                                concept_id="QUAD_03",
                                title="Parallelogram Theorems",
                                content="Theorem 8.1: A diagonal of a parallelogram divides it into two congruent triangles. Theorem 8.2: In a parallelogram, opposite sides are equal. Theorem 8.4: In a parallelogram, opposite angles are equal. Theorem 8.6: The diagonals of a parallelogram bisect each other.",
                                page_range=(142, 146),
                                provenance=ProvenanceRecord(
                                    source_document_hash="sha256_math_quad_v1",
                                    source_filename="NCERT_Mathematics_Class_10_Quadrilaterals.pdf",
                                    page_number=142,
                                    block_id="blk_quad_03"
                                )
                            )
                        ]
                    ),
                    SectionNode(
                        section_id="sec_quad_05",
                        section_number="8.5",
                        title="The Mid-Point Theorem",
                        start_page=148,
                        end_page=152,
                        content_blocks=[
                            ConceptBlockNode(
                                block_id="blk_quad_05",
                                block_type=BlockType.THEORY,
                                concept_id="QUAD_05",
                                title="The Mid-Point Theorem",
                                content="Theorem 8.9: The line segment joining the mid-points of two sides of a triangle is parallel to the third side and is half as long as the third side: EF ∥ BC and EF = (1/2) · BC.",
                                page_range=(148, 152),
                                provenance=ProvenanceRecord(
                                    source_document_hash="sha256_math_quad_v1",
                                    source_filename="NCERT_Mathematics_Class_10_Quadrilaterals.pdf",
                                    page_number=148,
                                    block_id="blk_quad_05"
                                )
                            )
                        ]
                    )
                ]
            )
        ]
    )
    KnowledgePackCompiler.compile(doc, pkg_path)
    print(f"[OK] Compiled {pkg_path}")


def build_history_pack():
    pkg_path = PKG_DIR / "history_french_revolution.pkg"
    if pkg_path.exists():
        pkg_path.unlink()

    doc = DocumentTree(
        document_id="doc_ncert_history_french_rev",
        title="World History: The French Revolution & European Nationalism",
        subject="History",
        grade="Class 10",
        author="NCERT History Directorate",
        source_hash="sha256_hist_french_v1",
        source_filename="NCERT_History_The_French_Revolution.pdf",
        page_count=38,
        chapters=[
            ChapterNode(
                chapter_id="ch_french_rev",
                chapter_number=1,
                title="The French Revolution",
                summary="The French Revolution of 1789, abolition of feudalism, declaration of human rights, Reign of Terror, and rise of Napoleon.",
                start_page=1,
                end_page=38,
                sections=[
                    SectionNode(
                        section_id="sec_fr_01",
                        section_number="1.1",
                        title="French Society During the Late 18th Century",
                        start_page=3,
                        end_page=6,
                        content_blocks=[
                            ConceptBlockNode(
                                block_id="blk_fr_01",
                                block_type=BlockType.THEORY,
                                concept_id="FR_01",
                                title="The Three Estates",
                                content="Old Regime French society was divided into Three Estates: Clergy (1st Estate), Nobility (2nd Estate), and Commoners (3rd Estate). The Third Estate bore the entire tax burden (Taille to the state, Tithe to the church) without political representation.",
                                page_range=(3, 6),
                                provenance=ProvenanceRecord(
                                    source_document_hash="sha256_hist_french_v1",
                                    source_filename="NCERT_History_The_French_Revolution.pdf",
                                    page_number=4,
                                    block_id="blk_fr_01"
                                )
                            )
                        ]
                    ),
                    SectionNode(
                        section_id="sec_fr_02",
                        section_number="1.2",
                        title="The Outbreak of the Revolution",
                        start_page=6,
                        end_page=10,
                        content_blocks=[
                            ConceptBlockNode(
                                block_id="blk_fr_02",
                                block_type=BlockType.THEORY,
                                concept_id="FR_02",
                                title="Storming of the Bastille & Tennis Court Oath",
                                content="On 20 June 1789, Third Estate delegates declared themselves the National Assembly and swore the Tennis Court Oath. On 14 July 1789, citizens stormed the Bastille fortress-prison, symbolizing the overthrow of royal despotism.",
                                page_range=(6, 10),
                                provenance=ProvenanceRecord(
                                    source_document_hash="sha256_hist_french_v1",
                                    source_filename="NCERT_History_The_French_Revolution.pdf",
                                    page_number=8,
                                    block_id="blk_fr_02"
                                )
                            )
                        ]
                    ),
                    SectionNode(
                        section_id="sec_fr_03",
                        section_number="1.3",
                        title="Declaration of the Rights of Man and Citizen",
                        start_page=10,
                        end_page=14,
                        content_blocks=[
                            ConceptBlockNode(
                                block_id="blk_fr_03",
                                block_type=BlockType.THEORY,
                                concept_id="FR_03",
                                title="Declaration of Rights",
                                content="Adopted in 1789 by the National Assembly, the Declaration proclaimed universal natural rights: liberty, equality, fraternity, freedom of speech, religious tolerance, and popular sovereignty.",
                                page_range=(10, 14),
                                provenance=ProvenanceRecord(
                                    source_document_hash="sha256_hist_french_v1",
                                    source_filename="NCERT_History_The_French_Revolution.pdf",
                                    page_number=11,
                                    block_id="blk_fr_03"
                                )
                            )
                        ]
                    ),
                    SectionNode(
                        section_id="sec_fr_04",
                        section_number="1.4",
                        title="The Reign of Terror",
                        start_page=14,
                        end_page=18,
                        content_blocks=[
                            ConceptBlockNode(
                                block_id="blk_fr_04",
                                block_type=BlockType.THEORY,
                                concept_id="FR_04",
                                title="Reign of Terror & Robespierre",
                                content="From 1793 to 1794, the Jacobin government under Maximilien Robespierre executed alleged counter-revolutionaries via the guillotine and imposed price controls until Robespierre was guillotined in July 1794.",
                                page_range=(14, 18),
                                provenance=ProvenanceRecord(
                                    source_document_hash="sha256_hist_french_v1",
                                    source_filename="NCERT_History_The_French_Revolution.pdf",
                                    page_number=16,
                                    block_id="blk_fr_04"
                                )
                            )
                        ]
                    ),
                    SectionNode(
                        section_id="sec_fr_05",
                        section_number="1.5",
                        title="Legacy and Napoleon Bonaparte",
                        start_page=18,
                        end_page=22,
                        content_blocks=[
                            ConceptBlockNode(
                                block_id="blk_fr_05",
                                block_type=BlockType.THEORY,
                                concept_id="FR_05",
                                title="Rise of Napoleon",
                                content="The revolution permanently abolished feudalism. Following political instability under the Directory, military general Napoleon Bonaparte seized power in 1799, crowning himself Emperor in 1804 and introducing the Napoleonic Civil Code.",
                                page_range=(18, 22),
                                provenance=ProvenanceRecord(
                                    source_document_hash="sha256_hist_french_v1",
                                    source_filename="NCERT_History_The_French_Revolution.pdf",
                                    page_number=20,
                                    block_id="blk_fr_05"
                                )
                            )
                        ]
                    )
                ]
            )
        ]
    )
    KnowledgePackCompiler.compile(doc, pkg_path)
    print(f"[OK] Compiled {pkg_path}")


if __name__ == "__main__":
    build_math_pack()
    build_history_pack()
