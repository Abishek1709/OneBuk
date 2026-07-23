import sqlite3
import os

def migrate():
    db_path = r"c:\Users\abish\OneDrive\Desktop\Offline_Ai\OneBuk\backend\onebuk.db"
    if not os.path.exists(db_path):
        print(f"Error: DB not found at {db_path}")
        return

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Check if cognitive_profile exists in sessions
    cursor.execute("PRAGMA table_info(sessions)")
    columns = [col[1] for col in cursor.fetchall()]
    
    if "cognitive_profile" not in columns:
        print("Adding cognitive_profile column to sessions table...")
        cursor.execute("ALTER TABLE sessions ADD COLUMN cognitive_profile TEXT")
        conn.commit()
        print("Success.")
    else:
        print("cognitive_profile already exists.")

    # Check if edge_type exists in dynamic_edges
    cursor.execute("PRAGMA table_info(dynamic_edges)")
    columns = [col[1] for col in cursor.fetchall()]
    if "edge_type" not in columns:
        print("Adding edge_type column to dynamic_edges table...")
        cursor.execute("ALTER TABLE dynamic_edges ADD COLUMN edge_type TEXT")
        conn.commit()
        print("Success.")

    conn.close()

if __name__ == "__main__":
    migrate()
