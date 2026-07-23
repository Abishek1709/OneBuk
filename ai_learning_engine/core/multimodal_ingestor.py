"""
Book Memory System — Phase 1.2: Multimodal Ingestor (V2)
─────────────────────────────────────────────────────────
Extracts sequential, typed blocks from a PDF to build the foundational
Memory object. Each block is classified by content type using PDF metadata,
styling, and positional analysis — no vision models required.

Content Types:
  HEADING, THEORY, FORMULA_BLOCK, SOLVED_EXAMPLE, ACTIVITY,
  EXERCISE_QUESTIONS, TABLE, FIGURE_CAPTION, IMAGE, SUMMARY, FOOTNOTE
"""

import re
import fitz  # PyMuPDF
import hashlib

from ai_learning_engine.core.hierarchy_builder import (
    build_font_census, detect_heading, build_toc_tree, get_breadcrumb, flatten_toc,
    _dedup_repeated_text
)
from ai_learning_engine.core.image_linker import link_images, is_caption


# ─── ELEMENT CLASSIFICATION PATTERNS ───

FORMULA_INDICATORS = set("=×÷∝∑∫∂±√≈≠≤≥πρΩµεδλσφθαβγ")
FORMULA_REGEX = re.compile(r'[A-Z]\s*=\s*[A-Z/\d]|[²³⁻¹⁺]|10[–\-]\d|×\s*10')

EXAMPLE_PATTERN = re.compile(r'^Example\s+\d+', re.I)
ACTIVITY_PATTERN = re.compile(r'^Activity\s+\d+', re.I)
EXERCISE_PATTERN = re.compile(r'^(EXERCISES|E\s*X\s*E\s*R\s*C\s*I\s*S\s*E\s*S)', re.I)
QUESTION_BLOCK_PATTERN = re.compile(r'Q\s*U\s*E\s*S\s*T\s*I\s*O\s*N\s*S', re.I)
SUMMARY_PATTERN = re.compile(r'^(What you have learnt|Summary|Key Points)', re.I)

ACTIVITY_VERBS = {"set up", "connect", "note", "observe", "plug", "measure",
                  "record", "tabulate", "repeat", "calculate", "plot", "take"}


def classify_text_block(text, font_size, body_size, tier_map, page_height, bbox):
    """
    Classify a text block into a content type based on cascading rules.
    
    Priority order:
      1. HEADING (by font/numbering)
      2. FIGURE_CAPTION (matches caption pattern)
      3. FORMULA_BLOCK (math symbols + short)
      4. FOOTNOTE (small font at page bottom)
      5. THEORY (default)
    """
    text_stripped = text.strip()
    if not text_stripped:
        return "EMPTY", None

    # ─── Rule 1: HEADING ───
    level, h_type = detect_heading(text_stripped, font_size, tier_map, body_size)
    if level is not None:
        return "HEADING", h_type

    # ─── Rule 2: FIGURE_CAPTION ───
    if is_caption(text_stripped):
        return "FIGURE_CAPTION", None

    # ─── Rule 3: FORMULA_BLOCK ───
    if _is_formula_block(text_stripped):
        return "FORMULA_BLOCK", None

    # ─── Rule 4: FOOTNOTE (small font at bottom of page) ───
    if font_size < body_size - 1.5 and bbox[3] > page_height * 0.85:
        return "FOOTNOTE", None

    # ─── Default: THEORY ───
    return "THEORY", None


def _is_formula_block(text):
    """Detect if a text block is primarily a mathematical formula."""
    text = text.strip()
    if len(text) > 150:
        return False  # Formulas are short
    if len(text) < 3:
        return False

    # Check for formula indicators
    indicator_count = sum(1 for ch in text if ch in FORMULA_INDICATORS)
    if indicator_count >= 2:
        return True

    # Check regex patterns
    if FORMULA_REGEX.search(text):
        return True

    return False


