from engine.db import get_connection
import datetime


def insert_dummy_student_node():
    conn = get_connection()
    cursor = conn.cursor()

    # Check if record already exists
    cursor.execute("""
        SELECT * FROM student_node_state
        WHERE student_id = ? AND node_id = ?
    """, (1, 1))

    existing = cursor.fetchone()

    if existing:
        print("Dummy data already exists.")
        conn.close()
        return

    # Insert dummy row
    cursor.execute("""
        INSERT INTO student_node_state (
            student_id,
            node_id,
            mastery_score,
            accuracy,
            attempts,
            avg_response_time,
            mistake_streak,
            correct_attempts,
            last_practiced
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        1,                  # student_id
        1,                  # node_id
        0.0,                # mastery_score
        0.0,                # accuracy
        0,                  # attempts
        0.0,                # avg_response_time
        0,                  # mistake_streak
        0,                  # correct_attempts
        datetime.datetime.now().isoformat()
    ))

    conn.commit()
    conn.close()

    print("Dummy data inserted successfully.")


if __name__ == "__main__":
    insert_dummy_student_node()