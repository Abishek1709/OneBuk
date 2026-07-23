import math
import datetime
from engine.db import get_connection

# Warm-start decay priors (day^-1)
LAMBDA_PRIORS = {
    "definition_concepts":     0.031,   # slow decay
    "formula_concepts":        0.055,   # moderate decay
    "application_concepts":    0.071,   # faster decay
    "multi_step_concepts":     0.087,   # fastest decay
}

def get_static_decay_prior(node_id, node_name=""):
    name = str(node_name).lower()
    nid = str(node_id).lower()
    
    # Heuristic mapping based on spec
    if "definition" in name or "concept" in name or nid in ["ec_01", "ec_02"]:
        return LAMBDA_PRIORS["definition_concepts"]
    elif "formula" in name or "equation" in name or nid in ["ec_03", "ec_05"]:
        return LAMBDA_PRIORS["formula_concepts"]
    elif "apply" in name or "application" in name or "parallel" in name or "series" in name or nid in ["ec_04", "ec_07"]:
        return LAMBDA_PRIORS["application_concepts"]
    elif "multi" in name or "circuit" in name or nid in ["ec_08", "ec_09", "ec_10"]:
        return LAMBDA_PRIORS["multi_step_concepts"]
    else:
        return 0.05  # Default midpoint prior

def apply_session_decay(student_id, last_session_date_str, today=None):
    """
    Applies Ebbinghaus decay to all student nodes in the database at the session boundary.
    """
    if not today:
        today = datetime.datetime.now()
        
    try:
        last_session_date = datetime.datetime.fromisoformat(last_session_date_str)
    except Exception:
        last_session_date = today - datetime.timedelta(days=1)  # Default to 1 day gap if invalid

    delta_t = (today - last_session_date).total_seconds() / (24 * 3600)  # delta_t in days
    if delta_t <= 0:
        return

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT sns.node_id, sns.S_t, sns.p_learned, sns.lambda_v, n.name
        FROM student_node_state sns
        JOIN nodes n ON sns.node_id = n.node_id
        WHERE sns.student_id = ?
    """, (student_id,))
    
    rows = cursor.fetchall()
    
    for row in rows:
        node_id = row["node_id"]
        S_t_prev = row["S_t"] if row["S_t"] is not None else 1.0
        p_learned = row["p_learned"] or 0.2
        lambda_v = row["lambda_v"] or get_static_decay_prior(node_id, row["name"])
        
        # Apply decay to stability factor: S_t = S_{t-1} * exp(-lambda_v * delta_t)
        new_S_t = S_t_prev * math.exp(-lambda_v * delta_t)
        new_S_t = max(new_S_t, 0.10)  # floor: never fully forget
        
        # Recompute effective mastery: M_t = p_learned * S_t * 100
        new_M_t = p_learned * new_S_t * 100
        new_M_t = max(0.0, min(100.0, new_M_t))
        
        cursor.execute("""
            UPDATE student_node_state
            SET S_t = ?,
                M_t = ?,
                mastery_score = ?,
                delta_t = ?,
                lambda_v = ?,
                last_interaction = ?
            WHERE student_id = ? AND node_id = ?
        """, (
            new_S_t,
            new_M_t,
            new_M_t,
            delta_t,
            lambda_v,
            today.isoformat(),
            student_id,
            node_id
        ))

    conn.commit()
    conn.close()
    print(f"📉 Session decay applied for Student {student_id}. Gap: {delta_t:.2f} days.")

# Backwards compatibility
def apply_skill_decay(last_practiced, current_mastery):
    days_gap = (datetime.datetime.now() - last_practiced).days
    if days_gap > 7:
        decay = (days_gap - 7) * 1.5
        current_mastery -= decay
    return max(0, current_mastery)