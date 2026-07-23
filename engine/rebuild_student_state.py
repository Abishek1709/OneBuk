from engine.db import get_connection


def rebuild_student_node_state():
    conn = get_connection()
    cursor = conn.cursor()

    print("Rebuilding student_node_state table...")

    # Drop old table
    cursor.execute("DROP TABLE IF EXISTS student_node_state")

    # Create upgraded intelligent table
    cursor.execute("""
        CREATE TABLE student_node_state (
            student_id INTEGER,
            node_id TEXT,

            mastery_score REAL DEFAULT 0,
            confidence REAL DEFAULT 0.5,
            accuracy REAL DEFAULT 0,
            attempts INTEGER DEFAULT 0,
            avg_response_time REAL DEFAULT 0,
            total_time_spent REAL DEFAULT 0,
            correct_attempts INTEGER DEFAULT 0,

            mistake_streak INTEGER DEFAULT 0,
            last_practiced TIMESTAMP,

            readiness_score REAL DEFAULT 0,

            status TEXT DEFAULT 'LOCKED',

            PRIMARY KEY (student_id, node_id)
        )
    """)

    conn.commit()
    conn.close()

    print("student_node_state rebuilt successfully.")


if __name__ == "__main__":
    rebuild_student_node_state()