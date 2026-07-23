from engine.db import get_connection
import math
from datetime import datetime


def update_bkt(student_id, node_id, correct):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT p_learned, p_guess, p_slip, p_transition,
               decay_lambda, last_interaction,
               memory_stability
        FROM student_node_state
        WHERE student_id = ? AND node_id = ?
    """, (student_id, node_id))

    row = cursor.fetchone()

    if not row:
        print("Node not found for BKT update.")
        conn.close()
        return None, None, None

    (
        p_learned,
        p_guess,
        p_slip,
        p_transition,
        decay_lambda,
        last_interaction,
        memory_stability
    ) = row

    # Safety defaults
    p_learned = p_learned or 0.2
    memory_stability = memory_stability or 0.5
    decay_lambda = decay_lambda or 0.001

    now = datetime.now()

    # =====================================================
    # 1️⃣ MEMORY DECAY (only stability decays)
    # =====================================================
    if last_interaction:
        last_time = datetime.fromisoformat(last_interaction)
        time_gap_hours = (now - last_time).total_seconds() / 3600

        memory_stability *= math.exp(-decay_lambda * time_gap_hours)
        memory_stability = max(0.1, min(1.0, memory_stability))

        print(f"⏳ Decay Applied. Gap: {time_gap_hours:.2f} hrs")
        print(f"📉 Decayed memory_stability: {memory_stability:.4f}")

    # =====================================================
    # 2️⃣ Bayesian Update (Knowledge Strength) / TG-NKT GNN Inference
    # =====================================================
    # Calculate typed penalties or updates
    if correct:
        numerator = p_learned * (1 - p_slip)
        denominator = numerator + (1 - p_learned) * p_guess
        posterior = numerator / denominator if denominator != 0 else p_learned
        posterior = posterior + (1 - posterior) * p_transition
        posterior = max(0.01, min(0.99, posterior))
        
        # Reinforcement on memory stability
        memory_stability = min(1.0, memory_stability + 0.02)
        effective_mastery = posterior * memory_stability
        mastery_score = effective_mastery * 100

        # Save standard updates
        cursor.execute("""
            UPDATE student_node_state
            SET p_learned = ?,
                memory_stability = ?,
                mastery_score = ?,
                M_t = ?,
                last_interaction = ?
            WHERE student_id = ? AND node_id = ?
        """, (
            posterior,
            memory_stability,
            mastery_score,
            mastery_score,
            now.isoformat(),
            student_id,
            node_id
        ))
        conn.commit()
    else:
        # Incorrect is handled via mistake type engine (apply_mte_penalty) which has custom penalties
        conn.commit()  # commit decay changes
        from engine.mistake_engine import apply_mte_penalty
        # Default to conceptual if no type is determined yet, but we will classify in update_mastery
        # So we just do a fallback here if not already handled
        apply_mte_penalty(student_id, node_id, "conceptual")
        
    conn.close()

    # Trigger TG-NKT GraphSAGE model propagation inference
    from engine.tgnkt_model import run_tgnkt_inference
    try:
        run_tgnkt_inference(student_id)
    except Exception as e:
        print(f"⚠️ TG-NKT GraphSAGE inference warning: {e}")

    # Fetch final updated values
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT p_learned, S_t, M_t, mastery_score
        FROM student_node_state
        WHERE student_id = ? AND node_id = ?
    """, (student_id, node_id))
    row = cursor.fetchone()
    
    if row:
        posterior = row["p_learned"]
        memory_stability = row["S_t"]
        mastery_score = row["M_t"] if row["M_t"] is not None else row["mastery_score"]
    
    conn.close()

    print("🧠 TG-NKT Knowledge Strength (P_L):", round(posterior, 4))
    print("🧩 TG-NKT Memory Stability (S_t):", round(memory_stability, 4))
    print("🎯 TG-NKT Effective Mastery (M_t):", round(mastery_score, 2))

    # 🔥 CRITICAL: Return values for mastery pipeline
    return posterior, memory_stability, mastery_score