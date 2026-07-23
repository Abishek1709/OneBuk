import sqlite3
import json
import os
import sys
import codecs

# Force stdout to replace unmappable characters
try:
    sys.stdout.reconfigure(errors='replace')
except AttributeError:
    sys.stdout = codecs.getwriter(sys.stdout.encoding)(sys.stdout.detach(), errors='replace')

def export_full_knowledge():
    print("[EXPORT] Starting Knowledge Export...")
    
    data_dump = {
        "metadata": {
            "export_time": None,
            "source": "IAECLS Phase 2 Debugger"
        },
        "rag_chunks": [],
        "synthesized_graph": {},
        "learned_misconceptions": {}
    }

    # 1. Export RAG Chunks from Database
    db_path = "ai_learning_engine/data/knowledge.db"
    if os.path.exists(db_path):
        try:
            conn = sqlite3.connect(db_path)
            conn.row_factory = sqlite3.Row
            rows = conn.execute("SELECT chunk_id, block_type, breadcrumb, content FROM textbook_memory").fetchall()
            data_dump["rag_chunks"] = [dict(r) for r in rows]
            print(f"[*] Exported {len(rows)} RAG chunks.")
            conn.close()
        except Exception as e:
            print(f"[ERROR] Exporting RAG: {e}")
    else:
        print("[!] knowledge.db not found.")

    # 2. Export Synthesized Graph
    graph_path = "DATA/dynamic_graph.json"
    if os.path.exists(graph_path):
        try:
            with open(graph_path, "r", encoding="utf-8") as f:
                data_dump["synthesized_graph"] = json.load(f)
            print("[*] Exported Dynamic Knowledge Graph.")
        except Exception as e:
            print(f"[ERROR] Exporting Graph: {e}")

    # 3. Export Learned Misconceptions
    mis_path = "DATA/dynamic_misconceptions.json"
    if os.path.exists(mis_path):
        try:
            with open(mis_path, "r", encoding="utf-8") as f:
                data_dump["learned_misconceptions"] = json.load(f)
            print("[*] Exported Learned Misconceptions.")
        except Exception as e:
            print(f"[ERROR] Exporting Misconceptions: {e}")

    # 4. Save to Final File
    output_file = "debug_knowledge_dump.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(data_dump, f, indent=2)
    
    print(f"\n[SUCCESS] Full brain state saved to: {os.path.abspath(output_file)}")

if __name__ == "__main__":
    export_full_knowledge()
