import math
import datetime
from engine.db import get_connection

def should_review_today(student_id, node_id):
    """
    Spaced repetition: checks if the concept requires review today using decay projections.
    Returns (should_review, urgency)
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT M_t, lambda_v, last_practiced
        FROM student_node_state
        WHERE student_id = ? AND node_id = ?
    """, (student_id, node_id))
    row = cursor.fetchone()
    conn.close()

    if not row:
        return False, "none"

    M_t = row["M_t"] or 20.0
    lambda_v = row["lambda_v"] or 0.05

    # Project mastery 3 days ahead
    M_projected_3days = M_t * math.exp(-lambda_v * 3)

    if M_projected_3days < 60.0 and M_t >= 60.0:
        return True, "soon"
    if M_t < 50.0:
        return True, "now"

    return False, "none"

def schedule_review(student_id, node_id):
    """
    Determines next review time and saves it to student_node_state.
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT M_t, lambda_v, last_practiced
        FROM student_node_state
        WHERE student_id = ? AND node_id = ?
    """, (student_id, node_id))
    row = cursor.fetchone()

    if not row:
        conn.close()
        return None

    M_t = row["M_t"] or 20.0
    lambda_v = row["lambda_v"] or 0.05
    last_practiced_str = row["last_practiced"]
    
    if last_practiced_str:
        last_time = datetime.datetime.fromisoformat(last_practiced_str)
    else:
        last_time = datetime.datetime.now()

    # Dynamic interval: more stable/high mastery concepts have longer review intervals
    # Base interval is scaled inversely by lambda_v
    review_days = 1.0 / max(0.01, lambda_v)
    # Scale by mastery: higher mastery means longer interval
    review_days *= (M_t / 100.0)
    # Clamp to reasonable values [12 hours, 30 days]
    review_days = max(0.5, min(30.0, review_days))

    next_review = last_time + datetime.timedelta(days=review_days)

    cursor.execute("""
        UPDATE student_node_state
        SET next_review_time = ?
        WHERE student_id = ? AND node_id = ?
    """, (next_review.isoformat(), student_id, node_id))

    conn.commit()
    conn.close()

    print("\n🧠 Decay-Driven Review Scheduler")
    print(f"  Mastery (M_t): {M_t:.1f}")
    print(f"  Decay Rate (lambda_v): {lambda_v:.4f}")
    print(f"  Interval: {review_days:.2f} days")
    print(f"  Next Review Scheduled: {next_review.strftime('%Y-%m-%d %H:%M')}")

    return next_review