from engine.db import get_connection
from datetime import datetime


def get_next_learning_node(student_id, ignore_nodes=None):
    if ignore_nodes is None:
        ignore_nodes = set()

    conn = get_connection()
    cursor = conn.cursor()
    
    # Query with NOT IN to avoid using nodes already in the session
    placeholders = ','.join('?' for _ in ignore_nodes)
    query = f"""
        SELECT node_id,
               p_learned,
               memory_stability,
               mastery_score,
               status,
               next_review_time
        FROM student_node_state
        WHERE student_id = ? AND status != 'LOCKED'
        {"AND node_id NOT IN (" + placeholders + ")" if ignore_nodes else ""}
    """
    params = [student_id] + list(ignore_nodes)
    
    cursor.execute(query, params)

    rows = cursor.fetchall()

    if not rows:
        print("❌ No nodes found for student.")
        conn.close()
        return None

    now = datetime.now()

    review_nodes = []
    practice_nodes = []
    new_nodes = []

    print("\n🔍 Debug: Node States")
    print("----------------------------")

    for row in rows:

        node_id = row["node_id"]
        p_learned = row["p_learned"] or 0
        memory = row["memory_stability"] or 0
        mastery = row["mastery_score"] or 0
        status = row["status"]
        review_time = row["next_review_time"]

        print(f"Node: {node_id} | Status: {status} | Mastery: {mastery} | Review: {review_time}")

        # -------------------------
        # REVIEW NODES
        # -------------------------
        if review_time:
            try:
                review_dt = datetime.fromisoformat(review_time)

                if review_dt <= now:
                    review_nodes.append((node_id, memory))

            except Exception as e:
                print(f"⚠️ Invalid review_time for node {node_id}: {review_time}")

        # -------------------------
        # PRACTICE NODES
        # -------------------------
        if status == "ACTIVE":
            practice_nodes.append((node_id, mastery))

        # -------------------------
        # NEW LEARNING
        # -------------------------
        if status == "UNLOCKED" and mastery < 30:
            new_nodes.append((node_id, mastery))

    conn.close()

    # -------------------------
    # PRIORITY SELECTION
    # -------------------------

    # 1️⃣ REVIEW FIRST
    if review_nodes:
        review_nodes.sort(key=lambda x: x[1])  # lowest memory first
        selected = review_nodes[0][0]

        print("\n🧠 Global Queue Decision")
        print("Type: REVIEW")
        print("Node:", selected)

        return selected

    # 2️⃣ PRACTICE NEXT
    if practice_nodes:
        practice_nodes.sort(key=lambda x: x[1])  # lowest mastery first
        selected = practice_nodes[0][0]

        print("\n🧠 Global Queue Decision")
        print("Type: PRACTICE")
        print("Node:", selected)

        return selected

    # 3️⃣ NEW LEARNING
    if new_nodes:
        new_nodes.sort(key=lambda x: x[1])  # lowest mastery first
        selected = new_nodes[0][0]

        print("\n🧠 Global Queue Decision")
        print("Type: NEW LEARNING")
        print("Node:", selected)

        return selected

    # -------------------------
    # ⚠️ FALLBACK (CRITICAL FIX)
    # -------------------------
    print("\n⚠️ No ideal node found — selecting weakest node as fallback")

    try:
        rows_sorted = sorted(rows, key=lambda r: r["mastery_score"] or 0)
        selected = rows_sorted[0]["node_id"]

        print("🧠 Fallback Node:", selected)

        return selected

    except Exception as e:
        print("❌ Fallback failed:", str(e))
        return None