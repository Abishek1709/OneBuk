"""
Phase 7: Database Migration for Cognitive Session Orchestrator.
Adds tables and columns for thinking paths, session modes, and cognitive state snapshots.
"""
import sqlite3


def migrate():
    db_path = r"c:\Users\abish\OneDrive\Desktop\Offline_Ai\OneBuk\backend\onebuk.db"
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    print("Creating thinking_paths table...")
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS thinking_paths (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER NOT NULL,
            student_id INTEGER NOT NULL,
            concept_id TEXT NOT NULL,
            path_data TEXT NOT NULL,
            break_point INTEGER,
            timestamp TEXT DEFAULT (datetime('now'))
        )
    """)

    print("Creating session_cognitive_state table...")
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS session_cognitive_state (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER NOT NULL,
            turn_number INTEGER NOT NULL,
            mode TEXT NOT NULL,
            signals TEXT NOT NULL,
            cognitive_load REAL,
            confidence REAL,
            competence REAL,
            struggle_streak INTEGER DEFAULT 0,
            recovery_type TEXT DEFAULT 'unknown',
            timestamp TEXT DEFAULT (datetime('now'))
        )
    """)

    print("Updating sessions table with CSO columns...")
    cursor.execute("PRAGMA table_info(sessions)")
    columns = [col[1] for col in cursor.fetchall()]

    if "current_mode" not in columns:
        cursor.execute("ALTER TABLE sessions ADD COLUMN current_mode TEXT DEFAULT 'diagnostic'")
    if "turns_in_mode" not in columns:
        cursor.execute("ALTER TABLE sessions ADD COLUMN turns_in_mode INTEGER DEFAULT 0")
    if "struggle_streak" not in columns:
        cursor.execute("ALTER TABLE sessions ADD COLUMN struggle_streak INTEGER DEFAULT 0")
    if "recovery_type" not in columns:
        cursor.execute("ALTER TABLE sessions ADD COLUMN recovery_type TEXT DEFAULT 'unknown'")

    conn.commit()
    conn.close()
    print("Migration V5 (Cognitive Session Orchestrator) Complete.")


if __name__ == "__main__":
    migrate()
