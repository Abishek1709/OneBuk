"""
Book Memory System — Phase 3: Pedagogical Chunker
──────────────────────────────────────────────────
Semantically groups blocks into contextually aware chunks. 
Preserves atomic units like Solved Examples and Activities.
Attaches metadata envelopes and neighbor context to every chunk.
"""

def generate_chunks(blocks, cached_id="doc"):
    """
    Transform sequential, filtered blocks into pedagogical chunks.
    
    Returns:
        List of chunk dictionaries.
    """
    chunks = []
    chunk_counter = 0

    # Step 1: Group adjacent blocks logically by type and breadcrumb
    groups = []
    current_group = []
    
    for block in blocks:
        if block["type"] == "HEADING":
            continue  # Headings are preserved in the breadcrumb, we skip them as content
            
        if not current_group:
            current_group.append(block)
            continue
            
        last_block = current_group[-1]
        
        # Determine if we should split the group
        should_split = False
        
        # Rule: Type change (e.g. from THEORY to SOLVED_EXAMPLE)
        if block["type"] != last_block["type"]:
            should_split = True
            
        # Rule: Breadcrumb change (Navigating to a new section)
        if block["breadcrumb"] != last_block["breadcrumb"]:
            should_split = True
            
        # Rule: Images are always standalone
        if block["type"] == "IMAGE" or last_block["type"] == "IMAGE":
            should_split = True

        if should_split:
            groups.append(current_group)
            current_group = [block]
        else:
            current_group.append(block)
            
    if current_group:
        groups.append(current_group)

    # Step 2: Process groups into chunks
    for group in groups:
        if not group:
            continue
            
        base_type = group[0]["type"]
        breadcrumb = group[0].get("breadcrumb", "Document")
        
        # Collect all references from the blocks in this group
        group_refs = []
        for b in group:
            for ref in b.get("references_out", []):
                # Ensure no duplicates
                if not any(r['type'] == ref['type'] and r['id'] == ref['id'] for r in group_refs):
                    group_refs.append(ref)
                    
        # ─── IMAGE CHUNKS ───
        if base_type == "IMAGE":
            block = group[0]
            content = f"[IMAGE] Caption: {block.get('caption', 'None')}"
            if block.get("context_before"):
                content = f"Context before: {block['context_before']}\n" + content
            if block.get("context_after"):
                content += f"\nContext after: {block['context_after']}"
                
            chunk_counter += 1
            chunks.append({
                "chunk_id": f"{cached_id}_chunk_{chunk_counter}",
                "content": content,
                "block_type": "IMAGE_PLACEHOLDER",
                "chunk_layer": 3,
                "envelope": {
                    "breadcrumb": breadcrumb,
                    "page_start": block.get("page"),
                    "page_end": block.get("page")
                },
                "references": group_refs,
                "source_blocks": [block["sequence_id"]]
            })
            continue

        # ─── TEXT ATOMIC CHUNKS (Never split) ───
        atomic_types = {"SOLVED_EXAMPLE", "ACTIVITY", "EXERCISE_QUESTIONS", "SUMMARY", "TABLE", "FORMULA_BLOCK"}
        
        if base_type in atomic_types:
            merged_content = "\n".join([b.get("content", "").strip() for b in group if b.get("content")])
            seq_ids = [b["sequence_id"] for b in group]
            page_start = group[0].get("page")
            page_end = group[-1].get("page")
            
            # Sub-rule: if the atomic chunk is bizarrely huge (>3000 chars), we still chunk it but warn.
            # But standard textbook examples are 500-1500 chars. We keep them intact.
            if merged_content.strip():
                chunk_counter += 1
                chunks.append({
                    "chunk_id": f"{cached_id}_chunk_{chunk_counter}",
                    "content": merged_content,
                    "block_type": base_type,
                    "chunk_layer": 3,
                    "envelope": {
                        "breadcrumb": breadcrumb,
                        "page_start": page_start,
                        "page_end": page_end
                    },
                    "references": group_refs,
                    "source_blocks": seq_ids
                })
            continue

        # ─── THEORY PARAGRAPHS (Split sensibly) ───
        if base_type == "THEORY" or base_type == "FIGURE_CAPTION":
            merged_content = "\n".join([b.get("content", "").strip() for b in group if b.get("content")])
            seq_ids = [b["sequence_id"] for b in group]
            page_start = group[0].get("page")
            page_end = group[-1].get("page")
            
            # If length < 1200 chars, it's one chunk
            if len(merged_content) < 1200:
                if merged_content.strip():
                    chunk_counter += 1
                    chunks.append({
                        "chunk_id": f"{cached_id}_chunk_{chunk_counter}",
                        "content": merged_content,
                        "block_type": base_type,
                        "chunk_layer": 3,
                        "envelope": {
                            "breadcrumb": breadcrumb,
                            "page_start": page_start,
                            "page_end": page_end
                        },
                        "references": group_refs,
                        "source_blocks": seq_ids
                    })
            else:
                # Split theory into paragraphs to adhere to vector limit size nicely
                paragraphs = [p.strip() for p in merged_content.split('\n\n') if p.strip()]
                if len(paragraphs) == 1:
                    paragraphs = [p.strip() for p in merged_content.split('\n') if len(p.strip()) > 50]
                
                # Further group short paragraphs so we don't have 50-char chunks
                sub_chunks = []
                current_sub = ""
                for p in paragraphs:
                    if len(current_sub) + len(p) < 900:
                        current_sub += "\n\n" + p if current_sub else p
                    else:
                        sub_chunks.append(current_sub)
                        current_sub = p
                if current_sub:
                    sub_chunks.append(current_sub)
                    
                for sc in sub_chunks:
                    chunk_counter += 1
                    chunks.append({
                        "chunk_id": f"{cached_id}_chunk_{chunk_counter}",
                        "content": sc,
                        "block_type": base_type,
                        "chunk_layer": 3,
                        "envelope": {
                            "breadcrumb": breadcrumb,
                            "page_start": page_start, # Approximate
                            "page_end": page_end
                        },
                        "references": group_refs, # Technically references might belong to one specific subchunk, but group level is fine for now
                        "source_blocks": seq_ids
                    })

    # Step 3: Imbue chunks with neighbor info and derive topic name
    for i, chunk in enumerate(chunks):
        neighbors = {}
        if i > 0:
            prev_chunk = chunks[i-1]
            neighbors["prev_id"] = prev_chunk["chunk_id"]
            neighbors["prev_type"] = prev_chunk["block_type"]
            # Just a small peek into the previous chunk
            neighbors["prev_content_peek"] = prev_chunk["content"][:80] + "..."
            
        if i < len(chunks) - 1:
            next_chunk = chunks[i+1]
            neighbors["next_id"] = next_chunk["chunk_id"]
            neighbors["next_type"] = next_chunk["block_type"]
            neighbors["next_content_peek"] = next_chunk["content"][:80] + "..."
            
        # Add FORMULA neighbor boost:
        # If the next chunk is a formula, the current theory chunk gets huge context value
        
        chunk["neighbors"] = neighbors
        
        # Derive topic name
        chunk["topic_name"] = _derive_topic_name(
            chunk["envelope"].get("breadcrumb", ""), 
            chunk["content"], 
            chunk["block_type"]
        )

    # Step 4: Deduplicate topic names
    _deduplicate_topic_names(chunks)

    return chunks

