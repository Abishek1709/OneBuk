from engine.db import get_connection

conn = get_connection()
cursor = conn.cursor()

cursor.execute("SELECT student_id, node_id FROM student_node_state")

rows = cursor.fetchall()

for r in rows:
    print(r["student_id"], r["node_id"])

conn.close()