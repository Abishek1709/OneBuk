from .analogy_mapper import AnalogyMapper
from .concept_comparator import ConceptComparator
from .question_generator import QuestionGenerator
from .teaching_templates import get_template

class ExplanationGenerator:
    """Core builder assembling multi-level adaptive explanations offline."""
    def __init__(self):
        self.analogies = AnalogyMapper()
        self.comparator = ConceptComparator()
        self.questions = QuestionGenerator()
        
    def generate(self, analysis_result: dict) -> dict:
        action = analysis_result.get("recommended_action", "PROCEED")
        concept = analysis_result.get("concept", "")
        misconceptions = analysis_result.get("misconceptions", [])
        confusion = analysis_result.get("confusion", None)
        profile = analysis_result.get("cognitive_profile", {})
        
        c_profile = profile.get("concepts", {}).get(concept, {})
        clarity = c_profile.get("clarity_score", 0.0)
        
        # 1. Fetch Ordered Template Sequence
        template_sequence = get_template(action)
        
        # Modify Sequence based on Confusion
        if confusion and confusion.get("confidence", 0) >= 0.70:
            if "comparison" not in template_sequence:
                template_sequence.insert(0, "comparison")

        components = {}
        
        # 2. Extract Individual Elements
        if "analogy" in template_sequence:
            components["analogy"] = self.analogies.get_analogy(concept)
                
        if "core" in template_sequence:
            if misconceptions:
                highest_misc = max(misconceptions, key=lambda m: m.get("score", 0))
                components["core"] = highest_misc["message"]
            else:
                concept_label = concept if concept and concept.strip() != "None" else "this topic"
                components["core"] = f"Let's review {concept_label}. It's a foundational part of this system."
                
        if "comparison" in template_sequence and confusion:
            confused_with = confusion.get("confused_with")
            components["comparison"] = self.comparator.compare(concept, confused_with)
            
        if "clarification" in template_sequence:
            components["clarification"] = "Remember, these properties interact but are distinct."
            
        if "reinforcement" in template_sequence:
            components["reinforcement"] = "Keep this model in mind for the next questions."
            
        if "question" in template_sequence:
            m_type = misconceptions[0]["type"] if misconceptions else None
            # Here we simulate the first question of a progressive hint chain
            # Normally we would track the hint index in cognitive model
            components["question"] = self.questions.generate_progressive_hint(concept, step=1)

        # --- ASSEMBLE LAYERS ---
        surface_str = components.get("core", "")
        if "comparison" in components:
            surface_str = components["comparison"] + " " + surface_str
            
        core_str = surface_str
        if "analogy" in components:
            core_str += " " + components["analogy"]
        if "clarification" in components:
             core_str += " " + components["clarification"]
             
        deep_str = core_str
        if action == "RETEACH_DEEPLY" or action == "ERROR_DRIVEN_MICRO_LESSON":
             deep_str += " This happens because at the microscopic level, these forces are explicitly decoupled. " + components.get("reinforcement", "")
        if "question" in components:
             deep_str += "\n\nConsider this: " + components["question"]

        # --- APPLY ARBITRATOR INJECTIONS & CLIPPING ---
        arbitrated = analysis_result.get("arbitrated", {})
        target_concept = arbitrated.get("target_concept", None)
        if target_concept and str(target_concept).strip() != "None":
            # Reframe the entire output
            surface_str = f"Before we continue, we need to make sure you fully understand {target_concept} first."
            core_str = surface_str + " Let's cover that prerequisite now."
            deep_str = core_str
            
        if arbitrated.get("interaction_hook"):
            surface_str = arbitrated["interaction_hook"] + " " + surface_str
            core_str = arbitrated["interaction_hook"] + " " + core_str
            deep_str = arbitrated["interaction_hook"] + " " + deep_str

        if arbitrated.get("include_warning") and arbitrated.get("warning_msg"):
            surface_str = arbitrated["warning_msg"] + "\n\n" + surface_str
            core_str = arbitrated["warning_msg"] + "\n\n" + core_str
            deep_str = arbitrated["warning_msg"] + "\n\n" + deep_str

        depth_setting = arbitrated.get("depth", "deep")
        
        # Override with cognitive profile fallbacks if arbitrator didn't specify specifically
        if "surface" not in depth_setting and clarity < 0.3:
            depth_setting = "surface+core"

        # Final Text Clipping
        if "surface_only" in depth_setting:
            final_text = surface_str
        elif "surface+core" in depth_setting:
            final_text = core_str
        else:
            final_text = deep_str
            
        return {
            "text": final_text.strip(),
            "layers": {
                "surface": surface_str.strip(),
                "core": core_str.strip(),
                "deep": deep_str.strip()
            },
            "components": components,
            "adaptation": {
                "pace": "slow" if clarity < 0.3 else "normal",
                "depth": depth_setting,
                "style": arbitrated.get("style", "standard")
            }
        }
