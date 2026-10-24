"""
OneBuk / IAECLS — Knowledge Graph Engine (Phase 0.5 / Slice 1)
==============================================================
NetworkX Directed Acyclic Graph (DAG) for pedagogical reasoning.
Represents concepts as nodes and prerequisites as directed edges (A -> B).
Provides dynamic topological unlock checks, weakest prerequisite diagnosis,
and analytical downstream risk propagation (zero neural networks).
"""

import json
import sqlite3
import networkx as nx
from typing import Dict, List, Optional, Any
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent.parent / "DATABASE" / "onebuk.db"
GRAPH_JSON = Path(__file__).resolve().parent.parent.parent / "DATA" / "electric_circuits_graph.json"


class KnowledgeGraph:
    """
    Authoritative Knowledge Graph service.
    Loads concept nodes and prerequisite edges dynamically into a NetworkX DiGraph.
    """

    def __init__(self, db_path: Optional[Any] = None, unlock_threshold: float = 70.0):
        self.db_path = Path(db_path) if db_path else DB_PATH
        self.unlock_threshold = unlock_threshold
        self.graph = nx.DiGraph()
        self.concepts_data: Dict[str, Dict[str, Any]] = {}
        self.reload()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def reload(self):
        """Loads concepts and prerequisites from SQLite (or fallback JSON)."""
        self.graph.clear()
        self.concepts_data.clear()

        loaded = False
        if self.db_path.exists():
            try:
                conn = self._get_connection()
                # 1. Nodes
                rows = conn.execute("SELECT concept_id, name, domain, difficulty, dependency_threshold, description FROM concepts").fetchall()
                for r in rows:
                    cid = r["concept_id"]
                    self.concepts_data[cid] = dict(r)
                    self.graph.add_node(cid, **dict(r))

                # 2. Edges: prerequisite -> concept
                edges = conn.execute("SELECT concept_id, prerequisite_concept_id FROM prerequisites").fetchall()
                for e in edges:
                    # e['prerequisite_concept_id'] must be learned BEFORE e['concept_id']
                    # Edge direction: prerequisite -> concept
                    self.graph.add_edge(e["prerequisite_concept_id"], e["concept_id"])

                conn.close()
                if len(self.graph.nodes) > 0:
                    loaded = True
            except Exception as e:
                print(f"⚠️ Warning loading graph from DB: {e}")

        if not loaded and GRAPH_JSON.exists():
            # Fallback to static JSON
            with open(GRAPH_JSON, "r", encoding="utf-8") as f:
                data = json.load(f)
            circuits = data.get("Science", {}).get("Electric Circuits", [])
            for c in circuits:
                cid = c["id"]
                self.concepts_data[cid] = c
                self.graph.add_node(cid, **c)
                for dep in c.get("dependencies", []):
                    self.graph.add_edge(dep, cid)

    def get_all_concepts(self) -> List[str]:
        """Returns all concept IDs in the graph."""
        return list(self.graph.nodes)

    def get_prerequisites(self, concept_id: str) -> List[str]:
        """Returns direct prerequisites that must be mastered before concept_id."""
        if concept_id not in self.graph:
            return []
        return list(self.graph.predecessors(concept_id))

    def get_successors(self, concept_id: str) -> List[str]:
        """Returns direct successor concepts that depend on concept_id."""
        if concept_id not in self.graph:
            return []
        return list(self.graph.successors(concept_id))

    def get_all_ancestors(self, concept_id: str) -> List[str]:
        """Returns all recursive prerequisite ancestors."""
        if concept_id not in self.graph:
            return []
        return list(nx.ancestors(self.graph, concept_id))

    def get_unlocked_concepts(self, mastery_dict: Dict[str, float]) -> List[str]:
        """
        A concept is unlocked if ALL its direct prerequisites have mastery >= unlock_threshold.
        Concepts with zero prerequisites are always unlocked.
        """
        unlocked = []
        for node in self.graph.nodes:
            prereqs = list(self.graph.predecessors(node))
            if not prereqs:
                unlocked.append(node)
            elif all(mastery_dict.get(p, 0.0) >= self.unlock_threshold for p in prereqs):
                unlocked.append(node)
        return unlocked

    def find_weakest_prerequisite(self, student_id: int, current_concept: str, student_brain: Any) -> Optional[Dict[str, Any]]:
        """
        Examines direct and ancestral prerequisites of current_concept.
        Returns the weakest prerequisite concept whose effective mastery is below unlock_threshold.
        """
        prereqs = self.get_prerequisites(current_concept)
        if not prereqs:
            return None

        weakest_id = None
        lowest_mastery = 100.0

        for p in prereqs:
            state = student_brain.get_concept_state(student_id, p)
            m = float(state.get("mastery_score", 0.0))
            if m < lowest_mastery:
                lowest_mastery = m
                weakest_id = p

        if weakest_id and lowest_mastery < self.unlock_threshold:
            concept_info = self.concepts_data.get(weakest_id, {})
            return {
                "concept_id": weakest_id,
                "name": concept_info.get("name", weakest_id),
                "mastery_score": lowest_mastery,
                "threshold": self.unlock_threshold,
                "gap": self.unlock_threshold - lowest_mastery
            }
        return None

    def calculate_downstream_risk(self, weak_concept_id: str, current_mastery: float) -> Dict[str, float]:
        """
        Analytical Graph Risk Propagation (replaces uncheckpointed GNN).
        Calculates the risk pulse propagating to downstream dependent concepts
        when a foundational concept weakens.
        """
        if weak_concept_id not in self.graph:
            return {}

        deficiency = max(0.0, 1.0 - (current_mastery / 100.0))
        if deficiency <= 0.20:
            return {}

        risk_map = {}
        # Traverse downstream nodes using shortest path topological distance
        for target in nx.descendants(self.graph, weak_concept_id):
            dist = nx.shortest_path_length(self.graph, weak_concept_id, target)
            # Attenuation: risk attenuates with graph distance: gamma = 0.75^dist
            risk = deficiency * (0.75 ** dist)
            if risk >= 0.20:
                risk_map[target] = round(risk, 3)

        return risk_map
