"""
Extracts structured text from PDF using PyMuPDF.
Preserves heading hierarchy (chapters → sections → subsections).
Identifies content types: text, definition, example, formula, practice problem.

Output: list of TextChunk objects ready for embedding and LLM extraction.
"""

import fitz   # PyMuPDF
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, List, Dict, Tuple
import logging

logger = logging.getLogger("onebuk.pdf")


@dataclass
class TextChunk:
    chunk_index: int
    chapter_title: str
    section_title: str
    page_number: int
    content: str
    content_type: str          # text | definition | example | formula | practice_problem
    word_count: int = 0
    font_sizes: list = field(default_factory=list)


class PDFProcessor:
    """
    Extracts and structures text from a physics textbook PDF.
    Uses font size analysis to detect heading hierarchy.
    Splits content into semantic chunks of 150-400 words each.
    """

    MIN_CHUNK_WORDS = 60        # Don't create tiny chunks
    MAX_CHUNK_WORDS = 350       # Split large sections
    TARGET_CHUNK_WORDS = 200    # Ideal chunk size

    # Patterns that signal content type
    DEFINITION_PATTERNS = [
        r'^(definition|define|key term|terminology):?\s',
        r'is defined as',
        r'we define',
        r'\bdefn\b',
    ]
    EXAMPLE_PATTERNS = [
        r'^(example|worked example|sample problem|illustration):?\s',
        r'^example \d',
    ]
    FORMULA_PATTERNS = [
        r'^(equation|formula|expression):?\s',
        r'[=≈∝∫∑√∆]',
    ]
    PROBLEM_PATTERNS = [
        r'^(problem|exercise|question|practice):?\s',
        r'^problem \d',
        r'^\d+\.\s+[A-Z]',   # "1. A ball is..."
        r'find the|calculate the|determine the|what is the',
    ]

    def __init__(self, pdf_path: str):
        self.pdf_path = Path(pdf_path)
        self.doc = fitz.open(str(pdf_path))
        self.total_pages = len(self.doc)

    def extract(self, progress_callback=None) -> Tuple[List[TextChunk], Dict]:
        """
        Main entry point. Returns (chunks, metadata).
        metadata: {title, author, total_pages, total_words}
        """
        metadata = self._extract_metadata()
        raw_blocks = self._extract_blocks(progress_callback)
        heading_sizes = self._detect_heading_sizes(raw_blocks)
        structured = self._structure_blocks(raw_blocks, heading_sizes)
        chunks = self._create_chunks(structured)
        logger.info(f"Extracted {len(chunks)} chunks from {self.total_pages} pages")
        return chunks, metadata

    def _extract_metadata(self) -> dict:
        meta = self.doc.metadata or {}
        return {
            "title": meta.get("title", self.pdf_path.stem),
            "author": meta.get("author", "Unknown"),
            "total_pages": self.total_pages,
        }

    def _extract_blocks(self, progress_callback=None) -> list[dict]:
        """Extract all text blocks with font size info."""
        blocks = []
        for page_num, page in enumerate(self.doc):
            if progress_callback and page_num % 10 == 0:
                pct = (page_num / self.total_pages) * 20  # first 20% of progress
                progress_callback(pct, f"Reading page {page_num + 1}/{self.total_pages}")

            page_blocks = page.get_text("dict", flags=fitz.TEXT_PRESERVE_WHITESPACE)
            for block in page_blocks.get("blocks", []):
                if block.get("type") != 0:  # skip images
                    continue
                lines = []
                font_sizes = []
                for line in block.get("lines", []):
                    line_text = ""
                    for span in line.get("spans", []):
                        line_text += span.get("text", "")
                        font_sizes.append(span.get("size", 12.0))
                    if line_text.strip():
                        lines.append(line_text.strip())
                text = " ".join(lines).strip()
                if len(text) < 10:
                    continue
                avg_font = sum(font_sizes) / len(font_sizes) if font_sizes else 12.0
                blocks.append({
                    "text": text,
                    "page": page_num + 1,
                    "avg_font_size": avg_font,
                    "max_font_size": max(font_sizes) if font_sizes else 12.0,
                    "is_bold": any("Bold" in str(span.get("font", ""))
                                   for line in block.get("lines", [])
                                   for span in line.get("spans", [])),
                })
        return blocks

    def _detect_heading_sizes(self, blocks: list[dict]) -> dict:
        """
        Heuristically identify heading font sizes by finding
        the most common large font sizes above the body text size.
        Returns: {level: min_font_size} for h1, h2, h3
        """
        sizes = sorted(set(b["max_font_size"] for b in blocks), reverse=True)
        body_size = self._estimate_body_size(blocks)
        heading_sizes = [s for s in sizes if s > body_size * 1.15]
        return {
            "h1": heading_sizes[0] if len(heading_sizes) > 0 else body_size * 1.8,
            "h2": heading_sizes[1] if len(heading_sizes) > 1 else body_size * 1.4,
            "h3": heading_sizes[2] if len(heading_sizes) > 2 else body_size * 1.2,
            "body": body_size,
        }

    def _estimate_body_size(self, blocks: list[dict]) -> float:
        """Find the most common font size (body text)."""
        from collections import Counter
        sizes = [round(b["avg_font_size"], 1) for b in blocks]
        if not sizes:
            return 12.0
        return Counter(sizes).most_common(1)[0][0]

    def _structure_blocks(self, blocks: list[dict], heading_sizes: dict) -> list[dict]:
        """
        Annotate each block with its heading level and current chapter/section.
        """
        structured = []
        current_chapter = ""
        current_section = ""

        for block in blocks:
            fs = block["max_font_size"]
            text = block["text"]

            if fs >= heading_sizes["h1"] * 0.95:
                level = "chapter"
                current_chapter = text
                current_section = ""
            elif fs >= heading_sizes["h2"] * 0.95:
                level = "section"
                current_section = text
            elif fs >= heading_sizes["h3"] * 0.95 or (block["is_bold"] and len(text) < 80):
                level = "subsection"
            else:
                level = "body"

            content_type = self._classify_content(text)
            structured.append({
                **block,
                "level": level,
                "chapter": current_chapter,
                "section": current_section,
                "content_type": content_type,
            })
        return structured

    def _classify_content(self, text: str) -> str:
        text_lower = text.lower()
        for pat in self.PROBLEM_PATTERNS:
            if re.search(pat, text_lower):
                return "practice_problem"
        for pat in self.DEFINITION_PATTERNS:
            if re.search(pat, text_lower):
                return "definition"
        for pat in self.EXAMPLE_PATTERNS:
            if re.search(pat, text_lower):
                return "example"
        for pat in self.FORMULA_PATTERNS:
            if re.search(pat, text):
                return "formula"
        return "text"

    def _create_chunks(self, structured: list[dict]) -> list[TextChunk]:
        """
        Group body blocks into chunks of ~TARGET_CHUNK_WORDS words.
        Each chunk stays within the same section.
        Heading blocks always start a new chunk.
        """
        chunks = []
        chunk_index = 0
        current_texts = []
        current_words = 0
        current_chapter = ""
        current_section = ""
        current_page = 1
        current_types = []

        def flush():
            nonlocal chunk_index, current_texts, current_words, current_types
            if not current_texts:
                return
            content = " ".join(current_texts)
            wc = len(content.split())
            if wc < self.MIN_CHUNK_WORDS:
                return  # too short, skip
            # Dominant content type
            from collections import Counter
            ctype = Counter(current_types).most_common(1)[0][0] if current_types else "text"
            chunks.append(TextChunk(
                chunk_index=chunk_index,
                chapter_title=current_chapter,
                section_title=current_section,
                page_number=current_page,
                content=content,
                content_type=ctype,
                word_count=wc,
            ))
            chunk_index += 1
            current_texts.clear()
            current_words = 0
            current_types.clear()

        for block in structured:
            # Headings flush current chunk and start fresh
            if block["level"] in ("chapter", "section"):
                flush()
                current_chapter = block["chapter"]
                current_section = block["section"]
                current_page = block["page"]
                continue

            words = len(block["text"].split())
            # Section change forces flush
            if block["section"] != current_section and current_texts:
                flush()
                current_section = block["section"]
                current_chapter = block["chapter"]

            current_texts.append(block["text"])
            current_words += words
            current_page = block["page"]
            current_types.append(block["content_type"])

            # Flush when approaching max size
            if current_words >= self.MAX_CHUNK_WORDS:
                flush()

        flush()  # Last chunk
        return chunks

    def close(self):
        self.doc.close()
