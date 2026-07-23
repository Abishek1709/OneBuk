from engine.db import get_connection


def initialize_student_nodes(student_id):
    conn = get_connection()
    cursor = conn.cursor()

    print("Initializing student node states...")

    # Get all nodes
    cursor.execute("SELECT node_id FROM nodes")
    nodes = cursor.fetchall()

    for node in nodes:
        node_id = node["node_id"]

        status = "LOCKED"

        # First node starts ACTIVE
        if node_id == "EC_01":
            status = "ACTIVE"

        cursor.execute("""
            INSERT OR REPLACE INTO student_node_state
            (student_id, node_id, status)
            VALUES (?, ?, ?)
        """, (student_id, node_id, status))

    conn.commit()
    conn.close()

    print("Initialization complete.")