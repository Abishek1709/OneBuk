"""
IAECLS — Concept Detector (LLM-Powered)
────────────────────────────────────────
Replaces spaCy noun-chunk detection with Gemma 3 1B knowledge graph extraction.
Falls back to spaCy if LLM is unavailable.
"""

import json


def detect_concepts_llm(chapters):
    """
    Use LLM to extract structured knowledge nodes from chapter text.
    
    Args:
        chapters: list of {title, pages, text} from pdf_extractor
    
    Returns:
        list of node dicts matching the knowledge graph schema
    """
    from engine.llm_engine import llm_engine

    all_nodes = []
    seen_names = set()

    for chapter in chapters:
        text = chapter["text"]
        if len(text) < 50:
            continue

        print(f"🔍 Analyzing chapter: {chapter['title']}...")

        # Chunk text if too long for context window (keep under ~2500 chars per call)
        chunks = _chunk_text(text, max_chars=2500)

        for chunk in chunks:
            nodes = llm_engine.extract_knowledge_graph(chunk)
            if nodes is None:
                continue

            for node in nodes:
                name = node.get("name", "").strip()
                if not name or name.lower() in seen_names:
                    continue

                seen_names.add(name.lower())

                # Ensure chapter context from PDF is preserved
                if not node.get("chapter"):
                    node["chapter"] = chapter["title"]

                all_nodes.append(node)

    print(f"✅ LLM extracted {len(all_nodes)} unique concepts")
    return all_nodes


def detect_concepts_fallback(text):
    """
    Fallback: spaCy noun-chunk detection (original logic).
    Used when LLM is not available.
    """
    try:
        import spacy
        nlp = spacy.load("en_core_web_sm")
    except Exception:
        print("⚠️  Neither LLM nor spaCy available for concept detection")
        return []

    STOP_WORDS = {
        "the", "a", "an", "this", "that", "these", "those",
        "system", "thing", "process", "example", "type",
        "part", "case", "way", "form", "method"
    }

    doc = nlp(text[:50000])  # Limit for memory
    concepts = []

    for chunk in doc.noun_chunks:
        concept = chunk.text.lower().strip()
        if len(concept) < 3:
            continue
        if concept in STOP_WORDS:
            continue
        if concept.startswith(("the ", "a ", "an ")):
            continue
        if len(concept.split()) > 4:
            continue
        concepts.append(concept)

    unique = list(set(concepts))

    # Convert to node format for compatibility
    nodes = []
    for i, concept in enumerate(unique):
        nodes.append({
            "name": concept.title(),
            "definition": f"A concept related to {concept}.",
            "difficulty": 2,
            "prerequisites": [],
            "formula": "",
            "misconception": "",
            "subject": "General",
            "chapter": "Auto-Detected"
        })

    return nodes


def detect_concepts(text_or_chapters):
    """
    Main entry point. Attempts LLM first, falls back to spaCy.
    
    Args:
        text_or_chapters: either a string (legacy) or list of chapter dicts
    """
    from engine.llm_engine import llm_engine

    # If chapters list provided and LLM available, use LLM
    if isinstance(text_or_chapters, list) and llm_engine.is_available():
        result = detect_concepts_llm(text_or_chapters)
        if result:
            return result

    # Fallback to spaCy
    if isinstance(text_or_chapters, list):
        # Combine chapter texts
        text = "\n".join(ch["text"] for ch in text_or_chapters)
    else:
        text = text_or_chapters

    return detect_concepts_fallback(text)


def _chunk_text(text, max_chars=2500):
    """Split text into chunks, trying to break at paragraph boundaries."""
    if len(text) <= max_chars:
        return [text]

    chunks = []
    paragraphs = text.split('\n')
    current_chunk = ""

    for para in paragraphs:
        if len(current_chunk) + len(para) + 1 > max_chars:
            if current_chunk.strip():
                chunks.append(current_chunk.strip())
            current_chunk = para
        else:
            current_chunk += "\n" + para

    if current_chunk.strip():
        chunks.append(current_chunk.strip())

    return chunks