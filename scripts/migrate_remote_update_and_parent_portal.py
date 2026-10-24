"""
OneBuk / IAECLS — Migration: Remote Update Platform & Parent Portal Schemas
Idempotently adds update lifecycle and parent access tables to DATABASE/onebuk.db.
"""

import sqlite3
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DB_PATH = ROOT_DIR / "DATABASE" / "onebuk.db"

def run_migration(db_file: Path = DB_PATH):
    print(f"Applying migration to {db_file}...")
    conn = sqlite3.connect(str(db_file))
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA synchronous = NORMAL;")
        cur = conn.cursor()

        # 1. Update Releases
        cur.execute("""
        CREATE TABLE IF NOT EXISTS update_releases (
            release_id TEXT PRIMARY KEY,
            version TEXT NOT NULL,
            channel TEXT DEFAULT 'stable',
            category TEXT NOT NULL,
            published_at TEXT NOT NULL,
            min_supported_version TEXT,
            max_supported_version TEXT,
            supported_hardware TEXT,
            required_disk_mb INTEGER DEFAULT 0,
            artifacts_json TEXT NOT NULL,
            migrations_json TEXT,
            release_notes TEXT,
            manifest_signature TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        """)

        # 2. Update Jobs (Durable State Machine)
        cur.execute("""
        CREATE TABLE IF NOT EXISTS update_jobs (
            job_id TEXT PRIMARY KEY,
            release_id TEXT NOT NULL,
            target_version TEXT NOT NULL,
            state TEXT NOT NULL,
            progress_pct INTEGER DEFAULT 0,
            current_step_description TEXT,
            error_message TEXT,
            backup_path TEXT,
            staging_path TEXT,
            started_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            completed_at DATETIME
        );
        """)

        # 3. Update Events Log
        cur.execute("""
        CREATE TABLE IF NOT EXISTS update_events (
            event_id TEXT PRIMARY KEY,
            job_id TEXT NOT NULL,
            from_state TEXT,
            to_state TEXT NOT NULL,
            message TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        """)

        # 4. Installed Release History
        cur.execute("""
        CREATE TABLE IF NOT EXISTS installed_release_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            release_id TEXT NOT NULL,
            version TEXT NOT NULL,
            category TEXT NOT NULL,
            installed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            previous_version TEXT,
            rollback_performed BOOLEAN DEFAULT 0
        );
        """)

        # 5. Parent Accounts
        cur.execute("""
        CREATE TABLE IF NOT EXISTS parent_accounts (
            parent_id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            display_name TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        """)

        # 6. Parent-Student Relationships
        cur.execute("""
        CREATE TABLE IF NOT EXISTS parent_student_relationships (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            parent_id INTEGER NOT NULL,
            student_id INTEGER NOT NULL,
            permission_level TEXT DEFAULT 'READ_ONLY_REPORTS',
            status TEXT DEFAULT 'ACTIVE',
            paired_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            revoked_at DATETIME,
            FOREIGN KEY (parent_id) REFERENCES parent_accounts(parent_id) ON DELETE CASCADE,
            FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
            UNIQUE(parent_id, student_id)
        );
        """)

        # 7. Parent Sessions
        cur.execute("""
        CREATE TABLE IF NOT EXISTS parent_sessions (
            session_token TEXT PRIMARY KEY,
            parent_id INTEGER NOT NULL,
            client_ip TEXT,
            user_agent TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            expires_at DATETIME NOT NULL,
            is_active BOOLEAN DEFAULT 1,
            FOREIGN KEY (parent_id) REFERENCES parent_accounts(parent_id) ON DELETE CASCADE
        );
        """)

        # 8. Parent Pairing Tokens (High-Entropy, Single-Use, Short Expiry)
        cur.execute("""
        CREATE TABLE IF NOT EXISTS parent_pairing_tokens (
            token TEXT PRIMARY KEY,
            student_id INTEGER NOT NULL,
            created_by_owner BOOLEAN DEFAULT 1,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            expires_at DATETIME NOT NULL,
            used_at DATETIME,
            failed_attempts INTEGER DEFAULT 0,
            is_revoked BOOLEAN DEFAULT 0,
            FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE
        );
        """)

        # 9. Parent Conversations
        cur.execute("""
        CREATE TABLE IF NOT EXISTS parent_conversations (
            conversation_id TEXT PRIMARY KEY,
            parent_id INTEGER NOT NULL,
            student_id INTEGER NOT NULL,
            title TEXT DEFAULT 'Learning Progress Discussion',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (parent_id) REFERENCES parent_accounts(parent_id) ON DELETE CASCADE,
            FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE
        );
        """)

        # 10. Parent Messages
        cur.execute("""
        CREATE TABLE IF NOT EXISTS parent_messages (
            message_id TEXT PRIMARY KEY,
            conversation_id TEXT NOT NULL,
            sender_role TEXT NOT NULL,
            content TEXT NOT NULL,
            evidence_context_json TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (conversation_id) REFERENCES parent_conversations(conversation_id) ON DELETE CASCADE
        );
        """)

        # 11. Parent Access Audit Log
        cur.execute("""
        CREATE TABLE IF NOT EXISTS parent_access_audit (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            parent_id INTEGER,
            student_id INTEGER,
            action TEXT NOT NULL,
            resource TEXT,
            ip_address TEXT,
            success BOOLEAN DEFAULT 1,
            details_json TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        """)

        conn.commit()
        print("Migration applied successfully! 11 tables verified.")
    finally:
        conn.close()

if __name__ == "__main__":
    run_migration()
