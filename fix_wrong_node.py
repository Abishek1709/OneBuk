from engine.db import get_connection

conn = get_connection()
cursor = conn.cursor()

cursor.execute("DELETE FROM student_node_state WHERE node_id = '1'")

conn.commit()
conn.close()

print("Wrong node removed.")