"""
IAECLS — PDF Extractor (Upgraded)
─────────────────────────────────
Extracts text from student PDFs with chapter-aware chunking.
Uses PyMuPDF (fitz) for extraction and font-size analysis for headings.
"""

import fitz
import re


def extract_text(pdf_path):
    """Basic full-text extraction (legacy compatibility)."""
    doc = fitz.open(pdf_path)
    text = ""
    for page in doc:
        text += page.get_text()
    doc.close()
    return text


def extract_chapters(pdf_path):
    """
    Advanced extraction: splits PDF into chapter-like chunks
    based on large-font headings and page structure.
    
    Returns: list of {title, pages, text}
    """
    doc = fitz.open(pdf_path)
    chapters = []
    current_chapter = {
        "title": "Introduction",
        "pages": [],
        "text": ""
    }

    for page_num in range(len(doc)):
        page = doc[page_num]
        blocks = page.get_text("dict")["blocks"]

        page_text = ""
        found_heading = False

        for block in blocks:
            if "lines" not in block:
                continue

            for line in block["lines"]:
                line_text = ""
                max_font_size = 0

                for span in line["spans"]:
                    line_text += span["text"]
                    max_font_size = max(max_font_size, span["size"])

                line_text = line_text.strip()
                if not line_text:
                    continue

                # Detect chapter headings: large font (>14pt) or
                # lines starting with "Chapter", "Unit", "Lesson", numbered headings
                is_heading = (
                    max_font_size >= 14 or
                    re.match(r'^(Chapter|Unit|Lesson|Module|Section|Topic)\s+\d', line_text, re.I) or
                    re.match(r'^\d+\.\s+[A-Z]', line_text)
                )

                if is_heading and len(line_text) > 3 and len(line_text) < 100:
                    # Save current chapter if it has content
                    if current_chapter["text"].strip():
                        chapters.append(current_chapter)

                    current_chapter = {
                        "title": line_text,
                        "pages": [page_num + 1],
                        "text": ""
                    }
                    found_heading = True
                else:
                    page_text += line_text + " "

        current_chapter["text"] += page_text + "\n"
        if page_num + 1 not in current_chapter["pages"]:
            current_chapter["pages"].append(page_num + 1)

    # Don't forget the last chapter
    if current_chapter["text"].strip():
        chapters.append(current_chapter)

    doc.close()

    # If no chapters detected, treat the whole PDF as one chunk
    if len(chapters) == 0:
        full_text = extract_text(pdf_path)
        chapters = [{"title": "Full Document", "pages": list(range(1, len(doc) + 1)), "text": full_text}]

    # Clean up chapter text
    for ch in chapters:
        ch["text"] = _clean_chapter_text(ch["text"])

    print(f"📖 Extracted {len(chapters)} chapters from PDF")
    for ch in chapters:
        print(f"   • {ch['title']} ({len(ch['text'])} chars, pages {ch['pages'][0]}-{ch['pages'][-1]})")

    return chapters


def _clean_chapter_text(text):
    """Clean extracted text for LLM consumption."""
    # Collapse whitespace
    text = re.sub(r'\n+', '\n', text)
    text = re.sub(r'[ \t]+', ' ', text)
    # Remove page numbers and headers/footers (common patterns)
    text = re.sub(r'\n\s*\d+\s*\n', '\n', text)
    # Remove very short lines (likely headers/footers)
    lines = text.split('\n')
    lines = [l for l in lines if len(l.strip()) > 10 or l.strip() == '']
    return '\n'.join(lines).strip()