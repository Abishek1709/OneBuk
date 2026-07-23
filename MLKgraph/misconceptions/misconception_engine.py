from .misconception_rules import MisconceptionRules
from .misconception_tracker import MisconceptionTracker
from .confusion_detector import ConfusionDetector
from .signal_extractor import SignalExtractor

class MisconceptionEngine:
    """Core Orchestrator for the automated, offline identification of conceptual errors."""
    
    def __init__(self, graph):
        self.graph = graph
        self.rules = MisconceptionRules()
        self.tracker = MisconceptionTracker()
        self.confusion_detector = ConfusionDetector(graph)
        self.extractor = SignalExtractor()

    def analyze(self, student_id: str, concept: str, student_answer: str, is_correct: bool, specific_mistake: str = None) -> dict:
        """
        Receives external correctness and produces intelligence on *why* the student failed or succeeded.
        Returns the structured JSON policy output.
        """
        # 1. Record attempt in persistence tracker
        self.tracker.record_attempt(student_id, concept, is_correct)
        
        # 2. Extract linguistic signals from raw answer
        signals = self.extractor.extract(student_answer)
        
        # Output structure
        result = {
            "status": "correct" if is_correct else "incorrect",
            "concept": concept,
            "misconceptions": [],
            "confusion": None,
            "pattern": None,
            "recommended_action": "PROCEED"
        }
        
        # 3. Analyze History
        pattern_data = self.tracker.analyze_pattern(student_id, concept)
        pattern = pattern_data["pattern"]
        pattern_score = pattern_data["score"]
        result["pattern"] = pattern
        
        # Core correctly answered handling
        if is_correct:
            # We already tracked it. See if they improved
            if pattern == "recovery":
                result["recommended_action"] = "PRAISE_AND_PROCEED"
            return result
            
        # --- IF INCORRECT, WE GO DEEP ---
            
        # 4. Rules Engine Evaluation
        misconceptions = self.rules.detect(concept, signals)
        
        # 4.5 Exact Mapping Injection
        if specific_mistake:
            mistake_clean = str(specific_mistake).replace("_", " ").title()
            misconceptions.append({
                "type": specific_mistake.upper(),
                "message": f"This indicates an underlying issue where you might be facing: {mistake_clean}.",
                "confidence": 1.0,
                "score": 4  # Deep conceptual trigger
            })
            
        result["misconceptions"] = misconceptions
        
        # 5. Graph-Aware Confusion Detection
        confusion = self.confusion_detector.detect(concept, student_answer, signals)
        result["confusion"] = confusion
        
        # 6. Weighted Decision Logic (Aggregating Confidence Weighting)
        score = 0
        score += pattern_score
        
        # Add max score from matched rules if any
        if misconceptions:
            score += max(m["score"] for m in misconceptions)
            
        # Add confusion penalty
        if confusion:
            score += confusion["score"]
            
        # 7. Final Action Arbitration
        # if score >= 4 -> RETEACH_DEEPLY
        # elif score >= 2 -> TARGETED_EXPLANATION / CONCEPT_COMPARISON
        if score >= 4:
            result["recommended_action"] = "RETEACH_DEEPLY"
        elif score >= 2:
            # If confusion is our main highest scoring offender vs rules, compare
            if confusion and (not misconceptions or confusion["score"] >= max(m["score"] for m in misconceptions)):
                result["recommended_action"] = "CONCEPT_COMPARISON"
            else:
                result["recommended_action"] = "TARGETED_EXPLANATION"
        elif score > 0:
            result["recommended_action"] = "GIVE_HINT"
        else:
            # 0 or lower means weak signal
            if len(signals["keywords"]) < 2:
                # E.g. "I think something moves"
                result["recommended_action"] = "GIVE_HINT"
            else:
                result["recommended_action"] = "GIVE_HINT"

        return result
