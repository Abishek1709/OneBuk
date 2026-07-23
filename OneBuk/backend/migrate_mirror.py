import sqlite3
import os

def migrate():
    db_path = os.path.join(os.path.dirname(__file__), "onebuk.db")
    print(f"Connecting to database at {db_path}...")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    cursor.execute("PRAGMA table_info(sessions)")
    columns = [col[1] for col in cursor.fetchall()]
    
    if "current_mood" not in columns:
        print("Adding 'current_mood' column to sessions table...")
        cursor.execute("ALTER TABLE sessions ADD COLUMN current_mood TEXT DEFAULT ''")
        conn.commit()
    else:
        print("'current_mood' column already exists.")

    if "learner_dna" not in columns:
        print("Adding 'learner_dna' column to sessions table...")
        cursor.execute("ALTER TABLE sessions ADD COLUMN learner_dna TEXT DEFAULT '{}'")
        conn.commit()
    else:
        print("'learner_dna' column already exists.")
        
    conn.close()
    print("Migration complete.")

if __name__ == "__main__":
    migrate()
