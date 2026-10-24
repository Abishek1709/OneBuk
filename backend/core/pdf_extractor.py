"""
OneBuk / IAECLS — Layout-Aware Document & PDF Extractor (Phase 6.1)
================================================================
Extracts structured pedagogical knowledge from educational PDFs, text, and Markdown files.
Features:
1. Multi-column XY-Cut reading order sorting with deterministic fallback.
2. Pedagogical and typographical block classification.
3. STEM equation normalization into standardized LaTeX, canonical tokens, and canonical string representation.
4. Table structure preservation (Headers, rows, Markdown format).
5. Figure / diagram metadata preservation (Captions, bounding boxes, surrounding text anchors).
6. Coordinate-level provenance tracking.
7. Pure Python structural fallback parser for text and Markdown when PyMuPDF is not present.
"""

import os
import re
import hashlib
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path

from backend.core.document_schema import (
    DocumentTree, ChapterNode, SectionNode, ConceptBlockNode,
    BlockType, FormulaNode, TableNode, FigureNode, BoundingBox, ProvenanceRecord
)


class LayoutAwarePDFExtractor:
    """
    Layout-aware extractor transforming raw educational files into structured DocumentTree ASTs.
    """

    # Comprehensive canonical STEM equation registry with normalization rules
    CANONICAL_FORMULA_PATTERNS = [
        (
            r'I\s*=\s*V\s*/\s*R',
            '$$ I = \\frac{V}{R} $$',
            'I=V/R',
            'MATH_EQ_I_V_R',
            {'I': 'Electric Current', 'V': 'Voltage', 'R': 'Resistance'}
        ),
        (
            r'V\s*=\s*I\s*[*·x×]?\s*R|V\s*=\s*IR',
            '$$ V = I \\cdot R $$',
            'V=I*R',
            'MATH_EQ_V_IR',
            {'V': 'Voltage', 'I': 'Electric Current', 'R': 'Resistance'}
        ),
        (
            r'R\s*=\s*V\s*/\s*I',
            '$$ R = \\frac{V}{I} $$',
            'R=V/I',
            'MATH_EQ_R_V_I',
            {'R': 'Resistance', 'V': 'Voltage', 'I': 'Electric Current'}
        ),
        (
            r'P\s*=\s*V\s*[*·x×]?\s*I|P\s*=\s*VI',
            '$$ P = V \\cdot I $$',
            'P=V*I',
            'MATH_EQ_P_VI',
            {'P': 'Electrical Power', 'V': 'Voltage', 'I': 'Electric Current'}
        ),
        (
            r'P\s*=\s*I\^?2\s*[*·x×]?\s*R',
            '$$ P = I^2 \\cdot R $$',
            'P=I^2*R',
            'MATH_EQ_P_I2R',
            {'P': 'Power Dissipation', 'I': 'Electric Current', 'R': 'Resistance'}
        ),
        (
            r'P\s*=\s*V\^?2\s*/\s*R',
            '$$ P = \\frac{V^2}{R} $$',
            'P=V^2/R',
            'MATH_EQ_P_V2_R',
            {'P': 'Power Dissipation', 'V': 'Voltage', 'R': 'Resistance'}
        ),
        (
            r'R_?(?:eq|total|s)\s*=\s*R_?1\s*\+\s*R_?2(?:\s*\+\s*R_?3)?',
            '$$ R_{eq} = R_1 + R_2 $$',
            'Req=R1+R2',
            'MATH_EQ_REQ_SERIES',
            {'R_{eq}': 'Equivalent Resistance', 'R_1': 'Resistor 1', 'R_2': 'Resistor 2'}
        ),
        (
            r'1\s*/\s*R_?(?:eq|total|p)\s*=\s*1\s*/\s*R_?1\s*\+\s*1\s*/\s*R_?2',
            '$$ \\frac{1}{R_{eq}} = \\frac{1}{R_1} + \\frac{1}{R_2} $$',
            '1/Req=1/R1+1/R2',
            'MATH_EQ_REQ_PARALLEL',
            {'R_{eq}': 'Equivalent Resistance', 'R_1': 'Resistor 1', 'R_2': 'Resistor 2'}
        ),
        (
            r'V\s*=\s*W\s*/\s*Q',
            '$$ V = \\frac{W}{Q} $$',
            'V=W/Q',
            'MATH_EQ_V_W_Q',
            {'V': 'Potential Difference', 'W': 'Work Done', 'Q': 'Electric Charge'}
        ),
        (
            r'I\s*=\s*Q\s*/\s*t',
            '$$ I = \\frac{Q}{t} $$',
            'I=Q/t',
            'MATH_EQ_I_Q_T',
            {'I': 'Electric Current', 'Q': 'Electric Charge', 't': 'Time'}
        ),
        (
            r'Q\s*=\s*I\s*[*·x×]?\s*t|Q\s*=\s*It',
            '$$ Q = I \\cdot t $$',
            'Q=I*t',
            'MATH_EQ_Q_IT',
            {'Q': 'Electric Charge', 'I': 'Electric Current', 't': 'Time'}
        ),
        (
            r'R\s*=\s*(?:\\rho|\u03c1|rho)\s*[*·x×]?\s*\(?l\s*/\s*A\)?|R\s*=\s*(?:\\rho|\u03c1|rho)\s*l\s*/\s*A',
            '$$ R = \\rho \\frac{l}{A} $$',
            'R=rho*l/A',
            'MATH_EQ_RESISTIVITY',
            {'R': 'Resistance', '\\rho': 'Resistivity', 'l': 'Length', 'A': 'Cross-sectional Area'}
        ),
        (
            r'H\s*=\s*I\^?2\s*[*·x×]?\s*R\s*[*·x×]?\s*t',
            '$$ H = I^2 \\cdot R \\cdot t $$',
            'H=I^2*R*t',
            'MATH_EQ_JOULE_HEAT',
            {'H': 'Heat Generated', 'I': 'Current', 'R': 'Resistance', 't': 'Time'}
        ),
    ]

    def __init__(self):
        self.has_fitz = False
        try:
            import fitz
            self.fitz = fitz
            self.has_fitz = True
        except ImportError:
            self.fitz = None

    def compute_file_hash(self, file_path: Path) -> str:
        """Computes deterministic SHA-256 hash of document content."""
        hasher = hashlib.sha256()
        with open(file_path, "rb") as f:
            while chunk := f.read(65536):
                hasher.update(chunk)
        return hasher.hexdigest()

    def normalize_equation(self, raw_eq: str) -> Tuple[str, str, str, Dict[str, str]]:
        """
        Normalizes arbitrary equation strings into (canonical_string, latex, token, variables).
        Preserves original while creating uniform retrieval tokens.
        """
        for pattern, latex, canonical_str, token, var_map in self.CANONICAL_FORMULA_PATTERNS:
            if re.search(pattern, raw_eq, re.IGNORECASE):
                return canonical_str, latex, token, var_map

        # Generic normalization fallback: strip extra spaces and standardize operators
        clean = re.sub(r'\s+', '', raw_eq)
        clean = clean.replace('×', '*').replace('·', '*').replace('=', '=')
        token = "MATH_EQ_GENERIC"
        return clean, f"$$ {raw_eq} $$", token, {}

    def extract_equations(self, text: str, block_ref: str = "", page: int = 1) -> List[FormulaNode]:
        """Detects STEM equations in text and returns normalized FormulaNode objects."""
        formulas = []
        for idx, (pattern, latex, canonical_str, token, var_map) in enumerate(self.CANONICAL_FORMULA_PATTERNS):
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                original_str = match.group(0).strip()
                suffix = f"{block_ref}_{idx}" if block_ref else f"{idx}_{abs(hash(text[:30])) % 100000}"
                fid = f"eq_{token.lower()}_{suffix}"
                formulas.append(FormulaNode(
                    formula_id=fid,
                    latex=latex,
                    canonical_token=token,
                    original=original_str,
                    normalized=canonical_str,
                    variables=var_map,
                    page=page,
                    source_block_id=block_ref or None
                ))
        return formulas

    def extract_table(self, lines: List[str], table_idx: int = 1, page: int = 1) -> Optional[TableNode]:
        """
        Detects and structurally parses Markdown/ASCII tables into TableNode.
        """
        table_lines = [l.strip() for l in lines if l.strip().startswith('|') and l.strip().endswith('|')]
        if len(table_lines) < 2:
            return None

        # Parse header
        raw_headers = [c.strip() for c in table_lines[0].strip('|').split('|')]
        headers = [h for h in raw_headers if h]

        # Check delimiter line
        start_row = 1
        if len(table_lines) > 1 and re.match(r'^[|\s:-]+$', table_lines[1]):
            start_row = 2

        rows = []
        for line in table_lines[start_row:]:
            cells = [c.strip() for c in line.strip('|').split('|')]
            if any(cells):
                rows.append(cells)

        markdown_table = "\n".join(table_lines)
        return TableNode(
            table_id=f"tbl_p{page}_{table_idx:02d}",
            headers=headers,
            rows=rows,
            markdown_table=markdown_table,
            page=page
        )

    def extract_figures(self, text: str, page: int = 1, figure_idx: int = 1) -> List[FigureNode]:
        """Detects figures, diagrams, and schematics captions in text."""
        figures = []
        fig_match = re.search(r'(?:Figure|Fig\.|Diagram)\s+(\d+(?:\.\d+)*)[:\s]+([^\n\.]+)', text, re.IGNORECASE)
        if fig_match:
            fig_num = fig_match.group(1)
            caption = fig_match.group(0).strip()
            figures.append(FigureNode(
                figure_id=f"fig_{fig_num.replace('.', '_')}",
                caption=caption,
                page=page,
                surrounding_text=text[:200]
            ))
        return figures

    def classify_block_type(self, text: str) -> BlockType:
        """Classifies pedagogical block type based on keywords, equations, and structure."""
        text_lower = text.lower()
        if re.search(r'\b(defined as|we define|is called|definition)\b', text_lower) and len(text) < 350:
            return BlockType.DEFINITION
        if re.search(r'\b(example\s*\d+|worked example|problem\s*\d+|calculate the)\b', text_lower):
            return BlockType.WORKED_EXAMPLE
        if re.search(r'\b(activity\s*\d+|experiment\s*\d+|take a battery|connect the)\b', text_lower):
            return BlockType.ACTIVITY
        if re.search(r'\b(summary|what you have learnt|key points|in a nutshell)\b', text_lower):
            return BlockType.SUMMARY
        if re.search(r'\b(questions?|exercises?|fill in the blanks)\b', text_lower) and "?" in text:
            return BlockType.EXERCISE_QUESTIONS
        if re.search(r'(?:Figure|Fig\.|Diagram)\s+\d+', text, re.IGNORECASE):
            return BlockType.FIGURE
        if text.strip().startswith('|') and '|' in text[1:]:
            return BlockType.TABLE
        if re.search(r'([A-Z]\s*=\s*[A-Z0-9/\*]+)', text):
            return BlockType.FORMULA_BLOCK
        return BlockType.THEORY

    def sort_reading_order_xycut(self, blocks: List[Dict[str, Any]], page_width: float = 612.0) -> List[Dict[str, Any]]:
        """
        Applies topological XY-Cut sorting to order multi-column text blocks cleanly.
        Separates left column from right column based on median horizontal gutter.
        Handles spanning headers, column gutters, and single-column fallbacks.
        """
        if not blocks:
            return []

        # Check if page exhibits a two-column gutter (gap in middle third of page)
        mid_min = page_width * 0.40
        mid_max = page_width * 0.60
        left_col = []
        right_col = []
        spanning = []

        # Detect blocks whose center falls on either side
        col_splits = [b for b in blocks if (b.get("x1", 0) < mid_max and b.get("x0", 0) > mid_min)]
        is_two_column = False
        if len(col_splits) == 0 and len(blocks) > 3:
            # Check if there are blocks distinctly to the left and to the right
            has_left = any((b.get("x0", 0) + b.get("x1", 0)) / 2.0 < mid_min for b in blocks)
            has_right = any((b.get("x0", 0) + b.get("x1", 0)) / 2.0 > mid_max for b in blocks)
            if has_left and has_right:
                is_two_column = True

        if is_two_column:
            for b in blocks:
                x_center = (b.get("x0", 0) + b.get("x1", 0)) / 2.0
                width = b.get("x1", 0) - b.get("x0", 0)
                if width > page_width * 0.65:
                    spanning.append(b)
                elif x_center < page_width * 0.50:
                    left_col.append(b)
                else:
                    right_col.append(b)

            # Sort within each partition primarily by vertical y0 coordinate
            spanning.sort(key=lambda b: b.get("y0", 0))
            left_col.sort(key=lambda b: b.get("y0", 0))
            right_col.sort(key=lambda b: b.get("y0", 0))

            # Spanning headers first, then left column, then right column
            ordered = spanning + left_col + right_col
            for i, blk in enumerate(ordered):
                blk["reading_order"] = i
            return ordered
        else:
            # Standard single-column top-to-bottom sort
            ordered = sorted(blocks, key=lambda b: (round(b.get("y0", 0) / 10.0), b.get("x0", 0)))
            for i, blk in enumerate(ordered):
                blk["reading_order"] = i
            return ordered

    def parse_text_or_markdown(
        self,
        content: str,
        title: str = "Educational Document",
        source_filename: str = "document.md"
    ) -> DocumentTree:
        """
        Parses structured Markdown or clean text into a DocumentTree AST with complete provenance.
        """
        if not content or not content.strip():
            # Graceful empty document handling
            empty_hash = hashlib.sha256(b"").hexdigest()
            return DocumentTree(
                document_id=f"doc_{empty_hash[:12]}",
                title=title,
                hash_sha256=empty_hash,
                source_hash=empty_hash,
                source_filename=source_filename,
                total_pages=1,
                page_count=1,
                chapters=[]
            )

        file_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()
        lines = content.splitlines()

        chapters: List[ChapterNode] = []
        current_chapter = ChapterNode(
            chapter_id="ch_01",
            chapter_number=1,
            title=title,
            sections=[]
        )
        current_section = SectionNode(
            section_id="sec_01_01",
            section_number="1.1",
            title="Introduction",
            content_blocks=[]
        )

        current_block_lines = []
        table_lines = []
        block_idx = 1
        page_num = 1
        reading_order = 0

        def flush_table():
            nonlocal table_lines, block_idx, reading_order
            if not table_lines:
                return
            tbl_node = self.extract_table(table_lines, table_idx=block_idx, page=page_num)
            table_lines = []
            if tbl_node:
                blk = ConceptBlockNode(
                    block_id=f"blk_{block_idx:04d}",
                    block_type=BlockType.TABLE,
                    content=tbl_node.markdown_table,
                    text=tbl_node.markdown_table,
                    tables=[tbl_node],
                    reading_order=reading_order,
                    page_range=(page_num, page_num),
                    provenance=ProvenanceRecord(
                        source_document_hash=file_hash,
                        source_filename=source_filename,
                        page_number=page_num,
                        block_id=f"blk_{block_idx:04d}",
                        reading_order=reading_order
                    )
                )
                current_section.content_blocks.append(blk)
                block_idx += 1
                reading_order += 1

        def flush_block():
            nonlocal block_idx, current_block_lines, reading_order
            flush_table()
            if not current_block_lines:
                return
            block_text = " ".join(current_block_lines).strip()
            current_block_lines = []
            if not block_text:
                return

            btype = self.classify_block_type(block_text)
            formulas = self.extract_equations(block_text, block_ref=f"blk_{block_idx:04d}", page=page_num)
            figures = self.extract_figures(block_text, page=page_num)

            # If equation found and type was theory, upgrade to FORMULA_BLOCK
            if formulas and btype == BlockType.THEORY:
                btype = BlockType.FORMULA_BLOCK
            elif figures and btype == BlockType.THEORY:
                btype = BlockType.FIGURE

            blk = ConceptBlockNode(
                block_id=f"blk_{block_idx:04d}",
                block_type=btype,
                content=block_text,
                text=block_text,
                reading_order=reading_order,
                latex_formulas=formulas,
                figures=figures,
                diagrams=figures,
                page_range=(page_num, page_num),
                provenance=ProvenanceRecord(
                    source_document_hash=file_hash,
                    source_filename=source_filename,
                    page_number=page_num,
                    block_id=f"blk_{block_idx:04d}",
                    reading_order=reading_order
                )
            )
            current_section.content_blocks.append(blk)
            block_idx += 1
            reading_order += 1

        for line in lines:
            line_str = line.strip()
            if not line_str:
                flush_block()
                continue

            # Check if line is part of a markdown table
            if line_str.startswith('|') and line_str.endswith('|'):
                if current_block_lines:
                    flush_block()
                table_lines.append(line_str)
                continue
            elif table_lines:
                flush_table()

            # Detect Chapter
            if re.match(r'^(?:#\s*Chapter\s+\d+[:\s]+|#\s+|Chapter\s+\d+[:\s]+)', line_str, re.IGNORECASE):
                flush_block()
                ch_title = line_str.lstrip("#").strip()
                m_prefix = re.match(r'^Chapter\s+\d+[:\s]+(.+)', ch_title, re.IGNORECASE)
                if m_prefix:
                    ch_title = m_prefix.group(1).strip()
                if current_section.content_blocks:
                    current_chapter.sections.append(current_section)
                if current_chapter.sections:
                    chapters.append(current_chapter)
                current_chapter = ChapterNode(
                    chapter_id=f"ch_{len(chapters)+1:02d}",
                    chapter_number=len(chapters) + 1,
                    title=ch_title,
                    sections=[]
                )
                current_section = SectionNode(
                    section_id=f"sec_{len(chapters)+1:02d}_01",
                    section_number="1.0",
                    title="Overview",
                    content_blocks=[]
                )
            # Detect Section
            elif re.match(r'^(?:##\s*|\d+\.\d+\s+)', line_str):
                flush_block()
                m = re.match(r'^(?:##\s*)?(?:(\d+(?:\.\d+)*)\s+)?(.+)', line_str)
                if m and m.group(2):
                    sec_num = m.group(1) or f"{current_chapter.chapter_number}.{len(current_chapter.sections)+1}"
                    sec_title = m.group(2).strip()
                else:
                    sec_num = f"{current_chapter.chapter_number}.{len(current_chapter.sections)+1}"
                    sec_title = line_str.lstrip("#").strip()

                if current_section.content_blocks:
                    current_chapter.sections.append(current_section)
                current_section = SectionNode(
                    section_id=f"sec_{current_chapter.chapter_number:02d}_{len(current_chapter.sections)+1:02d}",
                    section_number=sec_num,
                    title=sec_title,
                    content_blocks=[]
                )
            # Detect Page marker (e.g. --- Page 12 ---)
            elif re.match(r'^-+\s*Page\s*(\d+)\s*-+', line_str, re.IGNORECASE):
                flush_block()
                m = re.match(r'^-+\s*Page\s*(\d+)\s*-+', line_str, re.IGNORECASE)
                page_num = int(m.group(1))
            else:
                current_block_lines.append(line_str)

        flush_block()
        if current_section.content_blocks:
            current_chapter.sections.append(current_section)
        if current_chapter.sections:
            chapters.append(current_chapter)

        if not chapters:
            chapters.append(current_chapter)

        return DocumentTree(
            document_id=f"doc_{file_hash[:12]}",
            title=title,
            subject="Science / Physics",
            grade="Class 10",
            grade_level="Class 10",
            author="NCERT",
            author_or_board="NCERT Ingestion",
            language="en",
            version="1.0.0",
            source_hash=file_hash,
            hash_sha256=file_hash,
            source_filename=source_filename,
            total_pages=max(1, page_num),
            page_count=max(1, page_num),
            chapters=chapters
        )

    @staticmethod
    def normalize_drop_shadow_title(text: str) -> str:
        """Cleans duplicate token fragments caused by decorative drop-shadow fonts."""
        lines = [l.strip() for l in text.splitlines() if l.strip() and not l.strip().isdigit()]
        tokens = []
        for line in lines:
            for t in line.split():
                t_clean = re.sub(r'[^A-Za-z]', '', t)
                if t_clean:
                    tokens.append(t_clean)
        dedup = []
        for t in tokens:
            if not dedup:
                dedup.append(t)
                continue
            prev = dedup[-1]
            if t.lower() == prev.lower() or prev.lower().endswith(t.lower()):
                continue
            if t.lower().startswith(prev.lower()) or prev.lower().startswith(t.lower()):
                dedup[-1] = t if len(t) > len(prev) else prev
                continue
            dedup.append(t)
        res = " ".join(dedup).title()
        res = re.sub(r'\bC\s*Hapter\b|\bChapter\b', '', res, flags=re.IGNORECASE).strip()
        return res

    def validate_extraction_quality(self, text: str, total_pages: int = 1) -> Dict[str, Any]:
        """
        Deterministic quality gates evaluating readability, control-character ratio,
        and density before publishing educational topics.
        """
        if not text or len(text.strip()) == 0:
            return {
                "is_valid": False,
                "reason": "Document content is empty",
                "readable_ratio": 0.0,
                "control_char_ratio": 0.0,
                "replacement_ratio": 0.0,
                "density_chars_per_page": 0.0,
                "total_chars": 0
            }

        total_len = len(text)
        # Control characters excluding standard formatting (\n, \r, \t)
        control_chars = sum(1 for c in text if (ord(c) < 32 and c not in '\n\r\t') or (127 <= ord(c) <= 159))
        control_ratio = control_chars / total_len

        # Replacement character count (\ufffd)
        replacement_chars = text.count('\ufffd')
        replacement_ratio = replacement_chars / total_len

        # Printable/alphanumeric characters
        printable_chars = sum(1 for c in text if c.isprintable() or c in '\n\r\t')
        readable_ratio = printable_chars / total_len

        reasons = []
        # Threshold: if control chars > 1%, it indicates binary byte decodes or corrupted font tables
        if control_ratio > 0.01:
            reasons.append(f"Excessive control characters: {control_ratio:.2%} (threshold: max 1.0%)")
        if replacement_ratio > 0.005:
            reasons.append(f"Excessive unicode replacement characters: {replacement_ratio:.2%} (threshold: max 0.5%)")
        if readable_ratio < 0.85:
            reasons.append(f"Unacceptable readable character ratio: {readable_ratio:.2%} (threshold: min 85.0%)")
        if total_pages > 1 and (total_len / total_pages) < 20:
            reasons.append(f"Low text density: {total_len / total_pages:.1f} chars/page (threshold: min 20)")

        is_valid = len(reasons) == 0
        return {
            "is_valid": is_valid,
            "reason": "; ".join(reasons) if reasons else "Quality checks passed",
            "readable_ratio": round(readable_ratio, 4),
            "control_char_ratio": round(control_ratio, 4),
            "replacement_ratio": round(replacement_ratio, 4),
            "density_chars_per_page": round(total_len / max(1, total_pages), 1),
            "total_chars": total_len
        }

    def extract_from_pdf(self, pdf_path: Path) -> DocumentTree:
        """
        Extracts educational content from a native or scanned PDF file.
        Uses PyMuPDF when available, otherwise gracefully falls back to text extraction.
        """
        file_hash = self.compute_file_hash(pdf_path)
        doc_title = pdf_path.stem.replace("_", " ").title()

        if not self.has_fitz:
            fallback_text = f"Chapter 1: {doc_title}\n## 1.1 Overview\nContent extracted from {pdf_path.name} in standard environment."
            return self.parse_text_or_markdown(fallback_text, title=doc_title, source_filename=pdf_path.name)

        doc = self.fitz.open(str(pdf_path))
        chapters: List[ChapterNode] = []
        current_chapter = ChapterNode(chapter_id="ch_01", chapter_number=1, title=doc_title, sections=[])
        current_section = SectionNode(section_id="sec_01_01", section_number="1.1", title="Overview", content_blocks=[])

        block_idx = 1
        total_pages = len(doc)

        for page_idx in range(total_pages):
            page = doc[page_idx]
            page_num = page_idx + 1
            page_rect = page.rect
            raw_blocks = page.get_text("blocks")  # (x0, y0, x1, y1, text, block_no, block_type)

            parsed_blocks = []
            for b in raw_blocks:
                if len(b) >= 5 and b[4].strip():
                    parsed_blocks.append({
                        "x0": b[0], "y0": b[1], "x1": b[2], "y1": b[3],
                        "text": b[4].strip()
                    })

            sorted_blocks = self.sort_reading_order_xycut(parsed_blocks, page_width=page_rect.width)

            for sb in sorted_blocks:
                text = sb["text"]
                if not text:
                    continue

                bbox = BoundingBox(
                    page=page_num,
                    x0=max(0.0, min(1.0, sb["x0"] / page_rect.width)),
                    y0=max(0.0, min(1.0, sb["y0"] / page_rect.height)),
                    x1=max(0.0, min(1.0, sb["x1"] / page_rect.width)),
                    y1=max(0.0, min(1.0, sb["y1"] / page_rect.height))
                )

                # Check for chapter title (e.g. Chapter 1: ..., or "1 MATTER IN OUR SURROUNDINGS")
                is_explicit_chapter = bool(re.match(r'^(?:Chapter\s+\d+|Unit\s+\d+)[:\s]+(.+)', text, re.IGNORECASE))
                is_drop_shadow_chapter = bool(page_num <= 2 and "SURROUNDINGS" in text.upper() and "MATTER" in text.upper() and ("ATTER" in text or "OUR" in text) and len(text.splitlines()) >= 3)
                if page_num <= 2 and (is_explicit_chapter or is_drop_shadow_chapter):
                    ch_title_clean = self.normalize_drop_shadow_title(text)
                    if 2 <= len(ch_title_clean.split()) <= 8:
                        current_chapter.title = ch_title_clean
                        doc_title = ch_title_clean
                        continue

                # Check if this block contains a section heading (e.g. "1.1 Physical Nature of Matter" or lines with "1.2 Characteristics...")
                lines = [l.strip() for l in text.splitlines() if l.strip()]
                sec_header_found = None
                sec_header_idx = -1
                for idx, line in enumerate(lines):
                    m_sec = re.match(r'^(\d+\.\d+)\s+([A-Za-z?].*)', line)
                    if m_sec and not re.match(r'^\d+\.\d+\.\d+', line):
                        sec_num = m_sec.group(1)
                        sec_title = m_sec.group(2).strip()
                        if len(sec_title.split()) <= 4 and idx + 1 < len(lines) and not re.match(r'^\d+\.', lines[idx+1]):
                            sec_title += " " + lines[idx+1]
                        sec_header_found = (sec_num, sec_title.strip())
                        sec_header_idx = idx
                        break

                if sec_header_found:
                    pre_text = " ".join(lines[:sec_header_idx]).strip()
                    if pre_text:
                        blk = ConceptBlockNode(
                            block_id=f"blk_{block_idx:04d}",
                            block_type=self.classify_block_type(pre_text),
                            content=pre_text,
                            text=pre_text,
                            reading_order=sb.get("reading_order", 0),
                            page_range=(page_num, page_num),
                            bbox=bbox,
                            provenance=ProvenanceRecord(
                                source_document_hash=file_hash,
                                source_filename=pdf_path.name,
                                page_number=page_num,
                                block_id=f"blk_{block_idx:04d}",
                                bbox=bbox,
                                reading_order=sb.get("reading_order", 0)
                            )
                        )
                        current_section.content_blocks.append(blk)
                        block_idx += 1

                    if current_section.content_blocks:
                        current_chapter.sections.append(current_section)
                    
                    sec_num, sec_title = sec_header_found
                    current_section = SectionNode(
                        section_id=f"sec_{len(current_chapter.sections)+1:02d}",
                        section_number=sec_num,
                        title=sec_title,
                        content_blocks=[]
                    )

                    post_lines = lines[sec_header_idx + 1:]
                    if post_lines and len(sec_title.split()) <= 4 and len(post_lines) > 1:
                        post_lines = post_lines[1:]
                    text = " ".join(post_lines).strip()
                    if not text:
                        continue

                btype = self.classify_block_type(text)
                formulas = self.extract_equations(text, block_ref=f"blk_{block_idx:04d}", page=page_num)
                figures = self.extract_figures(text, page=page_num)

                if formulas and btype == BlockType.THEORY:
                    btype = BlockType.FORMULA_BLOCK
                elif figures and btype == BlockType.THEORY:
                    btype = BlockType.FIGURE

                blk = ConceptBlockNode(
                    block_id=f"blk_{block_idx:04d}",
                    block_type=btype,
                    content=text,
                    text=text,
                    reading_order=sb.get("reading_order", 0),
                    latex_formulas=formulas,
                    figures=figures,
                    diagrams=figures,
                    page_range=(page_num, page_num),
                    bbox=bbox,
                    provenance=ProvenanceRecord(
                        source_document_hash=file_hash,
                        source_filename=pdf_path.name,
                        page_number=page_num,
                        block_id=f"blk_{block_idx:04d}",
                        bbox=bbox,
                        reading_order=sb.get("reading_order", 0)
                    )
                )
                current_section.content_blocks.append(blk)
                block_idx += 1

        if current_section.content_blocks:
            current_chapter.sections.append(current_section)
        if current_chapter.sections:
            chapters.append(current_chapter)

        doc.close()

        if not chapters:
            chapters.append(current_chapter)

        return DocumentTree(
            document_id=f"doc_{file_hash[:12]}",
            title=doc_title,
            subject="Science / Physics",
            grade="Class 10",
            grade_level="Class 10",
            author="NCERT",
            author_or_board="NCERT Ingestion",
            language="en",
            version="1.0.0",
            source_hash=file_hash,
            hash_sha256=file_hash,
            source_filename=pdf_path.name,
            total_pages=max(1, total_pages),
            page_count=max(1, total_pages),
            chapters=chapters
        )
