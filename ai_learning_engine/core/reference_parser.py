"""
Book Memory System — Phase 2.2: Reference Parser
─────────────────────────────────────────────────
Extracts internal cross-references from text blocks and creates a
bidirectional reference graph.

Detects patterns like:
  "from Eq. (11.5)", "as shown in Fig. 11.2", "In Activity 11.4",
  "see Table 11.2", "Example 11.3", "Section 11.6"
"""

import re


# ─── REFERENCE PATTERNS ───
# Each tuple: (compiled_regex, reference_type)

REFERENCE_PATTERNS = [
    (re.compile(r'Eq(?:uation)?\.?\s*\(?(\d+[\.\d]*)\)?', re.I),     'equation'),
    (re.compile(r'Fig(?:ure)?\.?\s*(\d+[\.\d]*)', re.I),              'figure'),
    (re.compile(r'Table\s+(\d+[\.\d]*)', re.I),                       'table'),
    (re.compile(r'Example\s+(\d+[\.\d]*)', re.I),                     'example'),
    (re.compile(r'Activity\s+(\d+[\.\d]*)', re.I),                    'activity'),
    (re.compile(r'Section\s+(\d+[\.\d]*)', re.I),                     'section'),
    (re.compile(r'Chapter\s+(\d+)', re.I),                            'chapter'),
]


def extract_references_from_block(text):
    """
    Extract all cross-references from a single text block.
    
    Returns:
        list of dicts: [{"type": "equation", "id": "11.5", "match_text": "Eq. (11.5)"}]
    """
    refs = []
    seen = set()  # Avoid duplicate refs in same block
    
    for pattern, ref_type in REFERENCE_PATTERNS:
        for match in pattern.finditer(text):
            ref_id = match.group(1)
            dedup_key = (ref_type, ref_id)
            if dedup_key in seen:
                continue
            seen.add(dedup_key)
            
            refs.append({
                "type": ref_type,
                "id": ref_id,
                "match_text": match.group(0)
            })
    
    return refs


def build_reference_graph(blocks):
    """
    Scan all blocks and build a bidirectional reference graph.
    
    Returns:
        dict with:
          "outgoing": {seq_id → [refs this block makes]}
          "incoming": {ref_key → [seq_ids that reference it]}
          "targets":  {ref_key → seq_id of the block that IS this ref}
    """
    outgoing = {}  # seq_id → list of ref dicts
    incoming = {}  # "equation:11.5" → [seq_ids that reference it]
    targets = {}   # "equation:11.5" → seq_id of the defining block
    
    # ─── Pass 1: Find all references in each block ───
    for block in blocks:
        if block["type"] == "IMAGE":
            continue
        
        seq_id = block["sequence_id"]
        text = block.get("content", "")
        refs = extract_references_from_block(text)
        
        if refs:
            outgoing[seq_id] = refs
            for ref in refs:
                ref_key = f"{ref['type']}:{ref['id']}"
                incoming.setdefault(ref_key, []).append(seq_id)
    
    # ─── Pass 2: Identify which blocks ARE the targets ───
    # A block "IS" an equation if it's a FORMULA_BLOCK containing the equation number
    # A block "IS" an example if it's a SOLVED_EXAMPLE heading with that number
    # A block "IS" a figure if it's a FIGURE_CAPTION with that number
    
    equation_pattern = re.compile(r'\((\d+[\.\d]*)\)')
    
    for block in blocks:
        seq_id = block["sequence_id"]
        text = block.get("content", "")
        btype = block.get("type", "")
        
        # Equation targets
        if btype == "FORMULA_BLOCK":
            for m in equation_pattern.finditer(text):
                eq_id = m.group(1)
                targets[f"equation:{eq_id}"] = seq_id
        
        # Example targets
        if btype == "HEADING" and block.get("heading_subtype") == "SOLVED_EXAMPLE":
            m = re.search(r'Example\s+(\d+[\.\d]*)', text, re.I)
            if m:
                targets[f"example:{m.group(1)}"] = seq_id
        
        # Activity targets
        if btype == "HEADING" and block.get("heading_subtype") == "ACTIVITY":
            m = re.search(r'Activity\s+(\d+[\.\d]*)', text, re.I)
            if m:
                targets[f"activity:{m.group(1)}"] = seq_id
        
        # Figure targets
        if btype == "FIGURE_CAPTION":
            m = re.search(r'(?:Figure|Fig\.?|Table)\s+(\d+[\.\d]*)', text, re.I)
            if m:
                ref_type = "table" if "table" in text.lower()[:10] else "figure"
                targets[f"{ref_type}:{m.group(1)}"] = seq_id
        
        # Section targets
        if btype == "HEADING" and block.get("heading_subtype") in ("SECTION", "SUBSECTION"):
            m = re.search(r'(\d+\.\d+(?:\.\d+)?)', text)
            if m:
                targets[f"section:{m.group(1)}"] = seq_id
    
    return {
        "outgoing": outgoing,
        "incoming": incoming,
        "targets": targets
    }


def enrich_blocks_with_references(blocks, ref_graph):
    """
    Add reference metadata to each block in-place.
    
    Each block gets:
      "references_out": list of refs this block makes
      "referenced_by": list of seq_ids that point to this block
    """
    outgoing = ref_graph["outgoing"]
    incoming = ref_graph["incoming"]
    targets = ref_graph["targets"]
    
    # Build reverse lookup: target_seq_id → list of ref_keys
    target_reverse = {}
    for ref_key, seq_id in targets.items():
        target_reverse.setdefault(seq_id, []).append(ref_key)
    
    for block in blocks:
        seq_id = block["sequence_id"]
        
        # Outgoing references
        block["references_out"] = outgoing.get(seq_id, [])
        
        # Resolve outgoing refs to target seq_ids
        resolved_refs = []
        for ref in block.get("references_out", []):
            ref_key = f"{ref['type']}:{ref['id']}"
            target_seq = targets.get(ref_key)
            if target_seq is not None:
                ref["target_seq_id"] = target_seq
                resolved_refs.append(ref)
            else:
                ref["target_seq_id"] = None
                resolved_refs.append(ref)
        block["references_out"] = resolved_refs
        
        # Who references THIS block?
        ref_keys = target_reverse.get(seq_id, [])
        referencing_seqs = set()
        for ref_key in ref_keys:
            for src_seq in incoming.get(ref_key, []):
                if src_seq != seq_id:
                    referencing_seqs.add(src_seq)
        block["referenced_by"] = sorted(referencing_seqs)


def get_reference_report(ref_graph):
    """Generate a human-readable report of detected references."""
    outgoing = ref_graph["outgoing"]
    targets = ref_graph["targets"]
    incoming = ref_graph["incoming"]
    
    total_refs = sum(len(refs) for refs in outgoing.values())
    resolved = sum(1 for refs in outgoing.values() 
                   for r in refs if f"{r['type']}:{r['id']}" in targets)
    
    lines = [
        f"  Total references found: {total_refs}",
        f"  Resolved to targets: {resolved}",
        f"  Known targets: {len(targets)}",
        f"  Reference types:"
    ]
    
    type_counts = {}
    for refs in outgoing.values():
        for r in refs:
            type_counts[r['type']] = type_counts.get(r['type'], 0) + 1
    
    for t, c in sorted(type_counts.items(), key=lambda x: -x[1]):
        lines.append(f"    {t:12s}: {c}")
    
    return "\n".join(lines)
