"""
IAECLS -- Multi-Layer RAG Retriever
--------------------------------------
Retrieves knowledge across 5 distinct layers:
1. Concept Layer    -> definitions, explanations
2. Formula Layer    -> equations, variables
3. Example Layer    -> solved problems, demonstrations
4. Misconception Layer -> common mistakes, corrections
5. Narrative Layer  -> timelines, cause-effect (for non-STEM)

Integrates with the existing rag_engine for embedding-based search
and the MLKgraph for structured graph data.
"""

import sys
import json
import os

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass


class MultiLayerRetriever:
    """Retrieves context from multiple knowledge layers."""

    def __init__(self):
        self._rag_engine = None
        self._graph_data = None

    @property
    def rag_engine(self):
        """Lazy load to avoid circular imports."""
        if self._rag_engine is None:
            from engine.rag_engine import rag_engine
            self._rag_engine = rag_engine
        return self._rag_engine

    def retrieve_context(self, query, cache_id=None):
        """
        Retrieve multi-layer context based on a structured query.

        Args:
            query: dict from QueryBuilder.build_query()
            cache_id: optional book/cache identifier

        Returns:
            dict with layer-specific results
        """
        search_text = query.get("search_text", query.get("concept", ""))
        layers = query.get("layers", ["concept", "formula", "example"])
        depth = query.get("depth", "conceptual")
        concept = query.get("concept", "")

        results = {
            "concept": [],
            "formula": [],
            "example": [],
            "misconception": [],
            "narrative": [],
            "metadata": {
                "query_concept": concept,
                "depth": depth,
                "layers_requested": layers
            }
        }

        # 1. Embedding-based retrieval from RAG engine
        try:
            raw_chunks = self.rag_engine.retrieve(
                search_text, cache_id=cache_id, limit=8, layer=3
            )
        except Exception as e:
            print(f"[RETRIEVER] RAG retrieval error: {e}")
            raw_chunks = []

        # 2. Classify chunks into layers
        for chunk in raw_chunks:
            block_type = chunk.get("block_type", "THEORY")
            layer = self._classify_to_layer(block_type)
            if layer in results:
                results[layer].append({
                    "chunk_id": chunk.get("chunk_id", ""),
                    "content": chunk.get("content", ""),
                    "score": chunk.get("weighted_score", 0.0),
                    "breadcrumb": chunk.get("breadcrumb", "")
                })

        # 3. Graph-based retrieval for structured data
        if "formula" in layers:
            graph_formulas = self._get_graph_formulas(concept)
            for f in graph_formulas:
                results["formula"].append({
                    "chunk_id": f"graph_{concept}",
                    "content": f,
                    "score": 1.0,
                    "breadcrumb": "Knowledge Graph"
                })

        if "misconception" in layers:
            misconceptions = self._get_misconceptions(concept)
            for m in misconceptions:
                results["misconception"].append({
                    "chunk_id": f"misconception_{concept}",
                    "content": m,
                    "score": 1.0,
                    "breadcrumb": "Misconception Rules"
                })

        # 4. Depth filtering
        results = self._filter_by_depth(results, depth)

        return results

    def get_context_string(self, retrieval_results, max_length=1500):
        """
        Flatten multi-layer results into a single context string for LLM prompts.
        Prioritizes layers based on what was retrieved.
        """
        parts = []
        priority = ["concept", "formula", "example", "misconception", "narrative"]

        for layer in priority:
            items = retrieval_results.get(layer, [])
            if items:
                parts.append(f"[{layer.upper()}]")
                for item in items[:3]:  # max 3 per layer
                    content = item.get("content", "")[:300]
                    parts.append(content)

        combined = "\n".join(parts)
        return combined[:max_length]

    def _classify_to_layer(self, block_type):
        """Map RAG block types to knowledge layers."""
        mapping = {
            "THEORY": "concept",
            "SUMMARY": "concept",
            "FORMULA_BLOCK": "formula",
            "SOLVED_EXAMPLE": "example",
            "EXERCISE_QUESTIONS": "example",
            "ACTIVITY": "example",
            "TABLE": "concept",
            "FIGURE_CAPTION": "concept",
            "IMAGE_PLACEHOLDER": "concept"
        }
        return mapping.get(block_type, "concept")

    def _get_graph_formulas(self, concept_name):
        """Retrieve formulas from the knowledge graph."""
        formulas = []
        graph_path = "MLKgraph/graphs/science_formula_graph.json"
        if os.path.exists(graph_path):
            try:
                with open(graph_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                # Search through graph for matching formulas
                for node_id, formula_data in data.get("formulas", {}).items():
                    if concept_name.lower() in node_id.lower():
                        primary = formula_data.get("primary", "")
                        if primary:
                            formulas.append(primary)
            except Exception:
                pass
        return formulas

    def _get_misconceptions(self, concept_name):
        """Retrieve misconceptions from rules and dynamic rules."""
        misconceptions = []

        # Static rules
        try:
            from MLKgraph.misconceptions.misconception_rules import MISCONCEPTION_RULES
            for rule in MISCONCEPTION_RULES:
                if concept_name.lower() in rule.get("concept", "").lower():
                    misconceptions.append(
                        f"Common mistake: {rule.get('error', '')} -> Correction: {rule.get('correction', '')}"
                    )
        except Exception:
            pass

        # Dynamic rules
        dynamic_path = "DATA/dynamic_misconceptions.json"
        if os.path.exists(dynamic_path):
            try:
                with open(dynamic_path, "r", encoding="utf-8") as f:
                    dynamic = json.load(f)
                for rules in dynamic.get(concept_name, []):
                    misconceptions.append(
                        f"Learned mistake: {rules.get('error', '')} -> {rules.get('correction', '')}"
                    )
            except Exception:
                pass

        return misconceptions

    def _filter_by_depth(self, results, depth):
        """Filter results based on requested depth level."""
        if depth == "basic":
            # Keep only concept layer and limit content
            for layer in ["formula", "narrative"]:
                results[layer] = results[layer][:1]
            results["example"] = results["example"][:1]
        elif depth == "advanced":
            # Keep everything, add more detail
            pass
        # conceptual depth keeps defaults
        return results


# Singleton
multi_layer_retriever = MultiLayerRetriever()
