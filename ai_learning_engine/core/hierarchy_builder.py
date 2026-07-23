"""
Book Memory System — Phase 1.1: Hierarchy Builder
──────────────────────────────────────────────────
Builds a Table of Contents tree from PDF structural signals.
Uses font-size census and numbering patterns to detect heading levels.
No vision models required.
"""

import re
import fitz  # PyMuPDF
from collections import Counter


# ─── NUMBERING PATTERNS (ordered by specificity) ───

HEADING_PATTERNS = [
    # Chapter-level patterns
    (re.compile(r'^(Chapter|Unit|Module)\s+\d+', re.I), 0, "CHAPTER"),
    # Section-level: "11.2 ELECTRIC POTENTIAL"
    (re.compile(r'^\d+\.\d+\s+[A-Z]'), 1, "SECTION"),
    # Sub-section: "11.6.1 Resistors in Series"
    (re.compile(r'^\d+\.\d+\.\d+\s+'), 2, "SUBSECTION"),
    # Activity headers
    (re.compile(r'^Activity\s+\d+', re.I), 2, "ACTIVITY"),
    # Example headers
    (re.compile(r'^Example\s+\d+', re.I), 2, "SOLVED_EXAMPLE"),
    # Exercise / Question headers
    (re.compile(r'^(EXERCISES|E\s*X\s*E\s*R\s*C\s*I\s*S\s*E\s*S)', re.I), 2, "EXERCISE_QUESTIONS"),
    # "What you have learnt" / Summary
    (re.compile(r'^(What you have learnt|Summary|Key Points)', re.I), 2, "SUMMARY"),
    # Question block marker
    (re.compile(r'^Q\s*U\s*E\s*S\s*T\s*I\s*O\s*N\s*S', re.I), 2, "EXERCISE_QUESTIONS"),
]


def build_font_census(doc):
    """
    Scan the entire document to determine font-size tiers.
    Returns a sorted list of (font_size, count) tuples and a tier mapping.
    
    Tier logic:
      - Body text = the most frequently used font size
      - Heading tiers = font sizes significantly larger than body text
    """
    font_counter = Counter()
    bold_fonts = set()

    for page in doc:
        blocks = page.get_text("dict", flags=fitz.TEXT_PRESERVE_WHITESPACE)["blocks"]
        for block in blocks:
            if block.get("type", 0) != 0:
                continue
            for line in block.get("lines", []):
                for span in line.get("spans", []):
                    text = span.get("text", "").strip()
                    if not text or len(text) < 2:
                        continue
                    size = round(span.get("size", 0), 1)
                    font_counter[size] += len(text)
                    flags = span.get("flags", 0)
                    if flags & 2 ** 4:  # Bold flag
                        bold_fonts.add(size)

    if not font_counter:
        return [], {}, 12.0

    # The most common font size is body text
    body_size = font_counter.most_common(1)[0][0]
    
    # All unique sizes sorted descending
    all_sizes = sorted(font_counter.keys(), reverse=True)
    
    # Heading sizes: larger than body text by at least 1.5pt
    heading_sizes = [s for s in all_sizes if s > body_size + 1.0]
    
    # Build tier mapping
    tier_map = {}
    for s in all_sizes:
        if s in heading_sizes:
            # Rank by size: biggest = tier 0 (chapter), next = tier 1, etc.
            rank = heading_sizes.index(s)
            tier_map[s] = min(rank, 2)  # Cap at tier 2
        else:
            tier_map[s] = -1  # Not a heading

    return all_sizes, tier_map, body_size


def detect_heading(text, font_size, tier_map, body_size):
    """
    Determine if a text line is a heading and its level.
    
    Returns: (level, heading_type) or (None, None)
      level: 0=Chapter, 1=Section, 2=Sub-section
      heading_type: "CHAPTER", "SECTION", "ACTIVITY", etc.
    """
    text = text.strip()
    if not text or len(text) < 3:
        return None, None

    # Clean repeated heading text (PDF renders "11.3 CIRCUIT DIAGRAM" multiple times)
    text = _dedup_repeated_text(text)
    if len(text) > 120:
        return None, None

    # ─── Check numbering patterns first (most reliable) ───
    for pattern, level, h_type in HEADING_PATTERNS:
        if pattern.match(text):
            return level, h_type

    # ─── Check font-size tier ───
    tier = tier_map.get(round(font_size, 1), -1)
    if tier >= 0 and font_size > body_size + 1.0:
        # It's a heading by font size. Determine type from content.
        if tier == 0:
            return 0, "CHAPTER"
        elif tier == 1:
            return 1, "SECTION"
        else:
            return 2, "SUBSECTION"

    return None, None


