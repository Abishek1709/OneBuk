import sqlite3

conn = sqlite3.connect("DATABASE/learning.db")
cursor = conn.cursor()

cursor.execute("""
SELECT * FROM node_dependencies
""")

rows = cursor.fetchall()

print("Dependencies in DB:")
for row in rows:
    print(row)

conn.close()