from engine.db import get_connection
from datetime import datetime

def fetch_question(node_id, difficulty, avoid_question_ids=None):
    """
    Fetch a random question for a node at a specific difficulty.
    Avoids repeating questions already attempted if provided.
    """
    import sqlite3
    conn = sqlite3.connect('ai_learning_engine/data/knowledge.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    query = """
        SELECT id,
               question_text,
               answer,
               difficulty
        FROM questions
        WHERE node_id = ?
          AND difficulty = ?
    """

    params = [node_id, difficulty]

    if avoid_question_ids:
        placeholders = ",".join("?" for _ in avoid_question_ids)
        query += f" AND question_id NOT IN ({placeholders})"
        params += avoid_question_ids

    query += " ORDER BY RANDOM() LIMIT 1"

    cursor.execute(query, tuple(params))
    row = cursor.fetchone()
    conn.close()

    if not row:
        return None

    return {
        "question_id": row["id"],
        "question_text": row["question_text"],
        "correct_answer": row["answer"],
        "difficulty": row["difficulty"],
        "node_id": node_id
    }



def select_next_question(student_id, node_id):

    conn = get_connection()
    cursor = conn.cursor()

    # ------------------------
    # Get student cognitive state
    # ------------------------
    cursor.execute("""
        SELECT p_learned, memory_stability, mastery_score
        FROM student_node_state
        WHERE student_id = ? AND node_id = ?
    """, (student_id, node_id))

    row = cursor.fetchone()

    if not row:
        print("Student node not found.")
        conn.close()
        return None

    p_learned, memory_stability, mastery = row

    # ------------------------
    # Cognitive Probability
    # ------------------------
    p_correct = p_learned * memory_stability
    p_wrong = 1 - p_correct

    # ------------------------
    # Learning Gain Model
    # ------------------------
    gain_table = {
        "EASY": 0.05,
        "MEDIUM": 0.10,
        "HARD": 0.15,
        "REVIEW": 0.08
    }

    # ------------------------
    # Expected Gain Calculation
    # ------------------------
    expected_gains = {}
    for difficulty, gain in gain_table.items():
        gain_correct = gain
        gain_wrong = gain * 0.6
        expected_gains[difficulty] = p_correct * gain_correct + p_wrong * gain_wrong

    # ------------------------
    # Select Best Difficulty
    # ------------------------
    best_difficulty = max(expected_gains, key=expected_gains.get)

    # ------------------------
    # Fetch a question for that node and difficulty
    # ------------------------
    print(f"[DEBUG] Fetching question for node: {node_id}")

    import sqlite3
    k_conn = sqlite3.connect('ai_learning_engine/data/knowledge.db')
    k_cursor = k_conn.cursor()

    # ------------------------
    # Fetch a question for that node and difficulty
    # ------------------------
    k_cursor.execute("""
        SELECT id, question_text, answer, difficulty, type
        FROM questions
        WHERE node_id = ? AND difficulty = ?
        ORDER BY RANDOM()
        LIMIT 1
    """, (node_id, best_difficulty))

    question = k_cursor.fetchone()

    # fallback
    if not question:
        # fallback if no question exists for that difficulty
        k_cursor.execute("""
            SELECT id, question_text, answer, difficulty, type
            FROM questions
            WHERE node_id = ?
            ORDER BY RANDOM()
            LIMIT 1
        """, (node_id,))
        question = k_cursor.fetchone()

    k_conn.close()
    conn.close()

    # ------------------------
    # Logging
    # ------------------------
    print("\n🧠 Adaptive Selector V3 Decision")
    print("Knowledge:", round(p_learned, 3))
    print("Memory:", round(memory_stability, 3))
    print("Effective Mastery:", round(p_correct * 100, 2))

    print("\nExpected Gains:")
    for d in expected_gains:
        print(d, ":", round(expected_gains[d], 4))

    print("\n🎯 Selected Difficulty:", best_difficulty)

    if not question:
        return None

    # Return a structured question object
    return {
        "difficulty": question[3] if question else best_difficulty,
        "question_id": question[0] if question else None,
        "question_text": question[1] if question else "No question available",
        "answer": question[2] if question else None,
        "type": question[4] if question else None
    }