def _dedup_repeated_text(text):
    """
    Clean repeated heading text like '11.3 CIRCUIT DIAGRAM 11.3 CIRCUIT DIAGRAM'.
    Detects if the text is a repeated pattern and returns just one instance.
    """
    text = text.strip()
    if len(text) < 10:
        return text
    
    # Try splitting in half and checking if both halves are similar
    half = len(text) // 2
    for split_point in range(half - 5, half + 5):
        if split_point <= 0 or split_point >= len(text):
            continue
        left = text[:split_point].strip()
        right = text[split_point:].strip()
        if left and right.startswith(left[:min(15, len(left))]):
            return left
    
    # Try finding the first numbered segment (e.g., "11.3 CIRCUIT DIAGRAM")
    match = re.match(r'(\d+\.\d+(?:\.\d+)?\s+.{5,40?})\s+\d+\.\d+', text)
    if match:
        return match.group(1).strip()
    
    return text


def build_toc_tree(doc):
    """
    Build a hierarchical Table of Contents tree from the document.
    
    Returns:
        dict: Nested tree structure with id, title, level, type, page_start, children
    """
    _, tier_map, body_size = build_font_census(doc)

    root = {
        "id": "root",
        "title": "Document Root",
        "level": -1,
        "type": "ROOT",
        "page_start": 1,
        "page_end": len(doc),
        "children": []
    }

    # Stack for maintaining parent context: [(node, level)]
    stack = [(root, -1)]
    heading_counter = 0
    seen_headings = set()  # Deduplicate identical headings on the same page

    for page_num in range(len(doc)):
        page = doc[page_num]
        blocks = page.get_text("dict", flags=fitz.TEXT_PRESERVE_WHITESPACE)["blocks"]

        for block in blocks:
            if block.get("type", 0) != 0:
                continue

            # Build the FULL block text first, then check as heading
            block_text = ""
            max_font_size = 0
            for line in block.get("lines", []):
                for span in line.get("spans", []):
                    block_text += span.get("text", "")
                    max_font_size = max(max_font_size, span.get("size", 0))
                block_text += " "

            block_text = block_text.strip()
            if not block_text:
                continue

            level, h_type = detect_heading(block_text, max_font_size, tier_map, body_size)
            if level is None:
                continue

            # Deduplicate: skip if same title already seen on this page
            dedup_key = (page_num, block_text[:60])
            if dedup_key in seen_headings:
                continue
            seen_headings.add(dedup_key)

            heading_counter += 1
            node = {
                "id": f"h_{heading_counter}",
                "title": block_text,
                "level": level,
                "type": h_type,
                "page_start": page_num + 1,
                "page_end": page_num + 1,
                "children": []
            }

            # Find the correct parent by popping stack until we find
            # a node with a LOWER level number (= higher in hierarchy)
            while len(stack) > 1 and stack[-1][1] >= level:
                stack.pop()

            # Add as child of current parent
            parent_node = stack[-1][0]
            # Update parent's page_end
            parent_node["page_end"] = max(parent_node["page_end"], page_num + 1)
            parent_node["children"].append(node)

            # Push this node onto the stack
            stack.append((node, level))

    # Final pass: update page_end for all nodes
    _update_page_ends(root, len(doc))

    return root


def _update_page_ends(node, max_page):
    """Recursively update page_end based on children."""
    if node["children"]:
        for i, child in enumerate(node["children"]):
            # A child's page_end extends to the start of the next sibling - 1
            if i + 1 < len(node["children"]):
                next_start = node["children"][i + 1]["page_start"]
                child["page_end"] = max(child["page_end"], next_start - 1)
            else:
                child["page_end"] = max(child["page_end"], node["page_end"])
            _update_page_ends(child, max_page)


def flatten_toc(tree, result=None, depth=0):
    """Flatten the TOC tree into a list for debugging/display."""
    if result is None:
        result = []
    
    indent = "  " * depth
    if tree["level"] >= 0:
        result.append(f"{indent}[{tree['type']}] {tree['title']} (pp. {tree['page_start']}-{tree['page_end']})")
    
    for child in tree.get("children", []):
        flatten_toc(child, result, depth + 1)
    
    return result


def find_section_for_page(tree, page_num):
    """Find the deepest section node that contains a given page number."""
    best = tree
    for child in tree.get("children", []):
        if child["page_start"] <= page_num <= child["page_end"]:
            deeper = find_section_for_page(child, page_num)
            if deeper["level"] > best["level"]:
                best = deeper
    return best


def get_breadcrumb(tree, page_num, block_seq=None):
    """
    Build a breadcrumb string like "Electricity > Resistance > Ohm's Law"
    for a given page number.
    """
    path = []
    _find_path(tree, page_num, path)
    titles = [node["title"] for node in path if node["level"] >= 0]
    return " > ".join(titles) if titles else "Document"


def _find_path(tree, page_num, path):
    """Recursively find the path from root to the deepest node containing page_num."""
    if tree["page_start"] <= page_num <= tree["page_end"]:
        path.append(tree)
        for child in tree.get("children", []):
            if child["page_start"] <= page_num <= child["page_end"]:
                _find_path(child, page_num, path)
                return
