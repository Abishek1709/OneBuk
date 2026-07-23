import sqlite3
import os

def migrate():
    db_path = r"c:\Users\abish\OneDrive\Desktop\Offline_Ai\OneBuk\backend\onebuk.db"
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    print("Creating learning_events table...")
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS learning_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            concept_id TEXT NOT NULL,
            event_type TEXT NOT NULL, -- 'success', 'struggle', 'retry', 'recovery'
            value REAL,
            duration INTEGER, -- seconds
            timestamp TEXT DEFAULT (datetime('now'))
        )
    """)

    print("Creating cognitive_history table...")
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS cognitive_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            concept_id TEXT NOT NULL,
            profile TEXT NOT NULL, -- JSON
            timestamp TEXT DEFAULT (datetime('now'))
        )
    """)

    print("Updating mastery table...")
    cursor.execute("PRAGMA table_info(mastery)")
    columns = [col[1] for col in cursor.fetchall()]
    
    if "cognitive_profile" not in columns:
        cursor.execute("ALTER TABLE mastery ADD COLUMN cognitive_profile TEXT")
    if "stability_index" not in columns:
        cursor.execute("ALTER TABLE mastery ADD COLUMN stability_index REAL DEFAULT 1.0")
    if "instability_risk" not in columns:
        cursor.execute("ALTER TABLE mastery ADD COLUMN instability_risk REAL DEFAULT 0.0")
    if "last_decay_at" not in columns:
        cursor.execute("ALTER TABLE mastery ADD COLUMN last_decay_at TEXT DEFAULT (datetime('now'))")

    conn.commit()
    conn.close()
    print("Migration V4 Complete.")

if __name__ == "__main__":
    migrate()
