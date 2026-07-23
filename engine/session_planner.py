from engine.global_memory_queue import get_next_learning_node
from engine.db import get_connection
from engine.review_scheduler import should_review_today

def plan_learning_session(student_id, session_size=4):
    conn = get_connection()
    cursor = conn.cursor()

    session_plan = []
    used_nodes = set()

    # Priority 1: Decay-critical concepts
    cursor.execute("""
        SELECT node_id, status
        FROM student_node_state
        WHERE student_id = ? AND status IN ('MASTERED', 'ACTIVE', 'READY')
    """, (student_id,))
    active_nodes = cursor.fetchall()
    
    for row in active_nodes:
        node_id = row["node_id"]
        need_review, urgency = should_review_today(student_id, node_id)
        if need_review:
            session_plan.append({
                "node": node_id,
                "type": "REVIEW"
            })
            used_nodes.add(node_id)
            if len(session_plan) >= session_size:
                break

    # Fill remaining slots with adaptive sequence
    attempts = 0
    max_attempts = 20
    while len(session_plan) < session_size and attempts < max_attempts:
        node = get_next_learning_node(student_id, ignore_nodes=used_nodes)
        attempts += 1

        if not node:
            break

        used_nodes.add(node)

        cursor.execute("""
            SELECT status
            FROM student_node_state
            WHERE student_id = ? AND node_id = ?
        """, (student_id, node))

        row = cursor.fetchone()
        if not row:
            continue

        status = row["status"]
        if status == "MASTERED":
            task_type = "REVIEW"
        elif status == "READY":
            task_type = "PRACTICE"
        elif status == "UNLOCKED":
            task_type = "NEW"
        else:
            task_type = "REINFORCEMENT"

        session_plan.append({
            "node": node,
            "type": task_type
        })

    conn.close()

    print("\n🧠 Decay-Driven Learning Session Plan")
    for i, step in enumerate(session_plan, 1):
        print(f"{i}. {step['node']} → {step['type']}")

    return session_plan