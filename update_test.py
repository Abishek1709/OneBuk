import sqlite3

DB_PATH = "DATABASE/learning.db"

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

cursor.execute("""
UPDATE student_node_state
SET mastery_score = 80
WHERE student_id = 1 AND node_id = 'EC_01'
""")

conn.commit()
conn.close()

print("Mastery updated successfully.")