import json
import time

class LearnerNarrative:
    """
    A natural-language document representing the tutor's evolving
    understanding of the student. Updated by the LLM each turn.
    """
    def __init__(self, session_id: str, topics: list = None, initial_text: str = ""):
        self.session_id = session_id
        self.text = initial_text  # The narrative itself — plain prose
        self.topics = topics or []
        self.turn_count = 0
        self.recent_exchanges = []  # Last 3 (student, tutor) pairs
        self.last_updated = time.time()

    def update(self, new_narrative_text: str):
        """Replace the narrative with the LLM's updated version."""
        self.text = new_narrative_text
        self.turn_count += 1
        self.last_updated = time.time()

    def add_exchange(self, student_input: str, tutor_response: str):
        """Track recent exchanges for conversational context."""
        self.recent_exchanges.append({
            "student": student_input,
            "tutor": tutor_response,
            "timestamp": time.time()
        })
        # Keep only the last 3 exchanges to avoid context bloat
        if len(self.recent_exchanges) > 3:
            self.recent_exchanges.pop(0)

    def get_exchange_context(self) -> str:
        """Format recent exchanges for prompt injection."""
        lines = []
        for ex in self.recent_exchanges:
            lines.append(f"Student: {ex['student']}")
            lines.append(f"Tutor: {ex['tutor']}")
        return "\n".join(lines) if lines else "(first exchange)"

    def to_dict(self) -> dict:
        """Serialize for storage."""
        return {
            "session_id": self.session_id,
            "text": self.text,
            "topics": self.topics,
            "turn_count": self.turn_count,
            "recent_exchanges": self.recent_exchanges,
            "last_updated": self.last_updated
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'LearnerNarrative':
        """Deserialize from storage."""
        narrative = cls(
            session_id=data.get("session_id", "unknown"),
            topics=data.get("topics", []),
            initial_text=data.get("text", "")
        )
        narrative.turn_count = data.get("turn_count", 0)
        narrative.recent_exchanges = data.get("recent_exchanges", [])
        narrative.last_updated = data.get("last_updated", time.time())
        return narrative
