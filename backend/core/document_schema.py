"""
OneBuk / IAECLS — Document Intelligence Schema & Semantic AST (Phase 6.1)
=======================================================================
Pydantic V2 schema defining the hierarchical DocumentTree Abstract Syntax Tree (AST).
Represents educational textbooks and curricular documents across distinct structural tiers:
Document -> Chapter -> Section -> ConceptBlock -> Sub-elements (Formulas, Tables, Figures, Provenance).
Provides strict validation, bounding-box coordinate provenance, and serialization.
"""

from enum import Enum
from typing import List, Dict, Any, Optional, Tuple
from pydantic import BaseModel, Field, field_validator
from datetime import datetime, timezone


class BlockType(str, Enum):
    """Typographical, structural, and pedagogical classification of document blocks."""
    # Standard Phase 6.1 AST block types
    TEXT = "TEXT"
    HEADING = "HEADING"
    SUBHEADING = "SUBHEADING"
    PARAGRAPH = "PARAGRAPH"
    LIST = "LIST"
    LIST_ITEM = "LIST_ITEM"
    FORMULA = "FORMULA"
    TABLE = "TABLE"
    FIGURE = "FIGURE"
    CAPTION = "CAPTION"
    CODE = "CODE"
    UNKNOWN = "UNKNOWN"

    # Backward-compatible pedagogical classifications
    DEFINITION = "DEFINITION"
    THEORY = "THEORY"
    FORMULA_BLOCK = "FORMULA_BLOCK"
    WORKED_EXAMPLE = "WORKED_EXAMPLE"
    ACTIVITY = "ACTIVITY"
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
            return info.data["x0"]  # clamp to avoid inverted boxes
        return v

    @field_validator("y1")
    @classmethod
    def check_y_order(cls, v, info):
        if "y0" in info.data and v < info.data["y0"]:
            return info.data["y0"]
        return v

    def to_list(self) -> List[float]:
        """Returns [x0, y0, x1, y1] coordinate quad."""
        return [self.x0, self.y0, self.x1, self.y1]

    @classmethod
    def from_coords(cls, page: int, coords: List[float]) -> "BoundingBox":
        """Instantiates from page and 4-tuple coordinates."""
        if len(coords) >= 4:
            return cls(page=page, x0=coords[0], y0=coords[1], x1=coords[2], y1=coords[3])
        return cls(page=page, x0=0.0, y0=0.0, x1=1.0, y1=1.0)


class ProvenanceRecord(BaseModel):
    """Traceable provenance link to source document, file hash, and page coordinates."""
    source_document_hash: str
    source_filename: str = "document.pdf"
    page_number: int = 1
    block_id: str
    bbox: Optional[BoundingBox] = None
    reading_order: int = 0


class FormulaNode(BaseModel):
    """Mathematical equation node with LaTeX representation and variable bindings."""
    formula_id: str
    latex: str
    canonical_token: str = Field(..., description="Normalized token for lexical search, e.g. MATH_EQ_V_IR")
    original: str = Field(default="", description="Original equation string from document")
    normalized: str = Field(default="", description="Normalized canonical mathematical string, e.g. V=I*R")
    variables: Dict[str, str] = Field(default_factory=dict, description="Map of symbol -> physical quantity name")
    page: int = 1
    bbox: Optional[BoundingBox] = None
    source_block_id: Optional[str] = None


class TableNode(BaseModel):
    """Tabular data representation with preserved header semantics and structured rows."""
    table_id: str
    caption: Optional[str] = None
    headers: List[str] = Field(default_factory=list)
    rows: List[List[str]] = Field(default_factory=list)
    markdown_table: str = ""
    page: int = 1
    bbox: Optional[BoundingBox] = None
    reading_order: int = 0


class FigureNode(BaseModel):
    """Visual diagram or figure representation with metadata."""
    figure_id: str
    caption: str = ""
    image_uri: Optional[str] = None
    page: int = 1
    bbox: Optional[BoundingBox] = None
    surrounding_text: Optional[str] = None
    reading_order: int = 0
    components_detected: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


# Backwards compatibility alias
DiagramNode = FigureNode


class ConceptBlockNode(BaseModel):
    """
    Authoritative pedagogical concept unit.
    Captures complete definitions, theorems, or explanatory units with provenance.
    """
    block_id: str
    block_type: BlockType = BlockType.THEORY
    concept_id: Optional[str] = None
    title: Optional[str] = None
    content: str = ""
    text: Optional[str] = None
    normalized_text: Optional[str] = None
    reading_order: int = 0
    latex_formulas: List[FormulaNode] = Field(default_factory=list)
    tables: List[TableNode] = Field(default_factory=list)
    diagrams: List[FigureNode] = Field(default_factory=list)
    figures: List[FigureNode] = Field(default_factory=list)
    keywords: List[str] = Field(default_factory=list)
    difficulty_estimate: float = Field(1.0, ge=0.1, le=5.0)
    page_range: Tuple[int, int] = (1, 1)
    bbox: Optional[BoundingBox] = None
    provenance: Optional[ProvenanceRecord] = None

    def model_post_init(self, __context: Any) -> None:
        if not self.text and self.content:
            self.text = self.content
        elif not self.content and self.text:
            self.content = self.text
        if not self.normalized_text and self.content:
            self.normalized_text = " ".join(self.content.split())
        if self.figures and not self.diagrams:
            self.diagrams = self.figures
        elif self.diagrams and not self.figures:
            self.figures = self.diagrams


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
    subject: str = "Science / Physics"
    grade: str = "Class 10"
    grade_level: str = "Class 10"
    author: str = "NCERT"
    author_or_board: str = "NCERT"
    language: str = "en"
    version: str = "1.0.0"
    source_hash: str = ""
    hash_sha256: str = ""
    source_filename: str = "document.pdf"
    page_count: int = 1
    total_pages: int = 1
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    metadata: Dict[str, Any] = Field(default_factory=dict)
    provenance: Optional[Dict[str, Any]] = None
    chapters: List[ChapterNode] = Field(default_factory=list)

    def model_post_init(self, __context: Any) -> None:
        if not self.hash_sha256 and self.source_hash:
            self.hash_sha256 = self.source_hash
        elif not self.source_hash and self.hash_sha256:
            self.source_hash = self.hash_sha256
        if self.page_count != self.total_pages:
            self.page_count = max(self.page_count, self.total_pages)
            self.total_pages = self.page_count
        if self.author and self.author_or_board == "NCERT":
            self.author_or_board = self.author
        if self.grade and self.grade_level == "Class 10":
            self.grade_level = self.grade

    def get_all_blocks(self) -> List[Tuple[str, str, ConceptBlockNode]]:
        """Flattens the AST and yields (chapter_title, section_title, block) tuples."""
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

    def get_all_tables(self) -> List[Tuple[str, TableNode]]:
        """Returns all tables with their parent concept block ID."""
        tables = []
        for ch in self.chapters:
            for sec in ch.sections:
                for blk in sec.content_blocks:
                    for t in blk.tables:
                        tables.append((blk.block_id, t))
        return tables

    def get_all_figures(self) -> List[Tuple[str, FigureNode]]:
        """Returns all figures with their parent concept block ID."""
        figures = []
        for ch in self.chapters:
            for sec in ch.sections:
                for blk in sec.content_blocks:
                    for fig in blk.figures:
                        figures.append((blk.block_id, fig))
        return figures
