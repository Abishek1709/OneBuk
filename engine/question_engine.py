import re
from engine.llm_engine import llm_engine

def generate_question(
    context:        dict,
    max_attempts:   int = 3
) -> str:
    """
    Generates a Socratic question grounded in student words and validated.
    """
    for attempt in range(max_attempts):
        prompt = _build_question_prompt(context, attempt)
        try:
            raw = llm_engine.generate_text(prompt, temperature=0.7, max_tokens=150)
            question = raw.strip()

            if validate_question(question, context.get("asked_questions", [])):
                return question
        except Exception as e:
            print(f"[QUESTION GEN] Error: {e}")

    # Final fallback: intent-aware safe response
    intent = context.get("intent", "unknown")
    concept = context.get("concept", "this topic")
    
    # Sanitize technical placeholders
    if not concept or "Dynamic" in str(concept) or "Chapter" in str(concept):
        concept = "this part of the lesson"

    if intent in ["confusion", "stuck"]:
        return f"I understand {concept} can be tricky! Let's take a step back. What's the very first part of this that feels confusing to you?"
    elif intent == "meta":
        return "I'm sorry if I'm not being clear! I'm here to help you explore this topic step-by-step. Let's try looking at it from a different angle. What's one thing you've heard about it before?"

    return f"I hear you. To make sure we're on the same page about {concept}, could you describe it in your own words, however simple they might be?"


def _build_question_prompt(context: dict, attempt: int) -> str:
    rephrase_note = ""
    if attempt > 0:
        rephrase_note = """
IMPORTANT: Your previous attempt was rejected because it was too similar
to a question already asked. Use a completely different phrasing and
approach this concept from a different angle.
"""
    intent_note = ""
    intent = context.get("intent", "unknown")
    if intent == "confusion":
        intent_note = "The student is confused. Provide a small, helpful hint or anchor your question to something simpler."
    elif intent == "meta":
        intent_note = "The student is questioning your understanding or feeling frustrated. Apologize for any lack of clarity and offer to break things down more simply."
    elif context.get("needs_clarification"):
        intent_note = f"The student's input was unclear. Focus on: {context.get('clarification_question', 'asking for more detail')}."

    misconception_note = ""
    if context.get("misconception"):
        misconception_note = f"""
The student has a specific misconception: {context["misconception"]}.
Your question must gently challenge this belief without stating the
correct answer. Guide them to doubt the misconception through reasoning.
"""

    return f"""
You are a Socratic physics tutor. Generate exactly ONE question.

Context:
- Target concept:    {context["concept"]}
- Student level:     {context["student_level"]}
- Student just said: "{context["previous_answer"]}"
- SS Agent Intent:   {intent}
- Key phrase:        "{context["source_anchor"]}"
- Chapter context:   {context["chapter_context"]}
{intent_note}
{misconception_note}
{rephrase_note}
Rules:
1. Reference the student's exact words from "Key phrase" if they make a claim.
2. If the student is "stuck" or "confused", provide a small, intuitive analogy or a very simple leading question to build confidence.
3. Ask about ONLY the target concept — nothing else.
4. Do NOT include the answer or definition in the question.
5. End with exactly one question mark.
6. Use language appropriate for a {context["student_level"]} student.

Output: The question only. No preamble, no explanation.
"""

# --- Question Validation Layer ---

def validate_question(question: str, asked_questions: list) -> bool:
    """
    Returns True only if ALL checks pass.
    A False result triggers regeneration in generate_question().
    """
    return (
        _is_single_question(question)    and
        _is_not_repeated(question, asked_questions)  and
        _does_not_contain_answer(question)  and
        _is_not_empty(question)          and
        _ends_with_question_mark(question)
    )


def _is_single_question(q: str) -> bool:
    """Reject if multiple question marks — means multiple questions."""
    return q.count("?") == 1


def _is_not_repeated(q: str, asked: list) -> bool:
    """Reject if this question or a very similar one was already asked."""
    q_norm = _normalise(q)
    for prev in asked:
        if _similarity(q_norm, _normalise(prev)) > 0.75:
            return False
    return True


def _does_not_contain_answer(q: str) -> bool:
    """
    Simple heuristic: reject if the question contains definitional phrases.
    """
    answer_phrases = [
        "is defined as", "means that", "is the flow of",
        "is a closed", "requires a", "is made of",
    ]
    q_lower = q.lower()
    return not any(p in q_lower for p in answer_phrases)


def _is_not_empty(q: str) -> bool:
    return bool(q and len(q.strip()) > 10)


def _ends_with_question_mark(q: str) -> bool:
    return q.strip().endswith("?")


def _normalise(text: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", text.lower()).strip()


def _similarity(a: str, b: str) -> float:
    """Jaccard similarity on word sets."""
    sa, sb = set(a.split()), set(b.split())
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)
