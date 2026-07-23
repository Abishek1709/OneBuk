import sqlite3
import os

DB_PATH = "DATABASE/learning.db"

def run_migration():
    if not os.path.exists(DB_PATH):
        print(f"Database {DB_PATH} does not exist yet. setup_db.py will initialize it.")
        return

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Columns to add
    new_columns = [
        ("S_t", "REAL DEFAULT 1.0"),
        ("M_t", "REAL DEFAULT 20.0"),
        ("delta_t", "REAL DEFAULT 0.0"),
        ("error_type_vec", "TEXT DEFAULT '[0,0,0,0,0]'"),
        ("lambda_v", "REAL DEFAULT 0.05"),
        ("centrality", "REAL DEFAULT 0.0"),
        ("depth", "INTEGER DEFAULT 0")
    ]

    print("Checking student_node_state columns...")
    cursor.execute("PRAGMA table_info(student_node_state)")
    existing_cols = {row[1] for row in cursor.fetchall()}

    updated = False
    for col_name, col_type in new_columns:
        if col_name not in existing_cols:
            print(f"Adding column {col_name} to student_node_state...")
            cursor.execute(f"ALTER TABLE student_node_state ADD COLUMN {col_name} {col_type}")
            updated = True
        else:
            print(f"Column {col_name} already exists.")

    if updated:
        conn.commit()
        print("Schema migration completed successfully.")
    else:
        print("Schema is already up to date.")

    conn.close()

if __name__ == "__main__":
    run_migration()
