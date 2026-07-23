import sqlite3
import datetime
from engine.db import get_connection

# MTE error taxonomy
ERROR_TYPES = {
    "conceptual":    {"weight": 0.25, "delta_M": -25, "recovery_sessions": 3.4},
    "procedural":    {"weight": 0.15, "delta_M": -15, "recovery_sessions": 2.1},
    "computational": {"weight": 0.08, "delta_M": -8,  "recovery_sessions": 1.1},
    "recall":        {"weight": 0.18, "delta_M": -18, "recovery_sessions": 1.8},
    "transfer":      {"weight": 0.20, "delta_M": -20, "recovery_sessions": 2.9},
}

def was_correct_recently(node_id, student_id, days=7):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT last_practiced, correct_attempts
        FROM student_node_state
        WHERE student_id = ? AND node_id = ?
    """, (student_id, node_id))
    row = cursor.fetchone()
    conn.close()
    if row:
        last_practiced = row["last_practiced"]
        correct_attempts = row["correct_attempts"]
        if correct_attempts and correct_attempts > 0 and last_practiced:
            try:
                lp_time = datetime.datetime.fromisoformat(last_practiced)
                if (datetime.datetime.now() - lp_time).days <= days:
                    return True
            except Exception:
                pass
    return False

def classify_error(question, student_response, concept_node_id, student_id=None):
    """
    Returns one of: conceptual | procedural | computational | recall | transfer
    """
    # 1. Recall check
    if student_id and concept_node_id:
        if was_correct_recently(concept_node_id, student_id, days=7):
            return "recall"

    # Analyze the selected option's mistake label
    selected_option = str(student_response).strip().upper()
    mistake_label = ""
    if question and isinstance(question, dict):
        if selected_option == "A":
            mistake_label = question.get("m_a", "")
        elif selected_option == "B":
            mistake_label = question.get("m_b", "")
        elif selected_option == "C":
            mistake_label = question.get("m_c", "")
        elif selected_option == "D":
            mistake_label = question.get("m_d", "")

    mistake_label = str(mistake_label).lower()

    # 2. Computational check
    computational_keywords = [
        "calculation", "arithmetic", "decimal", "exponent", 
        "math", "division", "addition", "subtraction", "scaling"
    ]
    if any(k in mistake_label for k in computational_keywords):
        return "computational"

    # 3. Transfer check: L4/HARD questions or specific scaling/transfer mistakes
    is_transfer = False
    if question and isinstance(question, dict):
        diff = str(question.get("difficulty", "")).upper()
        diff_label = str(question.get("diff", "")).upper()
        if "L4" in diff_label or "HARD" in diff or "transfer" in mistake_label or "scaling_error" in mistake_label:
            is_transfer = True

    if is_transfer:
        return "transfer"

    # 4. Procedural check
    procedural_keywords = ["procedural", "formula", "inverted", "misuse", "unit"]
    if any(k in mistake_label for k in procedural_keywords):
        return "procedural"

    # 5. Conceptual (Default)
    return "conceptual"

def apply_mte_penalty(student_id, node_id, error_type):
    """
    Applies typed penalty to the student's mastery in student_node_state.
    """
    if error_type not in ERROR_TYPES:
        error_type = "conceptual"

    config = ERROR_TYPES[error_type]
    W_e = config["weight"]
    delta_M = config["delta_M"]

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT p_learned, S_t, M_t, error_type_vec, mistake_streak, confidence
        FROM student_node_state
        WHERE student_id = ? AND node_id = ?
    """, (student_id, node_id))
    row = cursor.fetchone()

    if not row:
        print(f"Student node state not found for student_id={student_id}, node_id={node_id}")
        conn.close()
        return

    p_learned = row["p_learned"] or 0.2
    S_t = row["S_t"] or 1.0
    error_type_vec_str = row["error_type_vec"] or "[0,0,0,0,0]"
    mistake_streak = row["mistake_streak"] or 0
    confidence = row["confidence"] or 0.2

    # Parse and update error_type_vec
    try:
        import json
        error_type_vec = json.loads(error_type_vec_str)
    except Exception:
        error_type_vec = [0, 0, 0, 0, 0]

    # Map error_type to index
    error_map = ["conceptual", "procedural", "computational", "recall", "transfer"]
    if error_type in error_map:
        idx = error_map.index(error_type)
        error_type_vec[idx] += 1

    mistake_streak += 1
    # Standard incorrect BKT update formula
    p_guess = 0.2
    p_slip = 0.1
    p_incorrect = 0.5  # default baseline
    standard_posterior = (p_learned * p_slip + (1 - p_learned) * (1 - p_guess)) / p_incorrect
    
    # Typed BKT-compatible update
    new_p_learned = standard_posterior * (1 - W_e)
    new_p_learned = max(0.01, min(0.99, new_p_learned))

    # Apply delta_M to mastery score
    new_M_t = max(0.0, min(100.0, (new_p_learned * S_t * 100) + delta_M))
    new_confidence = max(0.0, confidence - (W_e * 0.5))

    cursor.execute("""
        UPDATE student_node_state
        SET p_learned = ?,
            M_t = ?,
            mastery_score = ?,
            error_type_vec = ?,
            mistake_streak = ?,
            confidence = ?,
            last_interaction = ?
        WHERE student_id = ? AND node_id = ?
    """, (
        new_p_learned,
        new_M_t,
        new_M_t, # keep mastery_score in sync
        json.dumps(error_type_vec),
        mistake_streak,
        new_confidence,
        datetime.datetime.now().isoformat(),
        student_id,
        node_id
    ))

    conn.commit()
    conn.close()

    print(f"MTE Penalty Applied: {error_type} (weight={W_e}, delta_M={delta_M})")
    print(f"New mastery: {new_M_t:.2f}, New p_learned: {new_p_learned:.4f}")

# Backwards compatibility wrapper
def apply_mistake(student_id, node_id, error_type):
    # Map legacy error types to MTE error types if needed
    legacy_map = {
        "concept_confusion": "conceptual",
        "formula_misuse": "procedural",
        "unit_error": "procedural",
        "logical_error": "conceptual",
        "guess_attempt": "computational"
    }
    mte_type = legacy_map.get(error_type, error_type)
    apply_mte_penalty(student_id, node_id, mte_type)