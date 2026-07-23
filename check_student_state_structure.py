import sqlite3
import os

db_path = "DATABASE/learning.db"

print("Looking at DB:", os.path.abspath(db_path))

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

print("\nAll Tables:")
cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
for row in cursor.fetchall():
    print(row)

print("\nstudent_node_state structure:")
cursor.execute("PRAGMA table_info(student_node_state);")
rows = cursor.fetchall()

if not rows:
    print("Table not found.")
else:
    for row in rows:
        print(row)

conn.close()