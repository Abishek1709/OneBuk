import sqlite3

DB_PATH = "ai_learning_engine/data/knowledge.db"

def init_db():

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS concepts (
        id INTEGER PRIMARY KEY,
        concept TEXT,
        type TEXT
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS questions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        node_id TEXT,
        question_text TEXT,
        difficulty TEXT,
        answer TEXT,
        type TEXT
    )
    """)

    conn.commit()
    conn.close()


def insert_concepts(primitives):

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    for p in primitives:

        c.execute(
            "INSERT INTO concepts(concept,type) VALUES (?,?)",
            (p["concept"], p["type"])
        )

    conn.commit()
    conn.close()