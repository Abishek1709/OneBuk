"""
IAECLS — Knowledge Consolidation Layer (Phase 2)
──────────────────────────────────────────────
Converts noisy, clustered knowledge candidates into a clean, unified, 
canonical knowledge structure compatible with MultiLayerGraph.
"""

from collections import Counter
from ai_learning_engine.core.knowledge_aggregator import normalize_text

class KnowledgeConsolidator:
    def __init__(self):
        pass

    def _generate_canonical_id(self, name):
        """Creates a stable ID from a canonical name."""
        return normalize_text(name).replace(" ", "_")

    def normalize_concept(self, cluster_name, concept_list, global_formulas, global_examples, global_relationships):
        """
        Normalizes a cluster of extracted concepts into a single canonical node.
        
        Args:
            cluster_name: The raw primary name for the cluster.
            concept_list: List of noisy concept dicts from various chunks.
            global_formulas: Every extracted formula from the chapter.
            global_examples: Every extracted example from the chapter.
            global_relationships: Every extracted relationship from the chapter.
            
        Returns:
            dict: Canonical concept record.
        """
        if not concept_list:
            return None

        # 1. Resolve Definitions
        definitions = [c.get("definition", "").strip() for c in concept_list if c.get("definition")]
        canonical_definition = self.resolve_conflicts(definitions)

        # 2. Extract unique aliases
        all_names = set([c.get("name", "").strip() for c in concept_list if c.get("name")])
        canonical_name = max(all_names, key=len) if all_names else cluster_name
        aliases = list(all_names - {canonical_name})

        # 3. Aggregate types and calculate confidence
        types = [c.get("type", "theory").lower() for c in concept_list if c.get("type")]
        canonical_type = Counter(types).most_common(1)[0][0] if types else "theory"
        
        support_count = len(concept_list)
        sources = list(set([c.get("source_chunk_id") for c in concept_list if c.get("source_chunk_id")]))
        
        # Confidence Scoring: Frequency + Consistency + LLM Certainty
        llm_certainty = sum([c.get("confidence", 0.5) for c in concept_list]) / max(1, len(concept_list))
        frequency_score = min(1.0, support_count / 3.0)
        consistency_score = max(0.2, 1.0 - (len(aliases) * 0.15))
        final_confidence = (llm_certainty + frequency_score + consistency_score) / 3.0

        concept_id = self._generate_canonical_id(canonical_name)

        # 4. Bind Formulas & Real Examples targeting this specific concept
        bound_formulas = []
        for f in global_formulas:
            if f.get("concept_name") in all_names or normalize_text(f.get("concept_name", "")) in normalize_text(canonical_name):
                bound_formulas.append(f.get("equation"))
        
        primary_formula = bound_formulas[0] if bound_formulas else ""

        # 5. Bind Relationships -> Prerequisite Mapping
        dependencies = []
        for rel in global_relationships:
            if rel.get("target") in all_names and rel.get("relation") == "depends_on":
                dependencies.append(self._generate_canonical_id(rel.get("source")))
        
        # Deduplicate dependencies
        dependencies = list(set(dependencies))

        return {
            "id": concept_id,
            "canonical_name": canonical_name,
            "aliases": aliases,
            "definition": canonical_definition,
            "type": canonical_type,
            "confidence": round(final_confidence, 2),
            "support_count": support_count,
            "sources": sources,
            "formula": {"primary": primary_formula} if primary_formula else {},
            "dependencies": dependencies
        }

    def resolve_conflicts(self, strings_list):
        """
        Resolves conflicts by choosing the longest/most descriptive string
        that has the most overlap. In a production AI setting, this would use an LLM
        if frequency voting fails. For deterministic speed, we use length-weighted voting.
        """
        if not strings_list:
            return "Definition not dynamically provided."
        
        counts = Counter(strings_list)
        # Sort by frequency, then by length to favor the most detailed common definition
        best_definition = sorted(counts.keys(), key=lambda x: (counts[x], len(x)), reverse=True)[0]
        return best_definition

    def build_global_concept_map(self, aggregated_data, cache_id="TMP"):
        """
        Converts the raw clustered outputs into the stable MLKGraph JSON format.
        
        Args:
            aggregated_data: Output from cluster_similar_concepts()
            
        Returns:
            dict containing multiple layers: {concepts, dependencies, formulas}
        """
        clusters = aggregated_data.get("concept_clusters", {})
        global_formulas = aggregated_data.get("global_formulas", [])
        global_examples = aggregated_data.get("global_examples", [])
        global_relationships = aggregated_data.get("global_relationships", [])

        # Structure matching MultiLayerGraph format
        graph_output = {
            "concepts": {"Dynamic_Subject": {f"Chapter_{cache_id}": []}},
            "dependencies": {},
            "formulas": {}
        }
        
        chapter_node_list = []

        for cluster_name, concept_list in clusters.items():
            try:
                canonical = self.normalize_concept(
                    cluster_name, concept_list, global_formulas, global_examples, global_relationships
                )
                if not canonical:
                    continue
                
                # Format for MLKgraph
                node = {
                    "id": canonical["id"],
                    "name": canonical["canonical_name"],
                    "subject": "Dynamic_Subject",
                    "chapter": f"Chapter_{cache_id}",
                    "difficulty": min(5, max(1, len(canonical["dependencies"]) + 1)), # Heuristic difficulty
                    "core_principle": {"scientific_definition": canonical["definition"]},
                    "concept_type": canonical["type"],
                    "confidence": canonical["confidence"],
                    "support_count": canonical["support_count"]
                }
                chapter_node_list.append(node)
                
                # Fill dependency layer
                if canonical["dependencies"]:
                    graph_output["dependencies"][canonical["id"]] = canonical["dependencies"]
                
                # Fill formula layer
                if canonical["formula"]:
                    graph_output["formulas"][canonical["id"]] = canonical["formula"]
                    node["formula"] = canonical["formula"]

            except Exception as e:
                print(f"⚠️ Error consolidating concept {cluster_name}: {e}")
                
        # Attach nodes to graph
        graph_output["concepts"]["Dynamic_Subject"][f"Chapter_{cache_id}"] = chapter_node_list
        return graph_output
