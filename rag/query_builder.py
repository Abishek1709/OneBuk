"""
IAECLS -- Adaptive Query Builder
----------------------------------
Translates conversational state into structured RAG queries.
Ensures retrieval is targeted, multi-layered, and subject-aware.
"""

import sys

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass


class QueryBuilder:
    """Builds structured RAG queries from conversation state."""

    DEPTH_MAP = {
        "beginner":     "basic",
        "intermediate": "conceptual",
        "advanced":     "advanced",
        "unknown":      "conceptual"
    }

    INTENT_TO_LAYERS = {
        "learning":        ["concept", "example", "misconception"],
        "problem_solving": ["formula", "example", "concept"],
        "revision":        ["concept", "formula", "misconception"],
        "curiosity":       ["concept", "narrative", "example"],
        "confusion":       ["misconception", "concept", "example"]
    }

    def build_query(self, conversation_state):
        """
        Build a structured query from the current conversation state.

        Args:
            conversation_state: dict from ConversationState.to_dict()

        Returns:
            dict: Structured query for the retriever
        """
        concepts = conversation_state.get("concept_focus", [])
        intent = conversation_state.get("intent", "learning")
        level = conversation_state.get("user_level", "unknown")
        confusion = conversation_state.get("confusion_points", [])
        subject_type = conversation_state.get("subject_type", "conceptual")
        goal = conversation_state.get("learning_goal", "")

        # Primary concept to query
        primary_concept = concepts[0] if concepts else ""

        # Related concepts (secondary retrieval targets)
        related = concepts[1:4] if len(concepts) > 1 else []

        # Depth based on user level
        depth = self.DEPTH_MAP.get(level, "conceptual")

        # Layers to retrieve based on intent
        layers = self.INTENT_TO_LAYERS.get(intent, ["concept", "formula", "example"])

        # Add narrative layer for non-STEM
        if subject_type == "narrative" and "narrative" not in layers:
            layers.append("narrative")

        # If confused, prioritize misconception retrieval
        if confusion:
            if "misconception" not in layers:
                layers.insert(0, "misconception")

        # Build the search text for embedding-based retrieval
        search_text = self._build_search_text(
            primary_concept, intent, confusion, goal, subject_type
        )

        return {
            "concept": primary_concept,
            "intent": intent,
            "depth": depth,
            "related_concepts": related,
            "subject_type": subject_type,
            "layers": layers,
            "search_text": search_text,
            "confusion_focus": confusion[:3],
            "goal": goal
        }

    def build_targeted_query(self, concept_name, intent="learning", depth="conceptual"):
        """Build a simple targeted query for a single concept."""
        return {
            "concept": concept_name,
            "intent": intent,
            "depth": depth,
            "related_concepts": [],
            "subject_type": "conceptual",
            "layers": ["concept", "formula", "example"],
            "search_text": f"Explain {concept_name} in detail with examples",
            "confusion_focus": [],
            "goal": ""
        }

    def _build_search_text(self, concept, intent, confusion, goal, subject_type):
        """Build the actual text string used for semantic search."""
        parts = []

        if concept:
            parts.append(concept)

        # Intent-specific search phrasing
        intent_phrases = {
            "learning": f"definition and explanation of {concept}",
            "problem_solving": f"formula and solved examples for {concept}",
            "revision": f"summary and key points of {concept}",
            "curiosity": f"interesting facts and applications of {concept}",
            "confusion": f"common mistakes and clarification for {concept}"
        }
        parts.append(intent_phrases.get(intent, f"explain {concept}"))

        # Confusion-specific search
        if confusion:
            parts.append(f"clarification about {confusion[0]}")

        # Goal-specific
        if goal:
            parts.append(goal[:50])

        return " ".join(parts)


# Singleton
query_builder = QueryBuilder()
