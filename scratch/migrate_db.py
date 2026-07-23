import sqlite3
import os

DB_PATH = "ss_agent/data/ss_agent_sessions.db"

def migrate():
    if not os.path.exists(DB_PATH):
        print("DB not found, skipping migration (it will be created correctly by SessionManager).")
        return

    with sqlite3.connect(DB_PATH) as conn:
        print("Migrating turns table...")
        try:
            conn.execute("ALTER TABLE turns ADD COLUMN consecutive_repeat_count INTEGER DEFAULT 0")
            print("Added consecutive_repeat_count")
        except sqlite3.OperationalError:
            print("consecutive_repeat_count already exists")

        try:
            conn.execute("ALTER TABLE turns ADD COLUMN last_clarification_question TEXT")
            print("Added last_clarification_question")
        except sqlite3.OperationalError:
            print("last_clarification_question already exists")

    print("Migration complete.")

if __name__ == "__main__":
    migrate()
