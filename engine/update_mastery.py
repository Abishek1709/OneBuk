from engine.db import get_connection
from engine.mistake_engine import apply_mistake
from engine.graph_validator import check_mastery_and_update_status
from engine.graph_validator import check_and_unlock_dependencies
from engine.time_aware_bkt import update_bkt
import datetime

def update_student_mastery(
    student_id,
    node_id,
    correct,
    response_time,
    difficulty,
    confidence_val, # Renamed to avoid shadowed confidence import
    error_type=None
):
    conn = get_connection()
    cursor = conn.cursor()

    # Align with FULL Schema 
    cursor.execute("""
        SELECT mastery_score, attempts, correct_attempts,
               p_learned, memory_stability, status,
               accuracy, avg_response_time, confidence
        FROM student_node_state
        WHERE student_id = ? AND node_id = ?
    """, (student_id, node_id))

    row = cursor.fetchone()

    if not row:
        print("Student node not found.")
        conn.close()
        return

    (
        mastery_score,
        attempts,
        correct_attempts,
        p_learned,
        memory_stability,
        status,
        accuracy,
        avg_time,
        current_confidence
    ) = row

    attempts += 1

    # =========================
    # 🏆 COMPETITIVE SCORING (+4/-1)
    # =========================
    score_change = 4 if correct else -1
    cursor.execute("UPDATE students SET total_score = total_score + ? WHERE student_id = ?", 
                  (score_change, student_id))
    
    # Commit and close to release the DB lock before calling sub-functions
    conn.commit()
    conn.close()

    # =========================
    # 🧠 UPDATE METRICS
    # =========================
    if correct:
        correct_attempts += 1
        current_confidence = min(1.0, current_confidence + 0.05)
    else:
        error_type = error_type or "concept_confusion"
        apply_mistake(student_id, node_id, error_type)
        current_confidence = max(0.0, current_confidence - 0.08)

    accuracy = correct_attempts / attempts
    avg_time = ((avg_time * (attempts - 1)) + response_time) / attempts

    # =====================================================
    # 🔥 CORE: Update BKT (Cognitive Brain)
    # =====================================================
    new_p_learned, new_mem_stability, new_mastery = update_bkt(
        student_id,
        node_id,
        correct
    )

    if new_p_learned is None:
        conn.close()
        return

    # Readiness calculation (Legacy logic compatibility)
    readiness_score = (new_p_learned * 0.7 + current_confidence * 0.3) * 100

    # =====================================================
    # 🎯 STATUS LOGIC
    # =====================================================
    if new_mastery >= 85 and current_confidence >= 0.7:
        status = "MASTERED"
    elif new_mastery >= 50:
        status = "ACTIVE"
    else:
        status = "LOCKED"

    # =====================================================
    # 💾 DATABASE UPDATE (FULL)
    # =====================================================
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE student_node_state
        SET mastery_score = ?,
            M_t = ?,
            readiness_score = ?,
            confidence = ?,
            accuracy = ?,
            attempts = ?,
            correct_attempts = ?,
            avg_response_time = ?,
            p_learned = ?,
            memory_stability = ?,
            S_t = ?,
            status = ?,
            last_practiced = ?
        WHERE student_id = ? AND node_id = ?
    """, (
        new_mastery,
        new_mastery,
        readiness_score,
        current_confidence,
        accuracy,
        attempts,
        correct_attempts,
        avg_time,
        new_p_learned,
        new_mem_stability,
        new_mem_stability,
        status,
        datetime.datetime.now().isoformat(),
        student_id,
        node_id
    ))

    conn.commit()
    conn.close()

    # Trigger UNLOCK logic (Critical for progression)
    check_mastery_and_update_status(student_id, node_id)
    check_and_unlock_dependencies(student_id)

    print(f"🧠 Cognitive Mastery Updated | JEE Score: {'+' if score_change > 0 else ''}{score_change}")
    print(f"Confidence: {round(current_confidence, 2)} | Status: {status}")
    
    return score_change