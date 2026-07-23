import sqlite3
import json
import os

db_path = r"c:\Users\abish\OneDrive\Desktop\Offline_Ai\database.db"
graph_json_path = r"c:\Users\abish\OneDrive\Desktop\Offline_Ai\MLKgraph\teaching\physics_graph.json" # wait, let's look for where the graph json is

print("Checking db_path:", db_path)
if os.path.exists(db_path):
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        print("Tables in DB:", tables)
        
        # Check student nodes count
        for table in tables:
            tname = table[0]
            try:
                cursor.execute(f"SELECT COUNT(*) FROM {tname}")
                count = cursor.fetchone()[0]
                print(f"Table '{tname}' has {count} rows")
            except Exception as e:
                pass
                
        # If there's a dynamic_nodes table or concept table, print some rows
        if ('dynamic_nodes',) in tables:
            cursor.execute("SELECT id, label, category FROM dynamic_nodes LIMIT 30")
            nodes = cursor.fetchall()
            print("Dynamic Nodes sample:")
            for n in nodes:
                print(" -", n)
        elif ('nodes',) in tables:
            cursor.execute("SELECT id, label FROM nodes LIMIT 30")
            nodes = cursor.fetchall()
            print("Nodes sample:")
            for n in nodes:
                print(" -", n)
        conn.close()
    except Exception as e:
        print("DB check error:", e)
else:
    print("Database file does not exist at this path.")

# Check for JSON files in RAG_DATA or other concept graph data
print("\nScanning for graph JSON data:")
for root, dirs, files in os.walk(r"c:\Users\abish\OneDrive\Desktop\Offline_Ai"):
    if any(p in root for p in [".git", ".venv", "ai_env", "scratch"]):
        continue
    for file in files:
        if "graph" in file.lower() and file.endswith(".json"):
            path = os.path.join(root, file)
            print("Found graph json:", path)
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, dict):
                        print(f"  Keys: {list(data.keys())}")
                        if "nodes" in data:
                            print(f"  Nodes count: {len(data['nodes'])}")
                            print("  First 5 nodes:")
                            for n in data['nodes'][:5]:
                                print("   -", n.get('id'), ":", n.get('label'))
            except Exception as e:
                print("  Error reading graph json:", e)
