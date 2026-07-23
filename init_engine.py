import sqlite3
import json
import os

DB_PATH = "DATABASE/learning.db"
JSON_PATH = "DATA/electric_circuits.json"

def connect_db():
    return sqlite3.connect(DB_PATH)

def insert_error_types(cursor):
    error_types = [
        ("Concept confusion", -5),
        ("Formula misuse", -7),
        ("Unit error", -4),
        ("Logical error", -6),
        ("Guess attempt", -2),
        ("Repeated mistake", -10)
    ]

    for name, penalty in error_types:
        cursor.execute("""
        INSERT OR IGNORE INTO error_types (name, penalty)
        VALUES (?, ?)
        """, (name, penalty))


def insert_nodes(cursor, nodes):
    for node in nodes:
        cursor.execute("""
        INSERT OR IGNORE INTO nodes 
        (node_id, name, subject, chapter, difficulty, estimated_time)
        VALUES (?, ?, ?, ?, ?, ?)
        """, (
            node["id"],
            node["name"],
            node["subject"],
            node["chapter"],
            node["difficulty"],
            node["estimated_time"]
        ))


def insert_dependencies(cursor, nodes):
    for node in nodes:
        for dep in node.get("dependencies", []):
            cursor.execute("""
            INSERT OR IGNORE INTO dependencies (node_id, depends_on)
            VALUES (?, ?)
            """, (node["id"], dep))


def create_test_user(cursor):
    cursor.execute("""
    INSERT OR IGNORE INTO students (name)
    VALUES (?)
    """, ("Test Student",))


def initialize_progress(cursor):
    cursor.execute("SELECT id FROM students WHERE name = ?", ("Test Student",))
    student_id = cursor.fetchone()[0]

    cursor.execute("SELECT node_id FROM nodes")
    all_nodes = cursor.fetchall()

    for node in all_nodes:
        cursor.execute("""
        INSERT OR IGNORE INTO student_progress
        (student_id, node_id, mastery_score, unlocked)
        VALUES (?, ?, ?, ?)
        """, (student_id, node[0], 0, False))


def load_json():
    with open(JSON_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data


def extract_nodes(data):
    nodes = []
    for subject in data:
        for chapter in data[subject]:
            nodes.extend(data[subject][chapter])
    return nodes


def main():
    print("Initializing Adaptive Engine...")

    conn = connect_db()
    cursor = conn.cursor()

    insert_error_types(cursor)

    data = load_json()
    nodes = extract_nodes(data)

    insert_nodes(cursor, nodes)
    insert_dependencies(cursor, nodes)

    create_test_user(cursor)
    initialize_progress(cursor)

    conn.commit()
    conn.close()

    print("Engine Initialization Complete.")


if __name__ == "__main__":
    main()