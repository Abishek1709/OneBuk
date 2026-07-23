from engine.db import get_connection

conn = get_connection()
cursor = conn.cursor()

cursor.execute("SELECT student_id, node_id FROM student_node_state LIMIT 1")
row = cursor.fetchone()
conn.close()

student_id, node_id = row

from engine.update_mastery import update_student_mastery

update_student_mastery(
    student_id,
    node_id,
    True,
    10,
    0.6,
    0.8
)