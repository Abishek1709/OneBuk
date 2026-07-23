from datetime import datetime


class DecisionEngine:
    def __init__(self, graph):
        self.graph = graph

    # -----------------------------
    # MAIN DECISION FUNCTION
    # -----------------------------
    def decide_next_step(self, student_state, concept):
        """
        student_state: {
            "Electric Current": 0.8,
            "Voltage": 0.4
        }

        concept: "Electric Current"
        """

        mastery = student_state.get(concept, 0)

        # 1️⃣ CHECK PREREQUISITES FIRST (NEW 🔥)
        prereq_action = self.check_prerequisites(student_state, concept)
        if prereq_action:
            return prereq_action

        # 2️⃣ BASIC DECISION LOGIC
        if mastery == 0:
            return self._build_response("TEACH", concept, reason="New concept")

        elif mastery < 0.4:
            return self._build_response("RETEACH", concept, reason="Very low mastery")

        elif mastery < 0.7:
            return self._build_response("PRACTICE", concept, reason="Needs reinforcement")

        else:
            next_concept = self.get_next_concept(concept)

            if next_concept:
                return self._build_response("ADVANCE", next_concept, reason="Mastered")

            return self._build_response("COMPLETE", concept, reason="All concepts done")

    # -----------------------------
    # PREREQUISITE CHECK (NEW 🔥)
    # -----------------------------
    def check_prerequisites(self, student_state, concept):
        """
        Checks if prerequisites are learned
        """

        prereqs = self.graph.get_dependencies(concept)

        for p in prereqs:
            if student_state.get(p, 0) < 0.7:
                return self._build_response(
                    "PREREQUISITE",
                    p,
                    reason=f"Prerequisite '{p}' not mastered"
                )

        return None

    # -----------------------------
    # GET NEXT CONCEPT
    # -----------------------------
    def get_next_concept(self, concept):
        """
        Get next concept from graph
        """
        return self.graph.get_next_node(concept)

    # -----------------------------
    # RESPONSE BUILDER
    # -----------------------------
    def _build_response(self, action, concept, reason=""):
        return {
            "action": action,
            "concept": concept,
            "reason": reason,
            "timestamp": datetime.now().isoformat()
        }