def _derive_topic_name(breadcrumb, content, block_type):
    import re
    # 1. Try to use the last segment of the breadcrumb
    if breadcrumb and breadcrumb != "Document":
        parts = breadcrumb.split(" > ")
        if parts:
            return parts[-1].strip()
            
    # 2. Fallback to first sentence of content
    text = content.replace('\n', ' ').strip()
    if text.startswith("[IMAGE]"):
        return f"Image: {block_type}"
        
    match = re.split(r'(?<=[.!?])\s+', text)
    first_sentence = match[0] if match else text
    
    if len(first_sentence) > 60:
        # Truncate at word boundary
        truncated = first_sentence[:60]
        last_space = truncated.rfind(' ')
        if last_space > 0:
            first_sentence = truncated[:last_space] + "..."
        else:
            first_sentence = truncated + "..."
            
    return first_sentence if first_sentence else f"Topic ({block_type})"

def _deduplicate_topic_names(chunks):
    seen_names = {}
    for chunk in chunks:
        name = chunk["topic_name"]
        if name in seen_names:
            seen_names[name] += 1
            # Append a block_type or number to make it unique
            chunk["topic_name"] = f"{name} ({chunk['block_type'].capitalize()})"
            # If still collision (e.g. two THEORY blocks), add number
            if chunk["topic_name"] in seen_names:
                seen_names[chunk["topic_name"]] += 1
                chunk["topic_name"] = f"{name} ({chunk['block_type'].capitalize()} {seen_names[chunk['topic_name']]})"
            else:
                seen_names[chunk["topic_name"]] = 1
        else:
            seen_names[name] = 1


def get_chunker_report(chunks):
    """Generate a clean summary report of chunks."""
    type_counts = {}
    for c in chunks:
        type_counts[c["block_type"]] = type_counts.get(c["block_type"], 0) + 1
        
    lines = [
        f"  Total pedagogical chunks generated: {len(chunks)}",
        f"  Chunk Types:"
    ]
    for k, v in sorted(type_counts.items(), key=lambda x: -x[1]):
        lines.append(f"    {k:18s}: {v}")
        
    return "\n".join(lines)
