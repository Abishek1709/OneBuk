import json
from engine.llm_engine import llm_engine

CONCEPT_KEYWORDS = {
    "electric_bulb":    ["bulb", "light", "glow", "lamp", "filament"],
    "electric_current": ["current", "flow", "charge", "electrons", "ampere"],
    "electric_circuit": ["circuit", "loop", "path", "closed", "complete"],
    "conductor":        ["wire", "copper", "metal", "conductor", "conducts"],
    "closed_path":      ["closed", "complete", "unbroken", "loop", "path"],
}

MISCONCEPTION_PATTERNS = {
    "electricity_stored_in_bulb": ["stored in bulb", "bulb holds", "bulb contains"],
    "current_consumed":           ["current is used up", "battery runs out of current"],
    "wire_creates_current":       ["wire makes electricity", "wire generates"],
}

def rule_interpret(answer: str) -> dict:
    answer_lower = answer.lower()
    keywords_found = []
    best_concept = None
    best_score = 0

    for concept, keywords in CONCEPT_KEYWORDS.items():
        hits = [k for k in keywords if k in answer_lower]
        if not keywords: continue
        score = len(hits) / len(keywords)
        if score > best_score:
            best_score = score
            best_concept = concept
            keywords_found = hits

    misconception_tag = None
    for tag, patterns in MISCONCEPTION_PATTERNS.items():
        if any(p in answer_lower for p in patterns):
            misconception_tag = tag
            break

    return {
        "concept":          best_concept,
        "confidence":       round(best_score, 2),
        "keywords":         keywords_found,
        "misconception_tag":misconception_tag,
        "source_anchor":    answer[:80]
    }

def llm_interpret(answer: str, chapter_concepts: list) -> dict:
    prompt = f"""
You are an educational NLP engine for a physics tutoring system.
A student answered a question. Classify the answer.

Student answer: "{answer}"
Available concepts in this chapter: {chapter_concepts}

Return ONLY valid JSON matching this exact schema:
{{
  "type": "correct|partial|misconception|guess",
  "concept": "<concept from the list above>",
  "confidence": <float 0.0-1.0>,
  "keywords": ["<word>"],
  "misconception_tag": "<tag or null>",
  "source_anchor": "<key phrase from student answer>"
}}
"""
    try:
        raw = llm_engine.generate_text(prompt, temperature=0.1, max_tokens=200)
        start = raw.find('{')
        end = raw.rfind('}') + 1
        if start != -1 and end != 0:
            return json.loads(raw[start:end])
    except Exception as e:
        print(f"[INTERPRETER] LLM Error: {e}")
        
    return {
        "type": "guess",
        "concept": chapter_concepts[0] if chapter_concepts else "unknown",
        "confidence": 0.1,
        "keywords": [],
        "misconception_tag": None,
        "source_anchor": answer[:80]
    }

def interpret_answer(answer: str, chapter_concepts: list) -> dict:
    result = rule_interpret(answer)
    
    # If confidence is low or we have a potential misconception, let the LLM verify
    if result["confidence"] < 0.5 or result["misconception_tag"]:
        llm_result = llm_interpret(answer, chapter_concepts)
        # Merge results or prefer LLM if it's confident
        if llm_result.get("confidence", 0) > result["confidence"]:
            result.update(llm_result)
    
    # Map confidence/tag to types
    if result.get("misconception_tag"):
        result["type"] = "misconception"
    elif result["confidence"] >= 0.75:
        result["type"] = "correct"
    elif result["confidence"] >= 0.4:
        result["type"] = "partial"
    else:
        result["type"] = "guess"
        
    return result
