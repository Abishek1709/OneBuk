import sqlite3

conn = sqlite3.connect("ai_learning_engine/data/knowledge.db")
cursor = conn.cursor()

print("\n📊 Questions per node:")
cursor.execute("SELECT node_id, COUNT(*) FROM questions GROUP BY node_id")
for row in cursor.fetchall():
    print(row)

print("\n📊 Difficulty distribution:")
cursor.execute("""
SELECT node_id, difficulty, COUNT(*)
FROM questions
GROUP BY node_id, difficulty
""")
for row in cursor.fetchall():
    print(row)

conn.close()