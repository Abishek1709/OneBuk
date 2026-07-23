from .storage_manager import StorageManager

class StudentCognitiveModel:
    """
    Maintains a continuously evolving cognitive profile for each student,
    estimating clarity, confidence, learning velocity, and preferred learning styles.
    """
    def __init__(self, filepath="student_profiles.json"):
        self.storage = StorageManager(filepath)
        self.profiles = self.storage.load()

    def _ensure_profile(self, student_id: str):
        """Creates an empty profile structure if one doesn't exist."""
        if student_id not in self.profiles:
            self.profiles[student_id] = {
                "overall_learning_velocity": "medium",  # fast, medium, slow, fluctuating
                "velocity_score": 0.5, # 0.0=slow, 1.0=fast
                "preferred_style": {
                    "analytical": 0.5,
                    "intuitive": 0.5,
                    "reactive": 0.5
                },
                "strategy_success_profile": {
                    "RETEACH_DEEPLY": 0.5,
                    "ANALOGY": 0.5,
                    "PROGRESSIVE_HINT_CHAIN": 0.5,
                    "CONCEPT_REINFORCEMENT_LOOP": 0.5,
                    "CONTRASTIVE_LEARNING_MODE": 0.5,
                    "TARGETED_EXPLANATION": 0.5
                },
                "concepts": {}
            }

    def _ensure_concept(self, student_id: str, concept: str):
        """Creates an empty concept state within a student's profile."""
        self._ensure_profile(student_id)
        if concept not in self.profiles[student_id]["concepts"]:
            self.profiles[student_id]["concepts"][concept] = {
                "clarity_score": 0.0, # 0.0 (confused) to 1.0 (mastered)
                "retention_strength": 0.0,
                "confusion_matrix": {} # maps confused_concept -> score
            }

    def get_profile(self, student_id: str) -> dict:
        """Retrieves raw cognitive JSON for decision masking."""
        self._ensure_profile(student_id)
        return self.profiles[student_id]

    def estimate_confidence(self, student_answer: str, response_time: float) -> str:
        """
        Determines the student's psychological confidence based on mechanical markers.
        Used by the Feedback Loop engine to evaluate next actions.
        """
        word_count = len(student_answer.split())
        
        # Example logic heuristics for an offline parser:
        if response_time is not None:
            if response_time < 5.0 and word_count < 10:
                return "high"
            if response_time > 30.0:
                return "low"
            
        # Fallback linguistic flags mapping
        if any(w in student_answer.lower() for w in ["maybe", "i think", "probably", "not sure", "guess"]):
            return "low"
        if "obviously" in student_answer.lower() or "clearly" in student_answer.lower():
            return "high"
            
        return "medium"

    def update_concept_clarity(self, student_id: str, concept: str, delta: float):
        """EMA update rule for concept clarity."""
        self._ensure_concept(student_id, concept)
        old_score = self.profiles[student_id]["concepts"][concept]["clarity_score"]
        
        # EMA weighting logic: 80% history, 20% new signal
        new_score = old_score * 0.8 + delta * 0.2
        # Bound it
        new_score = max(0.0, min(1.0, new_score))
        
        self.profiles[student_id]["concepts"][concept]["clarity_score"] = new_score
        self.storage.save(self.profiles)

    def update_confusion(self, student_id: str, base_concept: str, confused_with: str, delta: float):
        """Increases or decreases the recorded connection between two confused concepts."""
        self._ensure_concept(student_id, base_concept)
        c_matrix = self.profiles[student_id]["concepts"][base_concept]["confusion_matrix"]
        
        if confused_with not in c_matrix:
            c_matrix[confused_with] = 0.0
            
        old_score = c_matrix[confused_with]
        new_score = old_score * 0.8 + delta * 0.2
        c_matrix[confused_with] = max(0.0, min(1.0, new_score))
        
        self.storage.save(self.profiles)

    def update_velocity(self, student_id: str, is_fast_improvement: bool):
        """Updates the global learning velocity tracking string."""
        self._ensure_profile(student_id)
        old_vel = self.profiles[student_id]["velocity_score"]
        signal = 1.0 if is_fast_improvement else 0.0
        
        new_vel = old_vel * 0.8 + signal * 0.2
        self.profiles[student_id]["velocity_score"] = new_vel
        
        if new_vel > 0.7:
             self.profiles[student_id]["overall_learning_velocity"] = "fast"
        elif new_vel < 0.3:
             self.profiles[student_id]["overall_learning_velocity"] = "slow"
        else:
             self.profiles[student_id]["overall_learning_velocity"] = "medium"
             
        self.storage.save(self.profiles)

    def update_strategy_effectiveness(self, student_id: str, strategy: str, success: float):
        """EMA Update for learning the best teaching style per student."""
        self._ensure_profile(student_id)
        if "strategy_success_profile" not in self.profiles[student_id]:
           self.profiles[student_id]["strategy_success_profile"] = {
                 "RETEACH_DEEPLY": 0.5, "ANALOGY": 0.5, 
                 "PROGRESSIVE_HINT_CHAIN": 0.5, "CONCEPT_REINFORCEMENT_LOOP": 0.5,
                 "CONTRASTIVE_LEARNING_MODE": 0.5, "TARGETED_EXPLANATION": 0.5
           }
           
        prof = self.profiles[student_id]["strategy_success_profile"]
        if strategy not in prof:
            prof[strategy] = 0.5
            
        old_score = prof[strategy]
        # EMA weighting: 80% old history, 20% recent success
        prof[strategy] = max(0.0, min(1.0, old_score * 0.8 + success * 0.2))
        self.storage.save(self.profiles)

