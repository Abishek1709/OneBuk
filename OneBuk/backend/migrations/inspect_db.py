import sqlite3
db_path = r"c:\Users\abish\OneDrive\Desktop\Offline_Ai\OneBuk\backend\onebuk.db"
conn = sqlite3.connect(db_path)
cursor = conn.cursor()
cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
print("Tables:", cursor.fetchall())
for table in ["sessions", "dynamic_nodes", "dynamic_edges"]:
    print(f"\nSchema for {table}:")
    cursor.execute(f"PRAGMA table_info({table})")
    print(cursor.fetchall())
conn.close()
