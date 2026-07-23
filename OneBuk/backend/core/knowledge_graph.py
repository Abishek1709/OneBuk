import json
import networkx as nx
import logging
from config import settings

logger = logging.getLogger("onebuk.core.graph")

class ConceptGraph:
    """
    NetworkX directed graph of physics concepts.
    Edge A→B means: A must be mastered before B is unlocked.
    """

    def __init__(self):
        try:
            with open(settings.GRAPH_PATH, encoding="utf-8") as f:
                data = json.load(f)
            self.nodes_data: dict = {n["id"]: n for n in data["nodes"]}
            self.graph = nx.DiGraph()

            for node in data["nodes"]:
                self.graph.add_node(node["id"], **node)

            for edge in data["edges"]:
                self.graph.add_edge(edge["from"], edge["to"])
        except (FileNotFoundError, json.JSONDecodeError, KeyError) as e:
            logger.warning(f"Failed to load static graph: {e}")
            self.nodes_data = {}
            self.graph = nx.DiGraph()

    def get_all_nodes(self) -> list[dict]:
        return list(self.nodes_data.values())

    def get_node(self, concept_id: str) -> dict | None:
        return self.nodes_data.get(concept_id)

    def get_prerequisites(self, concept_id: str) -> list[str]:
        """Return direct prerequisites of a concept."""
        if concept_id not in self.graph:
            return []
        return list(self.graph.predecessors(concept_id))

    def get_unlocked_nodes(self, mastery: dict[str, float]) -> list[str]:
        """
        A node is unlocked if all its prerequisites have mastery >= 0.6.
        Nodes with no prerequisites are always unlocked.
        """
        unlocked = []
        for node_id in self.graph.nodes:
            prereqs = list(self.graph.predecessors(node_id))
            if not prereqs:
                unlocked.append(node_id)
            elif all(mastery.get(p, 0.0) >= 0.6 for p in prereqs):
                unlocked.append(node_id)
        return unlocked

    def propagate_mastery(self, mastered_concept: str, mastery: dict[str, float]) -> dict[str, float]:
        """
        When a concept is mastered, partially credit successor concepts
        that have all other prerequisites already met.
        """
        updated = mastery.copy()
        if mastered_concept in self.graph:
            for successor in self.graph.successors(mastered_concept):
                prereqs = list(self.graph.predecessors(successor))
                met = sum(1 for p in prereqs if updated.get(p, 0) >= 0.6)
                if len(prereqs) > 0:
                    partial = (met / len(prereqs)) * 0.2  # up to 20% partial credit
                    if updated.get(successor, 0) < partial:
                        updated[successor] = partial
        return updated

    def get_recommended_next(self, mastery: dict[str, float], limit: int = 3) -> list[str]:
        """
        Return concepts the student should tackle next:
        unlocked, not yet mastered, sorted by difficulty.
        """
        unlocked = set(self.get_unlocked_nodes(mastery))
        candidates = [
            n for n in unlocked
            if mastery.get(n, 0) < 0.6
        ]
        # Sort by difficulty (ascending) — easier first
        candidates.sort(key=lambda n: self.nodes_data.get(n, {}).get("difficulty", 5))
        return candidates[:limit]

    def get_graph_for_student(self, mastery: dict[str, float]) -> dict:
        """Return full graph with student mastery and unlock status overlaid."""
        unlocked = set(self.get_unlocked_nodes(mastery))
        nodes = []
        for node_id, node_data in self.nodes_data.items():
            nodes.append({
                **node_data,
                "mastery": mastery.get(node_id, 0.0),
                "unlocked": node_id in unlocked,
                "mastered": mastery.get(node_id, 0.0) >= 0.8,
            })

        edges = [
            {"source": u, "target": v}
            for u, v in self.graph.edges()
        ]
        return {"nodes": nodes, "edges": edges}
