from .storage_manager import StorageManager

class AnalogyMapper:
    """Links scientific concepts to reliable real-world mental models adaptively."""
    def __init__(self, filepath="analogy_metadata.json"):
        self.storage = StorageManager(filepath)
        self.metadata = self.storage.load()
        
        # Base templates (Fallback dictionary)
        self.base_analogies = {
            "Electric Current": [
                {"id": "curr_water", "text": "Think of electric current like water flowing in a pipe. Just as a wider pipe lets more water through, a thicker wire lets more current flow."},
                {"id": "curr_traffic", "text": "Think of electric current like cars moving on a highway. A wider highway allows more cars (current) to flow simultaneously."}
            ],
            "Voltage": [
                {"id": "volt_pressure", "text": "Think of voltage like the pressure forcing water through a hose. The harder the push, the higher the voltage."},
                {"id": "volt_gravity", "text": "Think of voltage like placing a ball on a slanted hill. The steeper the hill (voltage), the harder the invisible push moving the electrons."}
            ],
            "Resistance": [
                {"id": "res_straw", "text": "Resistance is like trying to drink a thick milkshake through a very narrow straw. The narrow straw resists the flow."},
                {"id": "res_rocks", "text": "Resistance is like a stream filled with rocks. The rocks slow down the flowing water."}
            ]
        }
        
    def _ensure_metadata(self, concept: str, analogy_id: str):
        if concept not in self.metadata:
            self.metadata[concept] = {}
        if analogy_id not in self.metadata[concept]:
            self.metadata[concept][analogy_id] = {
                "effectiveness_score": 0.5,
                "used_count": 0,
                "success_rate": 0.5
            }

    def get_analogy(self, concept: str) -> str:
        """Retrieves formatted analogy text for a concept by selecting the highest scored."""
        concept_analogies = self.base_analogies.get(concept)
        if not concept_analogies:
            return ""
            
        best_analogy = None
        best_score = -1.0
        
        for anlg in concept_analogies:
            a_id = anlg["id"]
            self._ensure_metadata(concept, a_id)
            meta = self.metadata[concept][a_id]
            
            # Simple heuristic score combining success rate and effectiveness
            curr_score = meta["success_rate"] * 0.7 + meta["effectiveness_score"] * 0.3
            
            # Add a tiny penalty for overuse to encourage exploration if scores are tied
            curr_score -= (meta["used_count"] * 0.01)
            
            if curr_score > best_score:
                best_score = curr_score
                best_analogy = anlg
                
        # Record usage
        if best_analogy:
            self.metadata[concept][best_analogy["id"]]["used_count"] += 1
            self.storage.save(self.metadata)
            return best_analogy["text"]
            
        return ""

    def update_effectiveness(self, concept: str, effectiveness_value: float):
        """Called by Feedback Loop. Updates the last used analogy's success rate."""
        # For a truly robust system, we would track EXACTLY which analogy id was used for a given student
        # For now, we update the most recently used / highest count analogy as a proxy estimate.
        if concept not in self.metadata:
            return
            
        a_id = max(self.metadata[concept].keys(), key=lambda k: self.metadata[concept][k]["used_count"])
        meta = self.metadata[concept][a_id]
        
        # EMA weighting logic
        old_eff = meta["effectiveness_score"]
        meta["effectiveness_score"] = max(0.0, min(1.0, old_eff * 0.8 + effectiveness_value * 0.2))
        
        # Simple running average for success_rate if effectiveness_value > 0.5
        is_success = 1.0 if effectiveness_value >= 0.5 else 0.0
        old_sr = meta["success_rate"]
        meta["success_rate"] = old_sr * 0.9 + is_success * 0.1
        
        self.storage.save(self.metadata)
