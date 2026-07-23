from engine.db import get_connection

conn = get_connection()
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS questions (

    question_id INTEGER PRIMARY KEY AUTOINCREMENT,

    node_id TEXT,
    difficulty TEXT,

    question_text TEXT,
    correct_answer TEXT,

    concept_tag TEXT
)
""")

conn.commit()
conn.close()

print("✅ questions table created.")