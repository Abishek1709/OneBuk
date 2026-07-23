import sqlite3

print("Starting database creation...")

db_path = "DATABASE/learning.db"
schema_path = "DATABASE/schema.sql"

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# 👇 FIXED LINE HERE
with open(schema_path, "r", encoding="utf-8") as f:
    sql_script = f.read()

cursor.executescript(sql_script)

conn.commit()
conn.close()

print("Database created successfully!")