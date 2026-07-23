"""
IAECLS — Knowledge Cache Layer
──────────────────────────────────────────────
Caches extracted chunks and consolidated nodes to avoid recomputation.
"""

import os
import json

CACHE_DIR = "ai_learning_engine/data/cache"

class KnowledgeCache:
    def __init__(self):
        os.makedirs(CACHE_DIR, exist_ok=True)

    def _get_cache_path(self, book_id):
        return os.path.join(CACHE_DIR, f"{book_id}_cache.json")

    def load_cached_graph(self, book_id):
        path = self._get_cache_path(book_id)
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        return None

    def save_cache(self, book_id, graph_data):
        path = self._get_cache_path(book_id)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(graph_data, f, indent=2, ensure_ascii=False)

    def update_partial_graph(self, book_id, concept_id, concept_data):
        graph_data = self.load_cached_graph(book_id)
        if not graph_data:
            return False
            
        # Update logic goes here (simplified for now)
        updated = False
        for node in graph_data.get("concepts", {}).get("Dynamic_Subject", {}).values():
            if isinstance(node, list):
                for i, c in enumerate(node):
                    if c["id"] == concept_id:
                        node[i].update(concept_data)
                        updated = True
                        break
                        
        if updated:
            self.save_cache(book_id, graph_data)
        return updated
