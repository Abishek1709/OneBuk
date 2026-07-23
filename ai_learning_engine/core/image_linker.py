"""
Book Memory System — Phase 1.3: Image Linker
─────────────────────────────────────────────
Links image blocks to their captions and surrounding context.
No vision model required — uses positional analysis and text patterns.
"""

import re


# Patterns for figure/diagram captions
CAPTION_PATTERNS = [
    re.compile(r'^(Figure|Fig\.?)\s+\d+', re.I),
    re.compile(r'^(Table)\s+\d+', re.I),
    re.compile(r'^(Diagram|Chart|Graph|Illustration)\s+\d+', re.I),
]

# Patterns for in-text references to figures
FIGURE_REF_PATTERNS = [
    re.compile(r'(?:Fig(?:ure)?\.?\s*(\d+[\.\d]*))', re.I),
    re.compile(r'(?:Table\s+(\d+[\.\d]*))', re.I),
    re.compile(r'(?:as shown in\s+(?:Fig(?:ure)?\.?\s*)?(\d+[\.\d]*))', re.I),
    re.compile(r'(?:see\s+(?:Fig(?:ure)?\.?\s*)?(\d+[\.\d]*))', re.I),
]


def is_caption(text):
    """Check if a text block is a figure/table caption."""
    text = text.strip()
    if not text or len(text) > 200:
        return False
    for pattern in CAPTION_PATTERNS:
        if pattern.match(text):
            return True
    return False


def extract_figure_id(caption_text):
    """Extract figure ID from a caption, e.g. 'Figure 11.2 ...' → '11.2'"""
    for pattern in CAPTION_PATTERNS:
        m = pattern.match(caption_text.strip())
        if m:
            # Get the full match and extract number
            num_match = re.search(r'(\d+[\.\d]*)', caption_text)
            if num_match:
                return num_match.group(1)
    return None


def find_nearest_caption(blocks, image_index):
    """
    Search neighboring blocks of an image block for a caption.
    Looks at the 2 blocks before and 2 blocks after.
    
    Args:
        blocks: list of content block dicts
        image_index: index of the IMAGE block in the list
    
    Returns:
        caption text string or None
    """
    search_range = 3  # Look 3 blocks in each direction
    
    # Search AFTER the image first (captions usually below)
    for i in range(image_index + 1, min(image_index + search_range + 1, len(blocks))):
        if blocks[i]["type"] == "IMAGE":
            break  # Hit another image, stop
        text = blocks[i].get("content", "").strip()
        if is_caption(text):
            return text
    
    # Search BEFORE the image (some books put captions above)
    for i in range(image_index - 1, max(image_index - search_range - 1, -1), -1):
        if blocks[i]["type"] == "IMAGE":
            break
        text = blocks[i].get("content", "").strip()
        if is_caption(text):
            return text
    
    return None


def harvest_context(blocks, image_index, window=2):
    """
    Collect the text blocks surrounding an image to form its context.
    
    Args:
        blocks: list of content block dicts
        image_index: index of the IMAGE block
        window: number of blocks to collect on each side
    
    Returns:
        dict with context_before and context_after strings
    """
    context_before = []
    context_after = []
    
    # Collect text blocks BEFORE
    for i in range(image_index - 1, max(image_index - window - 1, -1), -1):
        if blocks[i]["type"] != "IMAGE":
            text = blocks[i].get("content", "").strip()
            if text and len(text) > 10:
                context_before.insert(0, text)
    
    # Collect text blocks AFTER
    for i in range(image_index + 1, min(image_index + window + 1, len(blocks))):
        if blocks[i]["type"] != "IMAGE":
            text = blocks[i].get("content", "").strip()
            if text and len(text) > 10:
                context_after.append(text)
    
    return {
        "context_before": " ".join(context_before)[:500],
        "context_after": " ".join(context_after)[:500]
    }


def scan_all_references(blocks):
    """
    Scan ALL text blocks for figure/table references like "as shown in Fig. 11.2".
    
    Returns:
        dict mapping figure_id → list of block sequence_ids that reference it
    """
    ref_map = {}  # figure_id → [seq_ids]
    
    for block in blocks:
        if block["type"] == "IMAGE":
            continue
        text = block.get("content", "")
        seq_id = block.get("sequence_id")
        
        for pattern in FIGURE_REF_PATTERNS:
            for match in pattern.finditer(text):
                fig_id = match.group(1)
                if fig_id:
                    ref_map.setdefault(fig_id, []).append(seq_id)
    
    return ref_map


def link_images(blocks):
    """
    Main entry point: Process all blocks, enriching IMAGE blocks with
    captions, context, and cross-references.
    
    Modifies blocks in-place and returns the reference map.
    """
    # First pass: find all figure references in text
    ref_map = scan_all_references(blocks)
    
    # Second pass: enrich each IMAGE block
    for i, block in enumerate(blocks):
        if block["type"] != "IMAGE":
            continue
        
        # Find caption
        caption = find_nearest_caption(blocks, i)
        block["caption"] = caption or "[No caption detected]"
        
        # Extract figure ID from caption
        fig_id = extract_figure_id(caption) if caption else None
        block["figure_id"] = fig_id
        
        # Harvest surrounding context
        ctx = harvest_context(blocks, i, window=2)
        block["context_before"] = ctx["context_before"]
        block["context_after"] = ctx["context_after"]
        
        # Link references
        if fig_id and fig_id in ref_map:
            block["referenced_by"] = ref_map[fig_id]
        else:
            block["referenced_by"] = []
    
    return ref_map
