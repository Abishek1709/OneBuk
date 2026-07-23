from .student_cognitive_model import StudentCognitiveModel
from .analogy_mapper import AnalogyMapper

class FeedbackLoopEngine:
    """
    Evaluates historical responses against newly submitted feedback to mathematically
    update strategy models, penalty weights, and the student's cognitive model.
    """
    def __init__(self, cognitive_model: StudentCognitiveModel, analogy_mapper: AnalogyMapper):
        self.cognitive_model = cognitive_model
        self.analogy_mapper = analogy_mapper

    def evaluate_feedback(self, 
                          student_id: str, 
                          concept: str, 
                          previous_strategy: str, 
                          components_used: list, 
                          student_response: str, 
                          was_correct: bool, 
                          response_time: float = None) -> dict:
        """
        The central learning mechanism where the tutor 'learns how to teach' this student.
        Adjusts weights dynamically based on what actually worked.
        """
        
        # 1. Evaluate explicit confidence via the student profile model
        confidence = self.cognitive_model.estimate_confidence(student_response, response_time)
        
        # Base Delta computation (+1.0 for perfect learning, 0.0 for stagnant, -1.0 for degradation)
        if was_correct and confidence == "high":
            delta = 1.0     # Complete mastery jump
        elif was_correct and confidence == "medium":
            delta = 0.5     # Partial mastery, still needs work
        elif was_correct and confidence == "low":
            delta = 0.2     # Guessed correctly probably
        elif not was_correct and confidence == "low":
            delta = -0.2    # Struggled
        elif not was_correct and confidence == "medium":
            delta = -0.5    # Serious misconception creeping in
        else: # wrong + high confidence
            delta = -1.0    # Deeply ingrained misconception 
            
        # 2. Update the base Cognitive Profile Clarity Score
        self.cognitive_model.update_concept_clarity(student_id, concept, delta)
        
        # 3. If an analogy was used, track its specific effectiveness
        # If the delta was positive (we helped), boost the analogy score
        if "analogy" in components_used:
            # Tell analogy mapper to boost/penalize this concept's analogy for this student model
            effectiveness_change = max(0.0, min(1.0, 0.5 + (delta * 0.5))) # 0-1 mapped
            self.analogy_mapper.update_effectiveness(concept, effectiveness_change)
            
        # 4. Infer Learning Velocity (Did they recover fast?)
        # Base decision: Fast if previous failure turned into a high-confidence correct response
        if was_correct and confidence == "high":
             self.cognitive_model.update_velocity(student_id, is_fast_improvement=True)
        elif not was_correct:
             self.cognitive_model.update_velocity(student_id, is_fast_improvement=False)

        return {
            "status": "Feedback process completed",
            "evaluated_confidence": confidence,
            "clarity_shift_applied": delta
        }
