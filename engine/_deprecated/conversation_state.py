import hashlib

class MCPConversationState:
    def __init__(self, session_id: str, topics: list):
        self.session_id = session_id
        self.topics = topics
        self.phase = "EXPLORE"  # EXPLORE -> PROBE -> ASSESS -> SYNTHESIZE
        self.turn_count = 0
        
        self.student_profile = {
            "goal": "",
            "level": "unknown",
            "pain_points": [],
            "style": "mixed",
            "context": ""
        }
        self.concept_scores = {}
        self.conversation_summary = ""
        self.last_3_exchanges = []
        self.active_concept = ""
        self.asked_questions_hashes = set()
        self.concepts_probed = set()

    def add_exchange(self, user_msg: str, ai_msg: str):
        self.last_3_exchanges.append({"user": user_msg, "ai": ai_msg})
        if len(self.last_3_exchanges) > 3:
            self.last_3_exchanges.pop(0)
        if user_msg: # Only increment on actual full turns
            self.turn_count += 1
        
        # Add hash
        self.asked_questions_hashes.add(hashlib.md5(ai_msg.encode('utf-8')).hexdigest())

    def has_asked(self, question: str) -> bool:
        q_hash = hashlib.md5(question.encode('utf-8')).hexdigest()
        return q_hash in self.asked_questions_hashes

    def get_history_context(self) -> str:
        history = []
        for exchange in self.last_3_exchanges:
            if exchange["user"]:
                history.append(f"Student: {exchange['user']}")
            if exchange["ai"]:
                history.append(f"AI: {exchange['ai']}")
        return "\n".join(history)

    def get_asked_questions_text(self) -> str:
        return "\n".join([ex["ai"] for ex in self.last_3_exchanges if ex["ai"]])

    def to_dict(self):
        return {
            "session_id": self.session_id,
            "topics": self.topics,
            "phase": self.phase,
            "turn_count": self.turn_count,
            "student_profile": self.student_profile,
            "concept_scores": self.concept_scores,
            "conversation_summary": self.conversation_summary,
            "last_3_exchanges": self.last_3_exchanges,
            "active_concept": self.active_concept,
            "asked_questions_hashes": list(self.asked_questions_hashes),
            "concepts_probed": list(self.concepts_probed)
        }

    @classmethod
    def from_dict(cls, data):
        state = cls(data.get("session_id", "temp"), data.get("topics", []))
        state.phase = data.get("phase", "EXPLORE")
        state.turn_count = data.get("turn_count", 0)
        state.student_profile = data.get("student_profile", state.student_profile)
        state.concept_scores = data.get("concept_scores", {})
        state.conversation_summary = data.get("conversation_summary", "")
        state.last_3_exchanges = data.get("last_3_exchanges", [])
        state.active_concept = data.get("active_concept", "")
        state.asked_questions_hashes = set(data.get("asked_questions_hashes", []))
        state.concepts_probed = set(data.get("concepts_probed", []))
        return state
