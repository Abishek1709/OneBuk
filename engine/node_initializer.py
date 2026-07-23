import json
from engine.db import get_connection

JSON_PATH = "DATA/electric_circuits_graph.json"

def load_json():
    with open(JSON_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

def extract_nodes(data):
    nodes = []
    for subject in data:
        for chapter in data[subject]:
            nodes.extend(data[subject][chapter])
    return nodes

def insert_nodes():
    conn = get_connection()
    cursor = conn.cursor()

    data = load_json()
    nodes = extract_nodes(data)

    for node in nodes:
        cursor.execute("""
        INSERT OR IGNORE INTO nodes (node_id, name, difficulty)
        VALUES (?, ?, ?)
        """, (
            node["id"],
            node["name"],
            node["difficulty"]
        ))

        for dep in node.get("dependencies", []):
            cursor.execute("""
            INSERT OR IGNORE INTO node_dependencies (node_id, depends_on_node_id)
            VALUES (?, ?)
            """, (node["id"], dep))

    conn.commit()
    conn.close()

    print("Nodes inserted successfully.")