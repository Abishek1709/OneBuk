"""
IAECLS — Priority Engine
──────────────────────────────────────────────
Assigns importance scores to knowledge nodes to prioritize 
corrections, validation, and question generation.
"""

class PriorityEngine:
    def __init__(self):
        pass

    def calculate_importance(self, concepts, dependencies, formulas):
        """
        Calculates importance scores (0.0 to 1.0) for each concept.
        """
        importance_map = {}
        
        # 1. Degree Centrality (how many things depend on it)
        centrality = self._calculate_centrality(dependencies)
        
        for concept in concepts:
            c_id = concept["id"]
            
            # Score components
            freq_score = min(0.4, (concept.get("support_count", 1) / 10.0) * 0.4)
            centrality_score = min(0.4, (centrality.get(c_id, 0) / 5.0) * 0.4)
            formula_bonus = 0.2 if c_id in formulas else 0.0
            
            total_importance = freq_score + centrality_score + formula_bonus
            importance_map[c_id] = round(total_importance, 2)
            
        return importance_map

    def _calculate_centrality(self, dependencies):
        centrality = {}
        for source, targets in dependencies.items():
            for t in targets:
                centrality[t] = centrality.get(t, 0) + 1
        return centrality

    def get_top_priority_concepts(self, importance_map, limit=5):
        sorted_concepts = sorted(importance_map.items(), key=lambda x: x[1], reverse=True)
        return sorted_concepts[:limit]
