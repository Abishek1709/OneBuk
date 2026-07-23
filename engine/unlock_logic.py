from engine.db import get_connection
from engine.readiness_engine import calculate_readiness


MASTERY_THRESHOLD = 50
CONFIDENCE_THRESHOLD = 0.6
MAX_MISTAKE_STREAK = 3
READINESS_THRESHOLD = 50


# -----------------------------------------
# MASTERED CHECK
# -----------------------------------------

def check_mastery_and_update_status(student_id, node_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT mastery_score, confidence, status
        FROM student_node_state
        WHERE student_id = ? AND node_id = ?
    """, (student_id, node_id))

    state = cursor.fetchone()
    if not state:
        conn.close()
        return

    mastery = state["mastery_score"]
    confidence = state["confidence"]
    current_status = state["status"]

    if (
        mastery >= MASTERY_THRESHOLD and
        confidence >= CONFIDENCE_THRESHOLD and
        current_status != "MASTERED"
    ):
        cursor.execute("""
            UPDATE student_node_state
            SET status = 'MASTERED'
            WHERE student_id = ? AND node_id = ?
        """, (student_id, node_id))

        print(f"{node_id} marked as MASTERED")

    conn.commit()
    conn.close()


# -----------------------------------------
# RECURSIVE DEPENDENCY FETCH
# -----------------------------------------

def get_all_dependencies(cursor, node_id, visited=None):
    if visited is None:
        visited = set()

    cursor.execute("""
        SELECT depends_on_node_id
        FROM node_dependencies
        WHERE node_id = ?
    """, (node_id,))

    deps = cursor.fetchall()

    for dep in deps:
        dep_id = dep["depends_on_node_id"]
        if dep_id not in visited:
            visited.add(dep_id)
            get_all_dependencies(cursor, dep_id, visited)

    return visited


# -----------------------------------------
# UNLOCK ENGINE
# -----------------------------------------

def check_and_unlock_dependencies(student_id):
    conn = get_connection()
    cursor = conn.cursor()

    # Fetch all nodes
    cursor.execute("""
        SELECT node_id, status
        FROM student_node_state
        WHERE student_id = ?
    """, (student_id,))

    nodes = cursor.fetchall()

    for row in nodes:
        node_id = row["node_id"]
        current_status = row["status"]

        if current_status in ("ACTIVE", "MASTERED"):
            continue  # Skip already usable nodes

        # Get full dependency chain
        dependencies = get_all_dependencies(cursor, node_id)

        # 🚀 ROOT NODE CASE (no dependencies)
        if not dependencies:
            cursor.execute("""
                UPDATE student_node_state
                SET status = 'ACTIVE'
                WHERE student_id = ? AND node_id = ?
            """, (student_id, node_id))

            print(f"{node_id} activated (root node)")
            continue

        unlock = True
        dependency_masteries = []

        # Check all dependency layers
        for dep_id in dependencies:
            cursor.execute("""
                SELECT mastery_score, confidence, mistake_streak
                FROM student_node_state
                WHERE student_id = ? AND node_id = ?
            """, (student_id, dep_id))

            dep_state = cursor.fetchone()

            if not dep_state:
                unlock = False
                break

            mastery = dep_state["mastery_score"]
            dependency_masteries.append(mastery)
            confidence = dep_state["confidence"]
            mistake_streak = dep_state["mistake_streak"]

            if mastery < MASTERY_THRESHOLD:
                unlock = False
                print(f"{dep_id} mastery too low")
                break

            if confidence < CONFIDENCE_THRESHOLD:
                unlock = False
                print(f"{dep_id} confidence too low")
                break

            if mistake_streak >= MAX_MISTAKE_STREAK:
                unlock = False
                print(f"{dep_id} blocked due to mistake streak")
                break

        # Calculate readiness
        readiness = calculate_readiness(dependency_masteries)

        cursor.execute("""
            UPDATE student_node_state
            SET readiness_score = ?
            WHERE student_id = ? AND node_id = ?
        """, (readiness, student_id, node_id))

        if unlock and readiness >= READINESS_THRESHOLD:
            cursor.execute("""
                UPDATE student_node_state
                SET status = 'ACTIVE'
                WHERE student_id = ? AND node_id = ?
            """, (student_id, node_id))

            print(f"{node_id} unlocked for student {student_id}")

    conn.commit()
    conn.close()