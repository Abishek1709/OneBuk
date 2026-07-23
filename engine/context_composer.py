from engine.rag_context_manager import rag_context_manager

class ContextComposer:
    """
    Assembles prompt context from the learner narrative,
    RAG content, and conversation state for the LLM to reason over.
    """
    
    def compose_interpret_context(self, current_narrative: str, student_input: str, last_tutor_msg: str) -> str:
        """
        Build the prompt for the interpretation act.
        The LLM reflects on the current narrative and the new exchange to update the narrative.
        """
        prompt = f"""You are an experienced tutor reflecting on what you just learned about your student.

Here is what you understood about them before this exchange:
---
{current_narrative if current_narrative else "(No previous narrative. This is the beginning of the session.)"}
---

They just said: "{student_input}"
In response to your previous: "{last_tutor_msg}"

Update your understanding of this student. Write a revised account (150-250 words) of:
- What they currently understand and how you know
- What they're confused about and what the confusion looks like
- What's been tried so far and whether it helped
- What you think they need next and why

Be honest about what you genuinely infer vs. what you're guessing.
Write as a tutor's internal notes, not as a report.
"""
        return prompt

    def compose_tutor_context(self, updated_narrative: str, student_input: str, rag_context: str, session_context: str) -> str:
        """
        Build the prompt for the tutoring act.
        The LLM reads the narrative and RAG context and responds as a tutor.
        """
        prompt = f"""You are a tutor working one-on-one with a student.
Session context: {session_context}

Here is your understanding of this student right now:
---
{updated_narrative}
---

Relevant textbook content:
---
{rag_context}
---

The student just said: "{student_input}"

Respond as their tutor. Your response should do whatever most helps this
student progress right now — that might be explaining something, asking a
question, offering a different perspective, giving an example, simplifying,
challenging, or something else entirely.

Do not ask a question unless you genuinely need information or want to
provoke specific thinking. If the student needs explanation, explain.
If they need support, support. If they need challenge, challenge.

Let your understanding of THIS student drive what you do.
Keep it under 60 words. Be direct and warm.
"""
        return prompt

    def get_relevant_rag(self, node_ids: list) -> str:
        """
        Retrieve textbook content semantically relevant to
        the current focus of the conversation using existing RAG manager.
        """
        if not node_ids:
            return ""
            
        # We use the chapter overview approach from the existing rag_context_manager
        # to pull context relevant to the active nodes.
        try:
            return rag_context_manager.get_chapter_overview(node_ids)
        except Exception as e:
            print(f"[ContextComposer] Error fetching RAG context: {e}")
            return ""

# Singleton instance
context_composer = ContextComposer()
