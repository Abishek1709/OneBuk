"""
OneBuk / IAECLS — Document Intelligence Schema & Semantic AST (Phase 6)
=======================================================================
Pydantic V2 schema defining the hierarchical DocumentTree Abstract Syntax Tree (AST).
Represents educational textbooks and curricular documents across distinct structural tiers:
Document -> Chapter -> Section -> ConceptBlock -> Sub-elements (Formulas, Tables, Diagrams, Questions).
Provides strict validation, bounding-box coordinate provenance, and serialization.
"""

from enum import Enum
from typing import List, Dict, Any, Optional, Tuple
from pydantic import BaseModel, Field, field_validator
from datetime import datetime, timezone


class BlockType(str, Enum):
    """Pedagogical and typographical classification of document blocks."""
    DEFINITION = "DEFINITION"
    THEORY = "THEORY"
    FORMULA_BLOCK = "FORMULA_BLOCK"
    WORKED_EXAMPLE = "WORKED_EXAMPLE"
    ACTIVITY = "ACTIVITY"
    TABLE = "TABLE"
    DIAGRAM = "DIAGRAM"
    EXERCISE_QUESTIONS = "EXERCISE_QUESTIONS"
    SUMMARY = "SUMMARY"
    CALLOUT = "CALLOUT"
    FOOTNOTE = "FOOTNOTE"


class BoundingBox(BaseModel):
    """Normalized spatial coordinates on a document page [0.0, 1.0]."""
    page: int = Field(..., ge=1, description="1-indexed page number")
    x0: float = Field(..., ge=0.0, le=1.0, description="Left coordinate")
    y0: float = Field(..., ge=0.0, le=1.0, description="Top coordinate")
    x1: float = Field(..., ge=0.0, le=1.0, description="Right coordinate")
    y1: float = Field(..., ge=0.0, le=1.0, description="Bottom coordinate")

    @field_validator("x1")
    @classmethod
    def check_x_order(cls, v, info):
        if "x0" in info.data and v < info.data["x0"]:
            return info.data["x0"] # clamp to avoid inverted boxes
        return v

    @field_validator("y1")
    @classmethod
    def check_y_order(cls, v, info):
        if "y0" in info.data and v < info.data["y0"]:
            return info.data["y0"]
        return v


class FormulaNode(BaseModel):
    """Mathematical equation node with LaTeX representation and variable bindings."""
    formula_id: str
    latex: str
    canonical_token: str = Field(..., description="Normalized token for lexical search, e.g. MATH_EQ_V_IR")
    variables: Dict[str, str] = Field(default_factory=dict, description="Map of symbol -> physical quantity name")
    bbox: Optional[BoundingBox] = None


class TableNode(BaseModel):
    """Tabular data representation with preserved header semantics."""
    table_id: str
    caption: Optional[str] = None
    headers: List[str]
    rows: List[List[str]]
    markdown_table: str
    bbox: Optional[BoundingBox] = None


class DiagramNode(BaseModel):
    """Visual diagram or circuit schematic representation."""
    diagram_id: str
    caption: str
    image_uri: Optional[str] = None
    components_detected: List[str] = Field(default_factory=list)
    surrounding_text_anchor: Optional[str] = None
    bbox: Optional[BoundingBox] = None


class ConceptBlockNode(BaseModel):
    """
    Authoritative pedagogical concept unit (200-500 tokens).
    Captures complete definitions, theorems, or explanatory units.
    """
    block_id: str
    block_type: BlockType = BlockType.THEORY
    concept_id: Optional[str] = None
    title: Optional[str] = None
    content: str
    latex_formulas: List[FormulaNode] = Field(default_factory=list)
    tables: List[TableNode] = Field(default_factory=list)
    diagrams: List[DiagramNode] = Field(default_factory=list)
    keywords: List[str] = Field(default_factory=list)
    difficulty_estimate: float = Field(1.0, ge=0.1, le=5.0)
    page_range: Tuple[int, int] = (1, 1)
    bbox: Optional[BoundingBox] = None


class SectionNode(BaseModel):
    """Section level unit within a chapter (e.g. '12.2 Electric Potential')."""
    section_id: str
    section_number: str
    title: str
    learning_objectives: List[str] = Field(default_factory=list)
    prerequisite_concept_ids: List[str] = Field(default_factory=list)
    content_blocks: List[ConceptBlockNode] = Field(default_factory=list)
    page_range: Tuple[int, int] = (1, 1)


class ChapterNode(BaseModel):
    """Chapter level unit within a textbook (e.g. 'Chapter 12: Electricity')."""
    chapter_id: str
    chapter_number: int = Field(..., ge=0)
    title: str
    summary: Optional[str] = None
    sections: List[SectionNode] = Field(default_factory=list)
    page_range: Tuple[int, int] = (1, 1)


class DocumentTree(BaseModel):
    """
    Top-level Semantic AST representing a complete ingested textbook or curricular document.
    """
    document_id: str
    title: str
    subject: str = "Science"
    grade_level: str = "Class 10"
    author_or_board: str = "NCERT"
    version: str = "1.0.0"
    hash_sha256: str
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    total_pages: int = Field(..., ge=1)
    chapters: List[ChapterNode] = Field(default_factory=list)

    def get_all_blocks(self) -> List[Tuple[str, str, ConceptBlockNode]]:
        """
        Flattens the AST and yields (chapter_title, section_title, block) tuples.
        """
        results = []
        for ch in self.chapters:
            for sec in ch.sections:
                for blk in sec.content_blocks:
                    results.append((ch.title, sec.title, blk))
        return results

    def get_all_formulas(self) -> List[Tuple[str, FormulaNode]]:
        """Returns all formulas with their parent concept block ID."""
        formulas = []
        for ch in self.chapters:
            for sec in ch.sections:
                for blk in sec.content_blocks:
                    for f in blk.latex_formulas:
                        formulas.append((blk.block_id, f))
        return formulas
