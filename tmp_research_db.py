import sqlite3
db = 'ai_learning_engine/data/student.db'
conn = sqlite3.connect(db)
cursor = conn.execute("PRAGMA table_info(ai_companion_state);")
cols = [row[1] for row in cursor.fetchall()]
print(f"Columns in ai_companion_state: {cols}")
conn.close()
