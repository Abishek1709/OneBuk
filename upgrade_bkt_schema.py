from engine.db import get_connection

conn = get_connection()
cursor = conn.cursor()

# ---- Existing BKT columns ----
try:
    cursor.execute("ALTER TABLE student_node_state ADD COLUMN p_learned REAL DEFAULT 0.2")
except:
    pass

try:
    cursor.execute("ALTER TABLE student_node_state ADD COLUMN p_guess REAL DEFAULT 0.2")
except:
    pass

try:
    cursor.execute("ALTER TABLE student_node_state ADD COLUMN p_slip REAL DEFAULT 0.1")
except:
    pass

try:
    cursor.execute("ALTER TABLE student_node_state ADD COLUMN p_transition REAL DEFAULT 0.15")
except:
    pass

# ---- NEW Time-Aware columns ----
try:
    cursor.execute("ALTER TABLE student_node_state ADD COLUMN decay_lambda REAL DEFAULT 0.001")
except:
    pass

try:
    cursor.execute("ALTER TABLE student_node_state ADD COLUMN last_interaction TEXT")
except:
    pass
cursor.execute("ALTER TABLE student_node_state ADD COLUMN memory_stability REAL DEFAULT 0.5")


conn.commit()
conn.close()

print("✅ Time-Aware BKT schema ready.")