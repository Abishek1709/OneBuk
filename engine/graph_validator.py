from engine.db import get_connection


# ==============================
# 1️⃣ DAG VALIDATION
# ==============================

def validate_dag():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT node_id FROM nodes")
    all_nodes = {row["node_id"] for row in cursor.fetchall()}

    cursor.execute("SELECT node_id, depends_on_node_id FROM node_dependencies")
    edges = cursor.fetchall()

    graph = {}

    for edge in edges:
        node = edge["node_id"]
        dep = edge["depends_on_node_id"]

        if node == dep:
            print(f"❌ Self dependency found: {node}")
            conn.close()
            return

        if dep not in all_nodes:
            print(f"❌ Dependency {dep} not found in nodes table")
            conn.close()
            return

        graph.setdefault(node, []).append(dep)

    visited = set()
    stack = set()

    def dfs(node):
        if node in stack:
            print("❌ Cycle detected in graph!")
            return True
        if node in visited:
            return False

        visited.add(node)
        stack.add(node)

        for neighbor in graph.get(node, []):
            if dfs(neighbor):
                return True

        stack.remove(node)
        return False

    for node in graph:
        if dfs(node):
            conn.close()
            return

    print("✅ Graph is a valid DAG.")
    conn.close()


# ==============================
# 2️⃣ MASTERED CHECK
# ==============================

def check_mastery_and_update_status(student_id, node_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT n.dependency_threshold, s.mastery_score
        FROM nodes n
        JOIN student_node_state s ON n.node_id = s.node_id
        WHERE s.student_id = ? AND s.node_id = ?
    """, (student_id, node_id))

    row = cursor.fetchone()

    if not row:
        conn.close()
        return

    threshold = row["dependency_threshold"]
    mastery = row["mastery_score"]

    if mastery >= threshold:
        cursor.execute("""
            UPDATE student_node_state
            SET status = 'MASTERED'
            WHERE student_id = ? AND node_id = ?
        """, (student_id, node_id))

        print(f"🎯 Node {node_id} marked as MASTERED")

    conn.commit()
    conn.close()


# ==============================
# 3️⃣ UNLOCK NEXT NODES
# ==============================

def check_and_unlock_dependencies(student_id):
    conn = get_connection()
    cursor = conn.cursor()

    # Get all locked nodes
    cursor.execute("""
        SELECT node_id FROM student_node_state
        WHERE student_id = ? AND status = 'LOCKED'
    """, (student_id,))

    locked_nodes = [row["node_id"] for row in cursor.fetchall()]

    for node in locked_nodes:

        # Get its prerequisites
        cursor.execute("""
            SELECT depends_on_node_id
            FROM node_dependencies
            WHERE node_id = ?
        """, (node,))

        dependencies = [row["depends_on_node_id"] for row in cursor.fetchall()]

        if not dependencies:
            continue

        # Check if all dependencies are MASTERED
        all_mastered = True

        for dep in dependencies:
            cursor.execute("""
                SELECT status FROM student_node_state
                WHERE student_id = ? AND node_id = ?
            """, (student_id, dep))

            result = cursor.fetchone()

            if not result or result["status"] != "MASTERED":
                all_mastered = False
                break

        if all_mastered:
            cursor.execute("""
                UPDATE student_node_state
                SET status = 'UNLOCKED'
                WHERE student_id = ? AND node_id = ?
            """, (student_id, node))

            print(f"🔓 Node {node} UNLOCKED")

    conn.commit()
    conn.close()


# ==============================
# RUN DAG CHECK DIRECTLY
# ==============================

if __name__ == "__main__":
    validate_dag()