"""
Book Memory System — Phase 2.1: Noise Filter
─────────────────────────────────────────────
Statistically detects and removes noise from extracted blocks:
  - Repeated headers/footers (e.g., "Reprint 2025-26", "Science 174")
  - Page numbers
  - Running chapter titles
  - Copyright/watermark lines

Uses frequency + position analysis, NOT hardcoded patterns.
"""

import re
from collections import Counter


def detect_noise_patterns(blocks):
    """
    Identify text lines that appear repeatedly across pages at similar positions.
    These are headers, footers, page numbers, and watermarks.
    
    Returns:
        set of noise fingerprints (lowercased text patterns to remove)
    """
    # Collect short text blocks grouped by (text_fingerprint, y_position_bucket)
    line_positions = {}  # text_lower → set of pages
    position_buckets = {}  # text_lower → list of y_positions

    page_set = set()
    for block in blocks:
        page_set.add(block.get("page", 0))
        if block["type"] == "IMAGE":
            continue

        text = block.get("content", "").strip()
        if not text or len(text) > 40:
            continue  # Only check short lines

        text_lower = text.lower().strip()
        page = block.get("page", 0)
        y_pos = block.get("bbox", [0, 0, 0, 0])[1]  # Top y-coordinate

        line_positions.setdefault(text_lower, set()).add(page)
        position_buckets.setdefault(text_lower, []).append(y_pos)

    total_pages = len(page_set) if page_set else 1
    noise_patterns = set()

    for text_lower, pages in line_positions.items():
        # If this short text appears on > 40% of pages, it's likely noise
        if len(pages) >= max(2, total_pages * 0.4):
            noise_patterns.add(text_lower)
            continue

    # ─── Page number detection ───
    # Pure numbers or "Page X" patterns
    page_number_regex = re.compile(r'^\s*\d{1,4}\s*$')
    page_word_regex = re.compile(r'^(page|p\.?)\s*\d+', re.I)

    for block in blocks:
        if block["type"] == "IMAGE":
            continue
        text = block.get("content", "").strip()
        if page_number_regex.match(text) or page_word_regex.match(text):
            # Check if it's at the top or bottom 12% of the page
            bbox = block.get("bbox", [0, 0, 0, 842])
            page_height = 842  # Approximate A4
            y_top = bbox[1]
            y_bottom = bbox[3]
            if y_top < page_height * 0.12 or y_bottom > page_height * 0.88:
                noise_patterns.add(text.lower().strip())

    # ─── Copyright/reprint detection ───
    copyright_regex = re.compile(
        r'(reprint|©|copyright|all rights reserved|printed in)', re.I
    )
    for block in blocks:
        if block["type"] == "IMAGE":
            continue
        text = block.get("content", "").strip()
        if len(text) < 50 and copyright_regex.search(text):
            noise_patterns.add(text.lower().strip())

    return noise_patterns


def filter_noise(blocks, noise_patterns=None):
    """
    Remove noise blocks and mark FOOTNOTE blocks for exclusion.
    
    Args:
        blocks: list of content block dicts
        noise_patterns: optional pre-computed noise patterns. If None, will detect.
    
    Returns:
        tuple: (filtered_blocks, removed_count, noise_patterns)
    """
    if noise_patterns is None:
        noise_patterns = detect_noise_patterns(blocks)

    filtered = []
    removed_count = 0

    for block in blocks:
        text = block.get("content", "").strip().lower()

        # Remove if matches a noise pattern
        if text in noise_patterns:
            removed_count += 1
            continue

        # Remove FOOTNOTE type blocks (already detected by Phase 1)
        if block.get("type") == "FOOTNOTE":
            removed_count += 1
            continue

        filtered.append(block)

    # Re-sequence the remaining blocks
    for i, block in enumerate(filtered):
        block["sequence_id"] = i

    return filtered, removed_count, noise_patterns


def get_noise_report(noise_patterns):
    """Generate a human-readable report of detected noise patterns."""
    lines = [f"  Detected {len(noise_patterns)} noise pattern(s):"]
    for p in sorted(noise_patterns):
        lines.append(f"    ✗ \"{p}\"")
    return "\n".join(lines)
