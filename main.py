"""
IAECLS — Pipeline Controller (main.py)
──────────────────────────────────────────────
Coordinates the end-to-end Dynamic Knowledge Generation flow.
"""

import os
import sys
import json
import time

# Fix Windows console encoding
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

from engine.llm_engine import llm_engine
from ai_learning_engine.core.knowledge_aggregator import cluster_similar_concepts
from ai_learning_engine.core.knowledge_consolidator import KnowledgeConsolidator
from ai_learning_engine.core.knowledge_validator import KnowledgeValidator
from ai_learning_engine.core.auto_corrector import AutoCorrector
from ai_learning_engine.core.knowledge_cache import KnowledgeCache
from ai_learning_engine.core.graph_version_manager import GraphVersionManager
from ai_learning_engine.core.priority_engine import PriorityEngine

class PipelineController:
    def __init__(self):
        self.consolidator = KnowledgeConsolidator()
        self.validator = KnowledgeValidator()
        self.corrector = AutoCorrector()
        self.cache = KnowledgeCache()
        self.version_manager = GraphVersionManager()
        self.priority_engine = PriorityEngine()

    def generate_on_demand(self, book_id, rag_chunks):
        """
        Runs the full pipeline for a set of textbook chunks.
        """
        print(f"[PIPELINE] Starting Pipeline for Book: {book_id}...")
        
        # 1. Load Cache (Step 1)
        cached_graph = self.cache.load_cached_graph(book_id)
        if cached_graph:
            print("[CACHE] Loaded cached graph. Checking for updates...")
        
        # 2. Extract (Step 2)
        print("[2/9] Dynamic Extraction...")
        extracted_outputs = []
        for chunk in rag_chunks:
            candidates = llm_engine.extract_knowledge_candidates(chunk['content'], chunk['id'])
            if candidates:
                extracted_outputs.append(candidates)
        
        # 3. Aggregate (Step 3)
        print("[3/9] Global Aggregation...")
        aggregated_data = cluster_similar_concepts(extracted_outputs)
        
        # 4. Consolidate (Step 4)
        print("[4/9] Knowledge Consolidation...")
        graph_v2 = self.consolidator.build_global_concept_map(aggregated_data, cache_id=book_id)
        self.version_manager.save_version(book_id, "v2", graph_v2)
        
        # 5. Validate (Step 5)
        print("[5/9] Knowledge Validation...")
        concepts = graph_v2["concepts"]["Dynamic_Subject"][f"Chapter_{book_id}"]
        formulas = graph_v2["formulas"]
        dependencies = graph_v2["dependencies"]
        
        validation_report = self.validator.validate_graph(
            rag_chunks, concepts, formulas, dependencies, {}
        )
        
        # 6. Auto-Correct (Step 6)
        print("[6/9] Auto-Correction...")
        if validation_report["confidence_score"] < 0.9 or validation_report["errors"]:
            graph_v2["dependencies"] = self.corrector.repair_graph(
                concepts, dependencies,
                [e for e in validation_report["errors"] if e["type"] == "cyclic_dependency"]
            )
            
            # Complete missing definitions via LLM
            missing_def_ids = [e["concept_id"] for e in validation_report["errors"]
                               if e["type"] == "missing_definition"]
            if missing_def_ids:
                incomplete = [c for c in concepts if c["id"] in missing_def_ids]
                updates = self.corrector.complete_concept(rag_chunks, incomplete)
                for c in concepts:
                    if c["id"] in updates:
                        c["core_principle"]["scientific_definition"] = updates[c["id"]]
        
        # 7. Assign Confidence & Priority (Step 7)
        print("[7/9] Priority & Confidence Assignment...")
        importance_map = self.priority_engine.calculate_importance(concepts, dependencies, formulas)
        for concept in concepts:
            concept["importance"] = importance_map.get(concept["id"], 0.0)
            
        # 8. Inject & Persistence (Step 8)
        print("[8/9] Persisting Final Graph (v3)...")
        self.version_manager.save_version(book_id, "v3", graph_v2)
        self.cache.save_cache(book_id, graph_v2)
        
        # Save for live application reload
        os.makedirs("DATA", exist_ok=True)
        with open("DATA/dynamic_graph.json", "w", encoding="utf-8") as f:
            json.dump(graph_v2["concepts"], f, indent=2, ensure_ascii=False)
        
        # 9. Debug Dump (Step 9)
        self.generate_debug_dump(book_id, graph_v2, validation_report, self.corrector.correction_log)
        
        print("[OK] Pipeline Complete.")
        return graph_v2

    def generate_debug_dump(self, book_id, graph, validation, logs):
        dump = {
            "book_id": book_id,
            "version": "v3",
            "concepts": graph["concepts"],
            "formulas": graph.get("formulas", {}),
            "dependencies": graph.get("dependencies", {}),
            "validation": validation,
            "corrections": logs
        }
        with open("debug_knowledge_dump.json", "w", encoding="utf-8") as f:
            json.dump(dump, f, indent=2, ensure_ascii=False)

if __name__ == "__main__":
    controller = PipelineController()
    MOCK_CHUNKS = [{"id": "test_1", "content": "Physics is the study of matter and energy. F=ma is Newton's second law."}]
    controller.generate_on_demand("TEST_BOOK", MOCK_CHUNKS)
