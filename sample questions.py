import sqlite3

conn = sqlite3.connect("DATABASE/database.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS questions (
    question_id INTEGER PRIMARY KEY AUTOINCREMENT,
    node_id TEXT NOT NULL,
    difficulty TEXT NOT NULL,
    question_text TEXT NOT NULL
)
""")

# Sample questions
cursor.execute("""
INSERT INTO questions (node_id, difficulty, question_text)
VALUES
('EC_01','EASY','What is the unit of current?'),
('EC_01','MEDIUM','Calculate the current if voltage is 5V and resistance is 10 Ohms.'),
('EC_02','HARD','Design a series circuit with 3 resistors of given values.'),
('EC_02','REVIEW','Explain the effect of adding a resistor in parallel.')
""")

conn.commit()
conn.close()
print("✅ questions table created and sample questions inserted.")