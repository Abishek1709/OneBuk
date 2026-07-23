from engine.db import get_connection

conn = get_connection()
cursor = conn.cursor()

student_id = 1

cursor.execute("SELECT node_id FROM nodes")
nodes = cursor.fetchall()

for node in nodes:
    cursor.execute("""
        INSERT OR IGNORE INTO student_node_state (student_id, node_id)
        VALUES (?, ?)
    """, (student_id, node["node_id"]))

conn.commit()
conn.close()

print("Student node state initialized correctly.")