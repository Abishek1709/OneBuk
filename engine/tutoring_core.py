from engine.llm_engine import llm_engine
from engine.learner_narrative import LearnerNarrative
from engine.context_composer import context_composer
import traceback

class TutoringCore:
    """
    The per-turn tutoring loop.
    Two reasoning acts: Interpret -> Tutor.
    No phase machine. No move selection. No routing.
    """
    def __init__(self):
        self.composer = context_composer

    def process_turn(self, student_input: str, narrative: LearnerNarrative, node_ids: list, session_context: str = "discovery conversation") -> tuple[str, LearnerNarrative]:
        """
        Process a single turn of conversation.
        Updates the narrative and returns the tutor's response.
        """
        last_tutor_msg = ""
        if narrative.recent_exchanges:
            last_tutor_msg = narrative.recent_exchanges[-1]['tutor']
            
        # 1. Interpret: update the learner narrative
        interpret_ctx = self.composer.compose_interpret_context(
            current_narrative=narrative.text, 
            student_input=student_input, 
            last_tutor_msg=last_tutor_msg
        )
        
        try:
            # We use text generation, not JSON generation
            updated_narrative_text = llm_engine._generate(interpret_ctx, temperature=0.3, max_tokens=300)
            if updated_narrative_text:
                narrative.update(updated_narrative_text)
            else:
                print("[TutoringCore] Warning: Failed to generate updated narrative.")
        except Exception as e:
            print(f"[TutoringCore] Error during narrative update: {e}")
            traceback.print_exc()

        # 2. Tutor: generate the response
        rag_context = self.composer.get_relevant_rag(node_ids)
        tutor_ctx = self.composer.compose_tutor_context(
            updated_narrative=narrative.text,
            student_input=student_input,
            rag_context=rag_context,
            session_context=session_context
        )
        
        try:
            tutor_response = llm_engine._generate(tutor_ctx, temperature=0.5, max_tokens=150)
            if not tutor_response:
                tutor_response = "I'm still processing what you just said. Could you elaborate a bit more?"
        except Exception as e:
            print(f"[TutoringCore] Error during tutor generation: {e}")
            traceback.print_exc()
            tutor_response = "Could you tell me a little more about how you're thinking about this?"

        # 3. Record
        narrative.add_exchange(student_input, tutor_response)

        return tutor_response, narrative

    def check_readiness(self, narrative: LearnerNarrative) -> tuple[bool, str]:
        """
        Check if the narrative contains enough information to transition
        out of discovery into personalized learning.
        Replaces ReadinessGate.
        """
        prompt = f"""Read this tutor's understanding of the student:
---
{narrative.text}
---

Does the tutor know enough about this student to create a personalized 
learning experience? Consider: Do they know what the student wants to 
learn? What the student's current level is? What the student is 
struggling with?

Respond in the following format:
READY: YES or NO
REASONING: Write a brief synthesis (if YES) or what the tutor still needs to find out (if NO).
"""
        try:
            response = llm_engine._generate(prompt, temperature=0.2, max_tokens=150)
            if not response:
                return False, ""
                
            lines = response.strip().split('\n')
            is_ready = False
            reasoning = ""
            
            for line in lines:
                if line.startswith('READY:'):
                    is_ready = 'YES' in line.upper()
                elif line.startswith('REASONING:'):
                    reasoning = line.replace('REASONING:', '').strip()
                    
            if not reasoning and len(lines) > 0:
                reasoning = response
                
            return is_ready, reasoning
        except Exception as e:
            print(f"[TutoringCore] Error during readiness check: {e}")
            return False, ""

# Singleton instance
tutoring_core = TutoringCore()
