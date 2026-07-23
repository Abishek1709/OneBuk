class SessionMemory:
    def __init__(self, session_id: str, topic: str):
        self.session_id = session_id
        self.topic = topic
        self.interaction_history = []   # list of {question, answer, type, concept, misconception_tag}
        self.asked_questions = []       # ordered list of exact question strings
        self.bkt_scores = {}            # {concept_id: score}
        self.derived_state = {}         # structured state summary
        self.learner_narrative = None   # dict representation of LearnerNarrative

    def record_exchange(self, question: str, answer: str, interpretation: dict = None):
        if interpretation is None:
            interpretation = {}
        self.asked_questions.append(question)
        self.interaction_history.append({
            "question":        question,
            "answer":          answer,
            "type":            interpretation.get("type"),
            "concept":         interpretation.get("concept"),
            "misconception_tag":interpretation.get("misconception_tag"),
        })

    def update_bkt(self, concept: str, score: float):
        self.bkt_scores[concept] = round(score, 3)

    def to_context_string(self) -> str:
        """Returns a formatted string of session context for LLM prompt injection."""
        history = "\n".join(
            [f"Q: {e['question']}\nA: {e['answer']}" for e in self.interaction_history]
        )
        return f"Topic: {self.topic}\nSession history:\n{history}\nDerived state: {self.derived_state}"

    def to_dict(self):
        """Helper to serialize state for Flask session."""
        return {
            "session_id": self.session_id,
            "topic": self.topic,
            "interaction_history": self.interaction_history,
            "asked_questions": self.asked_questions,
            "bkt_scores": self.bkt_scores,
            "derived_state": self.derived_state,
            "learner_narrative": self.learner_narrative
        }

    @staticmethod
    def from_dict(d):
        """Helper to deserialize state from Flask session."""
        if not d: return None
        sm = SessionMemory(d.get("session_id", "unknown"), d.get("topic", "General"))
        sm.interaction_history = d.get("interaction_history", [])
        sm.asked_questions = d.get("asked_questions", [])
        sm.bkt_scores = d.get("bkt_scores", {})
        sm.derived_state = d.get("derived_state", {})
        sm.learner_narrative = d.get("learner_narrative", None)
        return sm

