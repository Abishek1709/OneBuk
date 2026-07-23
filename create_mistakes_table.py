import sqlite3

# Path to your database
db_path = "DATABASE/database.db"

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Create the student_mistakes table
cursor.execute("""
CREATE TABLE IF NOT EXISTS student_mistakes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    node_id TEXT NOT NULL,
    question_id TEXT,
    mistake_type TEXT,
    timestamp TEXT
)
""")

conn.commit()
conn.close()

print("✅ student_mistakes table created successfully.")