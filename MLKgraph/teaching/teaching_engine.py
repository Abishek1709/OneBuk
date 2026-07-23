from .explanation_generator import ExplanationGenerator
from .student_cognitive_model import StudentCognitiveModel
from .anticipation_engine import AnticipationEngine
from .concept_dependency_engine import ConceptDependencyEngine
from .micro_behavior_detector import MicroBehaviorDetector
from .decision_arbitrator import DecisionArbitrator

class TeachingEngine:
    """The Predictive, Root-Cause-Aware Cognitive Tutor System."""
    
    def __init__(self):
        self.generator = ExplanationGenerator()
        self.cognitive_model = StudentCognitiveModel()
        self.anticipator = AnticipationEngine()
        self.dependency_engine = ConceptDependencyEngine()
        self.behavior_detector = MicroBehaviorDetector()
        self.arbitrator = DecisionArbitrator()
        
    def generate_response(self, analysis_result: dict, student_id: str = "guest") -> dict:
        """
        Calculates an adaptive sequence through arbitration of 5 intelligence layers.
        """
        # --- 0. EXTRACT RAW INPUTS ---
        baseline_action = analysis_result.get("recommended_action", "PROCEED")
        concept = analysis_result.get("concept", "")
        misconceptions = analysis_result.get("misconceptions", [])
        confusion = analysis_result.get("confusion", None)
        status = analysis_result.get("status", "incorrect")
        was_correct = (status == "correct")
        
        # New expected fields for advanced detection
        response_time = analysis_result.get("response_time", 5.0)
        pattern = analysis_result.get("pattern", "unstable")
        
        # Fetch cognitive profile
        profile = self.cognitive_model.get_profile(student_id)
        
        # --- 1. ANTICIPATION ENGINE ---
        c_profile = profile["concepts"].get(concept, {})
        anticipation = self.anticipator.predict(c_profile, concept) if not was_correct else {}
        if confusion and confusion.get("confidence", 0) > 0.6:
            # Inject immediate confusion prediction from prior graph analysis
            anticipation["confidence"] = confusion["confidence"]
            anticipation["warning_injection"] = f"Before we continue, remember: {concept} and {confusion['confused_with']} are fundamentally different."
            
        # --- 2. CONCEPT DEPENDENCY ENGINE ---
        dependencies = {}
        if not was_correct:
            dependencies = self.dependency_engine.detect_root_cause(concept, profile)
            
        # --- 3. COGNITIVE LOAD CONTROLLER ---
        cognitive_load = "OPTIMAL"
        if pattern == "repeated_failure" and response_time > 15.0:
            cognitive_load = "HIGH"
        elif pattern == "mastered" or profile["overall_learning_velocity"] == "fast":
            cognitive_load = "LOW"
            
        # --- 4. MICRO-BEHAVIOR DETECTOR ---
        behavior_signal = self.behavior_detector.detect(was_correct, misconceptions, response_time)
        
        # --- 5. STRATEGY SELECTION & 6. DECISION ARBITRATION ---
        strategy_scores = profile.get("strategy_success_profile", {})
        
        arbitrated = self.arbitrator.arbitrate(
            dependency_signal=dependencies,
            cognitive_load=cognitive_load,
            behavior_signal=behavior_signal,
            anticipation_signal=anticipation,
            strategy_scores=strategy_scores,
            base_action=baseline_action
        )
        
        # Inject the arbitrated truths deeply into the generator payload
        analysis_result["recommended_action"] = arbitrated["action"]
        analysis_result["student_id"] = student_id
        analysis_result["cognitive_profile"] = profile
        analysis_result["arbitrated"] = arbitrated
        
        # Pass to explanation builder
        response_data = self.generator.generate(analysis_result)
        
        # Append unification metadata for external UI debugging
        response_data["meta"] = {
            "anticipation_used": arbitrated.get("include_warning", False),
            "root_cause_detected": (dependencies.get("action") == "RETEACH_PREREQUISITE"),
            "cognitive_load": cognitive_load,
            "strategy": arbitrated["action"],
            "behavior_detected": behavior_signal["behavior"]
        }
        
        return response_data
