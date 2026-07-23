"""
Book Memory System — Phase 2.3: Table Normalizer
─────────────────────────────────────────────────
Converts table blocks into clean Markdown format.
Uses heuristics to detect column structures in raw text if PyMuPDF's table
detection isn't used directly, or parses tabular-looking text blocks.
"""

import re


def looks_tabular(text):
    """
    Check if a text block looks like a table or multi-column data.
    """
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    if len(lines) < 3:
        return False
        
    # Check for consistent spacing or tabs across multiple lines
    tab_counts = [line.count('\t') for line in lines]
    if len(tab_counts) > 2 and sum(1 for c in tab_counts if c > 0) >= len(lines) - 1:
        return True
        
    # Check for multiple spaces acting as columns
    multi_space_counts = [len(re.findall(r' {3,}', line)) for line in lines]
    if sum(1 for c in multi_space_counts if c > 0) > len(lines) * 0.6:
        return True
        
    return False


def normalize_table(text):
    """
    Basic text-to-markdown-table converter for tabular raw text.
    Assumes columns are separated by tabs or multiple spaces.
    """
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    if not lines:
        return text
        
    # Try to determine column separator (tab or 3+ spaces)
    separator = r'\t+' if '\t' in lines[0] else r' {3,}'
    
    rows = []
    max_cols = 0
    
    for line in lines:
        cols = [c.strip() for c in re.split(separator, line) if c.strip()]
        if cols:
            rows.append(cols)
            max_cols = max(max_cols, len(cols))
            
    if max_cols < 2:
        return text  # Not really a table
        
    # Build markdown
    md_lines = []
    
    # Header
    header_cols = rows[0]
    while len(header_cols) < max_cols:
        header_cols.append('')
    md_lines.append('| ' + ' | '.join(header_cols) + ' |')
    
    # Separator
    md_lines.append('|' + '|'.join(['---'] * max_cols) + '|')
    
    # Body
    for row in rows[1:]:
        while len(row) < max_cols:
            row.append('')
        md_lines.append('| ' + ' | '.join(row) + ' |')
        
    return '\n'.join(md_lines)


def normalize_list(text):
    """
    Normalize numbered or bulleted lists.
    Ensures consistent spacing and formatting.
    """
    # Simple normalization for now - ensure space after bullet/number
    text = re.sub(r'^(\d+)\.(?!\s)', r'\1. ', text, flags=re.MULTILINE)
    text = re.sub(r'^([a-z])\.(?!\s)', r'\1. ', text, flags=re.MULTILINE)
    text = re.sub(r'^(\([vi]+\))(?!\s)', r'\1 ', text, flags=re.MULTILINE)
    return text


def process_tables(blocks):
    """
    Process all blocks, turning TABLE blocks or tabular text into Markdown.
    """
    processed = 0
    for block in blocks:
        if block["type"] == "IMAGE":
            continue
            
        text = block.get("content", "")
        
        if block["type"] == "TABLE" or (block["type"] == "THEORY" and looks_tabular(text)):
            md_table = normalize_table(text)
            if md_table != text:
                block["content"] = md_table
                block["type"] = "TABLE"  # Ensure type is set if it was Theory
                block["is_markdown"] = True
                processed += 1
        else:
            # Maybe list normalization
            norm_text = normalize_list(text)
            if norm_text != text:
                block["content"] = norm_text
                
    return processed
