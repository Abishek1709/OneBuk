import sqlite3

def migrate():
    conn = sqlite3.connect(r"c:\Users\abish\OneDrive\Desktop\Offline_Ai\OneBuk\backend\onebuk.db")
    cursor = conn.cursor()
    
    # Check if last_signals exists
    cursor.execute("PRAGMA table_info(sessions)")
    columns = [col[1] for col in cursor.fetchall()]
    
    if "last_signals" not in columns:
        print("Adding last_signals column to sessions table...")
        cursor.execute("ALTER TABLE sessions ADD COLUMN last_signals TEXT")
        conn.commit()
        print("Success.")
    else:
        print("Column already exists.")
    
    conn.close()

if __name__ == "__main__":
    migrate()
