"""
IAECLS — Graph Version Manager
──────────────────────────────────────────────
Maintains versions of the knowledge graph:
v1 -> Raw Extraction
v2 -> Consolidated
v3 -> Validated & Corrected
"""

import os
import json
import time

VERSION_DIR = "ai_learning_engine/data/versions"

class GraphVersionManager:
    def __init__(self):
        os.makedirs(VERSION_DIR, exist_ok=True)

    def save_version(self, book_id, version_tag, graph_data):
        """
        Saves a specific version of the graph.
        version_tag: 'v1', 'v2', 'v3', or timestamped
        """
        filename = f"{book_id}_{version_tag}_{int(time.time())}.json"
        path = os.path.join(VERSION_DIR, filename)
        
        with open(path, "w", encoding="utf-8") as f:
            json.dump(graph_data, f, indent=2, ensure_ascii=False)
        
        # Also maintain a 'latest' symlink-style file
        latest_path = os.path.join(VERSION_DIR, f"{book_id}_{version_tag}_latest.json")
        with open(latest_path, "w", encoding="utf-8") as f:
            json.dump(graph_data, f, indent=2, ensure_ascii=False)
            
        return path

    def load_version(self, book_id, version_tag):
        latest_path = os.path.join(VERSION_DIR, f"{book_id}_{version_tag}_latest.json")
        if os.path.exists(latest_path):
            with open(latest_path, "r", encoding="utf-8") as f:
                return json.load(f)
        return None

    def compare_versions(self, v_old, v_new):
        """
        Returns a summary of differences between two graph versions.
        """
        # Basic diff logic for demo/debug
        diff = {
            "added_nodes": [],
            "removed_nodes": [],
            "updated_fields": []
        }
        # Comparison logic implementation...
        return diff
