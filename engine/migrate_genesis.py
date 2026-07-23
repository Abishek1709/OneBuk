import sqlite3
import os

def migrate_genesis():
    db_path = 'ai_learning_engine/data/student.db'
    if not os.path.exists(db_path):
        print(f"⚠️ Database not found at {db_path}. Skipping migration.")
        return

    conn = sqlite3.connect(db_path)
    try:
        # Check if discovery_status exists
        cursor = conn.execute("PRAGMA table_info(ai_companion_state);")
        cols = [row[1] for row in cursor.fetchall()]
        
        if 'discovery_status' not in cols:
            print("🚀 Migrating ai_companion_state: Adding 'discovery_status' column...")
            conn.execute("ALTER TABLE ai_companion_state ADD COLUMN discovery_status TEXT DEFAULT 'UNKNOWN';")
            conn.commit()
            print("✅ Migration successful.")
        else:
            print("✅ 'discovery_status' column already exists. No migration needed.")
            
    except Exception as e:
        print(f"❌ Migration Error: {e}")
    finally:
        conn.close()

if __name__ == '__main__':
    migrate_genesis()
