from engine.db import get_connection


def create_student(name, age=None):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO students (name, age)
        VALUES (?, ?)
    """, (name, age))

    student_id = cursor.lastrowid

    conn.commit()
    conn.close()

    print(f"Student created with ID: {student_id}")
    return student_id


def initialize_student_nodes(student_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT node_id FROM nodes")
    nodes = cursor.fetchall()

    for node in nodes:
        node_id = node["node_id"]

        cursor.execute("""
            SELECT COUNT(*) as dep_count
            FROM node_dependencies
            WHERE node_id = ?
        """, (node_id,))

        dep_count = cursor.fetchone()["dep_count"]

        status = "ACTIVE" if dep_count == 0 else "LOCKED"

        cursor.execute("""
            INSERT INTO student_node_state
            (student_id, node_id, status)
            VALUES (?, ?, ?)
        """, (student_id, node_id, status))

    conn.commit()
    conn.close()

    print("Student node states initialized.")