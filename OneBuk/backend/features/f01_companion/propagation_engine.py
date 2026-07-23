import logging
from typing import List, Dict, Set

logger = logging.getLogger("onebuk.propagation")

class PropagationEngine:
    """
    Misconception Propagation Engine.
    Predicts how current confusion will infect future topics.
    """

    @staticmethod
    def calculate_infection(
        active_misconceptions: List[str], 
        edges: List[Dict]
    ) -> Dict[str, float]:
        """
        Calculates infection risk for nodes downstream of active misconceptions.
        Returns: { concept_id: infection_risk (0.0 - 1.0) }
        """
        infection_map = {m: 1.0 for m in active_misconceptions}
        
        # Build adjacency for downstream traversal
        adj = {}
        for edge in edges:
            u, v = edge["source"], edge["target"]
            if u not in adj: adj[u] = []
            adj[u].append(v)

        # BFS to spread infection
        queue = [(m, 1.0) for m in active_misconceptions]
        visited = set()

        while queue:
            u, risk = queue.pop(0)
            if u in visited: continue
            visited.add(u)

            neighbors = adj.get(u, [])
            for v in neighbors:
                # Infection dissipates over distance (0.7 factor)
                new_risk = risk * 0.7
                if new_risk > 0.1:
                    infection_map[v] = max(infection_map.get(v, 0.0), new_risk)
                    queue.append((v, new_risk))

        return infection_map
