class ConceptDependencyEngine:
    """Identifies root conceptual misunderstandings by testing prerequisite clarity."""
    
    def __init__(self):
        # Offline dependency edge map (Could be moved to a Graph file later)
        self.dependencies = {
            "Electric Current": ["Charge", "Flow", "Circuit"],
            "Voltage": ["Potential Difference", "Energy"],
            "Resistance": ["Material", "Opposing Force"],
            "Power": ["Voltage", "Electric Current", "Energy Rate"]
        }
        
    def detect_root_cause(self, concept: str, cognitive_profile: dict) -> dict:
        """
        Determines if the student must be re-taught a completely different concept first
        because their foundational elements for this concept score too low.
        """
        prereqs = self.dependencies.get(concept, [])
        if not prereqs:
            return {"root_concepts": [], "action": None} # No known prereqs
            
        weak_roots = []
        concepts_data = cognitive_profile.get("concepts", {})
        
        for prereq in prereqs:
            # We fetch exactly what the student's mastery tracker has
            c_data = concepts_data.get(prereq, {"clarity_score": 0.0})
            if c_data.get("clarity_score", 0.0) < 0.5:
                weak_roots.append(prereq)
                
        if weak_roots:
            return {
                "root_concepts": weak_roots,
                "action": "RETEACH_PREREQUISITE"
            }
            
        return {"root_concepts": [], "action": None}
