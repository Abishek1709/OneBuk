from engine.update_mastery import update_student_mastery
from engine.db import get_connection

print("=== RUNNING TEST MASTERY UPDATE ===")

update_student_mastery(
    student_id=1,
    node_id="EC_01",
    correct=True,
    response_time=5.2,
    difficulty=1,
    confidence_val=0.6
)

print("=== UPDATE COMPLETE ===\n")

conn = get_connection()
cursor = conn.cursor()

print("===== STUDENTS =====")
cursor.execute("SELECT * FROM students")
for row in cursor.fetchall():
    print(dict(row))

print("\n===== NODES =====")
cursor.execute("SELECT * FROM nodes")
for row in cursor.fetchall():
    print(dict(row))

print("\n===== STUDENT_NODE_STATE =====")
cursor.execute("SELECT * FROM student_node_state")
rows = cursor.fetchall()

if not rows:
    print("No rows found in student_node_state.")
else:
    for row in rows:
        print(dict(row))

conn.close()