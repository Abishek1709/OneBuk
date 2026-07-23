from engine.db import get_connection

conn = get_connection()
cursor = conn.cursor()

cursor.execute("""
ALTER TABLE student_node_state
ADD COLUMN next_review_time TEXT
""")

conn.commit()
conn.close()

print("✅ next_review_time column added successfully.")