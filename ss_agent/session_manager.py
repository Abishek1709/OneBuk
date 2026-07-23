import sqlite3
import json
import os
from datetime import datetime

DB_PATH = "ss_agent/data/ss_agent_sessions.db"

class SessionManager:
    def __init__(self):
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS sessions (
                    session_id TEXT PRIMARY KEY,
                    student_name TEXT,
                    class_level INTEGER,
                    created_at TEXT,
                    last_active TEXT
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS turns (
                    turn_id INTEGER,
                    session_id TEXT,
                    timestamp TEXT,
                    raw_input TEXT,
                    intent_package TEXT,
                    consecutive_repeat_count INTEGER DEFAULT 0,
                    last_clarification_question TEXT,
                    FOREIGN KEY (session_id) REFERENCES sessions(session_id)
                )
            """)

    def create_session(self, session_id, student_name, class_level):
        now = datetime.utcnow().isoformat()
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO sessions VALUES (?, ?, ?, ?, ?)",
                (session_id, student_name, class_level, now, now)
            )

    def log_turn(self, turn_id, session_id, raw_input, intent_package, repeat_count=0, last_clarification=""):
        now = datetime.utcnow().isoformat()
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
                "INSERT INTO turns VALUES (?, ?, ?, ?, ?, ?, ?)",
                (turn_id, session_id, now, raw_input, json.dumps(intent_package), repeat_count, last_clarification)
            )
            conn.execute(
                "UPDATE sessions SET last_active = ? WHERE session_id = ?",
                (now, session_id)
            )

    def get_history(self, session_id, limit=10):
        with sqlite3.connect(DB_PATH) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT * FROM turns WHERE session_id = ? ORDER BY turn_id DESC LIMIT ?",
                (session_id, limit)
            ).fetchall()
            return [dict(r) for r in rows]

    def get_turn_count(self, session_id):
        with sqlite3.connect(DB_PATH) as conn:
            row = conn.execute(
                "SELECT COUNT(*) FROM turns WHERE session_id = ?",
                (session_id,)
            ).fetchone()
            return row[0] if row else 0