def extract_book_memory(pdf_path):
    """
    Main entry point: Parse a PDF into a fully typed, sequentially ordered
    list of content blocks with metadata.
    
    Returns:
        dict with status, metrics, toc_tree, blocks, and book_profile
    """
    doc = fitz.open(pdf_path)
    total_pages = len(doc)
    
    print(f"📚 Book Memory Ingestion started for: {pdf_path}")
    print(f"   Total Pages: {total_pages}")

    # ─── Step 1: Build font census and TOC tree ───
    print("   🏗️  Building font census and heading hierarchy...")
    all_sizes, tier_map, body_size = build_font_census(doc)
    toc_tree = build_toc_tree(doc)

    toc_lines = flatten_toc(toc_tree)
    print(f"   📖 TOC Tree ({len(toc_lines)} headings detected):")
    for line in toc_lines[:15]:
        print(f"      {line}")
    if len(toc_lines) > 15:
        print(f"      ... and {len(toc_lines) - 15} more")

    # ─── Step 2: Extract all blocks with classification ───
    print("   🔍 Extracting and classifying content blocks...")
    blocks = []
    sequence_id = 0

    # Track "current section type" for context inheritance
    current_section_type = "THEORY"  # Default
    in_example = False
    in_activity = False
    in_exercise = False
    in_summary = False
    seen_headings = set()  # Deduplicate repeated heading blocks on same page

    for page_num in range(total_pages):
        page = doc[page_num]
        page_rect = page.rect
        page_height = page_rect.height
        page_blocks = page.get_text("dict", flags=fitz.TEXT_PRESERVE_WHITESPACE)["blocks"]

        for block in page_blocks:
            b_type = block.get("type", 0)
            bbox = block.get("bbox", [0, 0, 0, 0])

            if b_type == 1:  # ─── IMAGE BLOCK ───
                img_hash = ""
                try:
                    if "image" in block:
                        img_hash = hashlib.sha256(block["image"][:256]).hexdigest()[:16]
                except Exception:
                    pass

                blocks.append({
                    "sequence_id": sequence_id,
                    "type": "IMAGE",
                    "page": page_num + 1,
                    "bbox": list(bbox),
                    "content": "[IMAGE]",
                    "image_format": block.get("ext", "unknown"),
                    "image_size": [block.get("width", 0), block.get("height", 0)],
                    "image_hash": img_hash,
                    "parent_section": current_section_type
                })
                sequence_id += 1
                continue

            if b_type != 0:
                continue

            # ─── TEXT BLOCK ───
            text_content = ""
            max_font_size = 0
            for line in block.get("lines", []):
                for span in line.get("spans", []):
                    text_content += span.get("text", "")
                    max_font_size = max(max_font_size, span.get("size", 0))
                text_content += "\n"

            text_content = _clean_block_text(text_content)
            if not text_content:
                continue

            # Clean repeated text (PDF renders "11.3 CIRCUIT DIAGRAM" 5x in one block)
            text_content = _dedup_repeated_text(text_content)

            # Classify this block
            block_type, heading_subtype = classify_text_block(
                text_content, max_font_size, body_size, tier_map, page_height, bbox
            )

            if block_type == "EMPTY":
                continue

            # Deduplicate heading blocks (PDF can repeat same heading text)
            if block_type == "HEADING":
                dedup_key = (page_num, text_content[:60])
                if dedup_key in seen_headings:
                    continue
                seen_headings.add(dedup_key)

            # ─── Context inheritance: if we hit a heading, update the section type ───
            # CRITICAL: Section/Chapter headings ALWAYS reset context, even if
            # the previous block was an exercise question block.
            if block_type == "HEADING":
                if heading_subtype in ("CHAPTER", "SECTION", "SUBSECTION"):
                    # A structural heading ALWAYS resets all inline contexts
                    in_example = False
                    in_activity = False
                    in_exercise = False
                    in_summary = False
                    current_section_type = "THEORY"
                elif heading_subtype == "SOLVED_EXAMPLE":
                    in_example = True
                    in_activity = False
                    in_exercise = False
                    in_summary = False
                    current_section_type = "SOLVED_EXAMPLE"
                elif heading_subtype == "ACTIVITY":
                    in_activity = True
                    in_example = False
                    in_exercise = False
                    in_summary = False
                    current_section_type = "ACTIVITY"
                elif heading_subtype == "EXERCISE_QUESTIONS":
                    in_exercise = True
                    in_example = False
                    in_activity = False
                    in_summary = False
                    current_section_type = "EXERCISE_QUESTIONS"
                elif heading_subtype == "SUMMARY":
                    in_summary = True
                    in_example = False
                    in_activity = False
                    in_exercise = False
                    current_section_type = "SUMMARY"
            
            # ─── Promote THEORY blocks based on parent context ───
            effective_type = block_type
            if block_type == "THEORY":
                if in_example:
                    effective_type = "SOLVED_EXAMPLE"
                elif in_activity:
                    effective_type = "ACTIVITY"
                elif in_exercise:
                    effective_type = "EXERCISE_QUESTIONS"
                elif in_summary:
                    effective_type = "SUMMARY"

            # Build breadcrumb from TOC tree
            breadcrumb = get_breadcrumb(toc_tree, page_num + 1)

            blocks.append({
                "sequence_id": sequence_id,
                "type": effective_type,
                "heading_subtype": heading_subtype,
                "page": page_num + 1,
                "bbox": list(bbox),
                "content": text_content,
                "font_size": max_font_size,
                "breadcrumb": breadcrumb,
                "parent_section": current_section_type
            })
            sequence_id += 1

    doc.close()

    # ─── Step 3: Link images to captions and context ───
    print("   🖼️  Linking images to captions and context...")
    ref_map = link_images(blocks)

    # ─── Step 4: Calculate book profile ───
    type_counts = {}
    for b in blocks:
        t = b["type"]
        type_counts[t] = type_counts.get(t, 0) + 1

    total_blocks = len(blocks)
    book_profile = {}
    for t, count in type_counts.items():
        book_profile[t] = round(count / total_blocks, 3) if total_blocks > 0 else 0

    # ─── Summary ───
    print(f"\n   ✅ Ingestion Complete!")
    print(f"   Total Blocks: {total_blocks}")
    print(f"   Book Profile:")
    for t, pct in sorted(book_profile.items(), key=lambda x: -x[1]):
        print(f"      {t:25s}: {pct*100:5.1f}%  ({type_counts[t]} blocks)")

    return {
        "status": "success",
        "total_pages": total_pages,
        "total_blocks": total_blocks,
        "book_profile": book_profile,
        "toc_tree": toc_tree,
        "reference_map": ref_map,
        "blocks": blocks
    }


def _clean_block_text(text):
    """Clean a text block: collapse whitespace, strip."""
    text = re.sub(r'[ \t]+', ' ', text)
    text = text.strip()
    return text if len(text) > 1 else ""
