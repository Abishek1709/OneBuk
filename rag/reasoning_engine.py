"""
IAECLS -- Reasoning Engine
-----------------------------
Generates intelligent, multi-concept responses by reasoning across
the knowledge graph and retrieved context.

Key capabilities:
- Cross-concept reasoning (build causal/dependency paths)
- Depth-adaptive explanations
- Confusion-targeted responses
- Subject-type behavior switching
"""

import sys
import json
import os

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

from engine.llm_engine import llm_engine


class ReasoningEngine:
    """Generates reasoned, multi-concept responses."""

    def __init__(self):
        self._dependency_graph = None

    def generate_response(self, context, state):
        """
        Generate a tutoring response using retrieved context and conversation state.

        Args:
            context: dict from MultiLayerRetriever.retrieve_context()
            state: dict from ConversationState.to_dict()

        Returns:
            str: The tutor's response
        """
        concept = state.get("concept_focus", ["the topic"])[0] if state.get("concept_focus") else "the topic"
        level = state.get("user_level", "unknown")
        intent = state.get("intent", "learning")
        confusion = state.get("confusion_points", [])
        subject_type = state.get("subject_type", "conceptual")
        style = state.get("preferred_style", "mixed")

        # Build context string from retrieval results
        context_str = self._build_context_string(context)

        # Build reasoning paths if dependencies exist
        reasoning_paths = self.build_reasoning_paths(concept)
        path_str = ""
        if reasoning_paths:
            path_str = f"\nReasoning chain: {' -> '.join(reasoning_paths)}"

        # Adapt prompt based on subject type
        behavior = self._get_behavior(subject_type, style)

        # Depth control
        depth_instruction = {
            "beginner": "Use simple language, analogies, and avoid jargon. Start from scratch.",
            "intermediate": "Assume basic knowledge. Focus on connections and applications.",
            "advanced": "Be precise and technical. Include edge cases and deeper implications.",
            "unknown": "Start at an intermediate level and adjust."
        }.get(level, "Adapt naturally.")

        # Confusion handling
        confusion_instruction = ""
        if confusion:
            confusion_instruction = f"\nThe student is specifically confused about: {', '.join(confusion[:3])}. Address this directly with a DIFFERENT angle than before."

        prompt = f"""You are an expert tutor explaining {concept} to a student.

Textbook knowledge:
{context_str}
{path_str}

Student level: {level}
{depth_instruction}
{confusion_instruction}

Teaching approach: {behavior}

Generate a clear, engaging explanation:
1. Start with a hook or analogy
2. Explain the core concept
3. Connect to related concepts if relevant
4. End with a check question

Keep under 150 words. Be warm and conversational."""

        result = llm_engine.generate_text(prompt, temperature=0.5, max_tokens=300)
        if result:
            return result.strip()

        # Deterministic fallback
        return self._deterministic_response(concept, context, level)

    def build_reasoning_paths(self, concept):
        """
        Build causal/dependency reasoning paths for a concept.
        Uses the knowledge graph to find prerequisite chains.

        Example: Resistance -> Current -> Voltage
        """
        deps = self._load_dependency_graph()
        if not deps:
            return []

        # Find paths TO this concept (what it depends on)
        concept_id = concept.lower().replace(" ", "_")
        path = []

        visited = set()
        queue = [concept_id]
        while queue and len(path) < 5:
            current = queue.pop(0)
            if current in visited:
                continue
            visited.add(current)
            path.append(current.replace("_", " ").title())

            # Find what this concept depends on
            for dep in deps.get(current, []):
                if dep not in visited:
                    queue.append(dep)

        return path

    def build_cross_concept_explanation(self, concepts, context):
        """
        Generate an explanation that links multiple concepts together.
        Used when the student's focus spans related topics.
        """
        if len(concepts) < 2:
            return ""

        # Find relationships between concepts
        paths = []
        for c in concepts[:3]:
            p = self.build_reasoning_paths(c)
            if p:
                paths.append(p)

        # Find intersections (shared prerequisites)
        if len(paths) >= 2:
            shared = set(paths[0]) & set(paths[1])
            if shared:
                bridge = list(shared)[0]
                return f"Both {concepts[0]} and {concepts[1]} connect through {bridge}."

        return f"{concepts[0]} and {concepts[1]} are related concepts that build on each other."

    def predict_misconceptions(self, concept, rag_context):
        """
        Proactively predict likely misconceptions BEFORE the student makes errors.
        Uses RAG examples and known confusion patterns.
        """
        predictions = []

        # Check graph-based misconceptions
        try:
            from MLKgraph.misconceptions.misconception_rules import MISCONCEPTION_RULES
            for rule in MISCONCEPTION_RULES:
                if concept.lower() in rule.get("concept", "").lower():
                    predictions.append({
                        "error": rule.get("error", ""),
                        "correction": rule.get("correction", ""),
                        "source": "rules"
                    })
        except Exception:
            pass

        # Dynamic rules
        dynamic_path = "DATA/dynamic_misconceptions.json"
        if os.path.exists(dynamic_path):
            try:
                with open(dynamic_path, "r", encoding="utf-8") as f:
                    dynamic = json.load(f)
                for rule in dynamic.get(concept, []):
                    predictions.append({
                        "error": rule.get("error", ""),
                        "correction": rule.get("correction", ""),
                        "source": "learned"
                    })
            except Exception:
                pass

        return predictions

    def anchor_concept(self, concept_name, rag_chunks):
        """
        Fix semantic drift by anchoring a concept to its canonical definition.
        Uses: frequency across chunks, shortest stable definition, formula linkage.
        """
        definitions = []
        formula_linked = False

        for chunk in rag_chunks:
            content = chunk.get("content", "").lower()
            if concept_name.lower() in content:
                # Extract sentences containing the concept
                sentences = content.split(".")
                for s in sentences:
                    if concept_name.lower() in s and len(s.strip()) > 20:
                        definitions.append(s.strip())

                # Check for formula linkage
                if "=" in content and concept_name.lower() in content:
                    formula_linked = True

        if not definitions:
            return {"canonical_name": concept_name, "definition": "", "formula_linked": formula_linked}

        # Pick the shortest, most stable definition (less likely to drift)
        definitions.sort(key=len)
        canonical_def = definitions[0] if definitions else ""

        return {
            "canonical_name": concept_name,
            "definition": canonical_def[:200],
            "formula_linked": formula_linked,
            "frequency": len(definitions)
        }

    def validate_formula_semantics(self, concept, formula):
        """
        Validate that a formula semantically matches its concept.
        Checks variable meaning and unit consistency.
        """
        # Known variable-concept mappings
        VARIABLE_MAP = {
            "I": ["current", "ampere"],
            "V": ["voltage", "potential", "volt"],
            "R": ["resistance", "ohm"],
            "F": ["force", "newton"],
            "m": ["mass", "kilogram"],
            "a": ["acceleration"],
            "E": ["energy", "joule"],
            "P": ["power", "watt"],
            "Q": ["charge", "coulomb"],
            "t": ["time", "second"],
            "v": ["velocity", "speed"],
            "d": ["distance", "displacement"],
            "W": ["work", "joule"],
        }

        concept_lower = concept.lower()
        formula_str = str(formula)

        # Extract variables from formula (single uppercase or lowercase letters)
        import re
        variables = set(re.findall(r'\b([A-Za-z])\b', formula_str))

        # Check if any variable semantically matches the concept
        matches = 0
        for var in variables:
            meanings = VARIABLE_MAP.get(var, [])
            for meaning in meanings:
                if meaning in concept_lower:
                    matches += 1

        is_valid = matches > 0
        confidence = min(1.0, matches / max(1, len(variables)))

        return {
            "valid": is_valid,
            "confidence": confidence,
            "variables_found": list(variables),
            "matches": matches
        }

    def _build_context_string(self, context):
        """Flatten retrieval context into a prompt-friendly string."""
        parts = []
        for layer in ["concept", "formula", "example", "misconception", "narrative"]:
            items = context.get(layer, [])
            if items:
                for item in items[:2]:
                    content = item.get("content", "")[:250]
                    if content:
                        parts.append(content)
        return "\n".join(parts)[:1200] if parts else "No textbook context available."

    def _get_behavior(self, subject_type, style):
        """Return teaching behavior instructions."""
        base = {
            "quantitative": "Use formulas, step-by-step calculations, and numerical examples.",
            "conceptual": "Use analogies, diagrams descriptions, and conceptual explanations.",
            "narrative": "Use timelines, cause-effect storytelling, and historical context."
        }.get(subject_type, "Adapt naturally.")

        style_mod = {
            "analytical": " Focus on logical reasoning and proofs.",
            "visual": " Describe visual diagrams and spatial relationships.",
            "hands_on": " Suggest experiments and practical activities.",
            "mixed": ""
        }.get(style, "")

        return base + style_mod

    def _deterministic_response(self, concept, context, level):
        """Fallback response when LLM is unavailable."""
        concept_items = context.get("concept", [])
        if concept_items:
            return f"Let me explain {concept}: {concept_items[0].get('content', '')[:300]}"
        return f"Let's explore {concept} together. What specific aspect would you like to start with?"

    def _load_dependency_graph(self):
        """Load the dependency graph from cache or graph files."""
        if self._dependency_graph is not None:
            return self._dependency_graph

        # Try cached graph first
        cache_dir = "ai_learning_engine/data/cache"
        if os.path.exists(cache_dir):
            for f in os.listdir(cache_dir):
                if f.endswith("_cache.json"):
                    try:
                        with open(os.path.join(cache_dir, f), "r", encoding="utf-8") as fh:
                            data = json.load(fh)
                            deps = data.get("dependencies", {})
                            if deps:
                                self._dependency_graph = deps
                                return deps
                    except Exception:
                        pass

        self._dependency_graph = {}
        return {}


# Singleton
reasoning_engine = ReasoningEngine()
