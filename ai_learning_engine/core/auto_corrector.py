"""
IAECLS — Auto-Correction Engine (Phase 2)
──────────────────────────────────────────────
Automatically fixes broken nodes, reassigns formulas, and repairs graphs 
if confidence is low or validation fails.
"""

from engine.llm_engine import llm_engine
from ai_learning_engine.core.knowledge_aggregator import normalize_text
import time

class AutoCorrector:
    def __init__(self):
        self.correction_log = []

    def log_correction(self, action, concept_id, before, after, reason):
        self.correction_log.append({
            "timestamp": time.time(),
            "action": action,
            "concept_id": concept_id,
            "before": before,
            "after": after,
            "reason": reason
        })

    def reassign_formula(self, concept_id, equation, all_concepts):
        """
        Attempts to find a better concept for a formula that failed validation.
        (Variable matching logic placeholder - usually would match variables to concept names)
        """
        best_match = None
        # Simplified semantic matching: If the equation has variables matching an alias/name
        # we assign it there. For now, we return None if we can't be sure.
        return best_match

    def recover_missing_formulas(self, rag_chunks, weak_concepts):
        recovered = {}
        for c in weak_concepts:
            for chunk in rag_chunks:
                # Ask LLM to re-scan for formula
                formulas = llm_engine.recover_missing_formula(chunk["content"], c["name"])
                if formulas:
                    recovered[c["id"]] = formulas[0]
                    self.log_correction("recover_formula", c["id"], None, formulas[0], "Missing formula recovered from RAG")
                    break
        return recovered

    def complete_concept(self, rag_chunks, incomplete_concepts):
        updates = {}
        for c in incomplete_concepts:
            for chunk in rag_chunks:
                definition = llm_engine.complete_concept(chunk["content"], c["name"])
                if definition:
                    updates[c["id"]] = definition
                    self.log_correction("complete_concept", c["id"], c.get("definition"), definition, "Generated missing definition")
                    break
        return updates

    def expand_misconceptions(self, learner, concepts_needing_more):
        updates = {}
        for c in concepts_needing_more:
            # Simulate a failure to trigger the misconception learner's generation
            mock_failures = [f"I don't understand {c['name']}", f"How does {c['name']} work?"]
            new_rules = learner.generate_rule_for_concept(c["name"], mock_failures)
            if new_rules:
                updates[c["id"]] = new_rules
                self.log_correction("expand_misconceptions", c["id"], "low coverage", f"+{len(new_rules)} rules", "Generated more misconceptions")
        return updates

    def repair_graph(self, concepts, dependencies, cyclic_errors):
        # Break cycles by removing the dependency
        for err in cyclic_errors:
            node = err["node"]
            cycle_with = err["cycle_with"]
            if node in dependencies and cycle_with in dependencies[node]:
                dependencies[node].remove(cycle_with)
                self.log_correction("repair_graph_cycle", node, f"depends_on {cycle_with}", "removed", "Broke cyclic dependency")
        return dependencies
