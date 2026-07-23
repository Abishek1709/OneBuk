"""
IAECLS — MCQ & Competitive Scoring Database Setup (FULL COGNITIVE SCHEMA)
Wipes and initializes learning.db and knowledge.db with all required columns for 
MCQ, BKT, and Unlock Logic engines.
"""

import sqlite3
import json
import os

LEARNING_DB  = "DATABASE/learning.db"
KNOWLEDGE_DB = "ai_learning_engine/data/knowledge.db"
GRAPH_JSON   = "DATA/electric_circuits_graph.json"
QUESTIONS_JSON = "DATA/seed_questions.json"

# ─────────────────────────────────────────
# 1. LEARNING DB SCHEMA (FULLY COMPATIBLE)
# ─────────────────────────────────────────

LEARNING_SCHEMA = """
PRAGMA foreign_keys = OFF;

DROP TABLE IF EXISTS student_node_state;
DROP TABLE IF EXISTS node_dependencies;
DROP TABLE IF EXISTS nodes;
DROP TABLE IF EXISTS students;

PRAGMA foreign_keys = ON;

CREATE TABLE students (
    student_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name         TEXT NOT NULL,
    total_score  INTEGER DEFAULT 0,
    age          INTEGER,
    created_at   DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE nodes (
    node_id              TEXT PRIMARY KEY,
    name                 TEXT NOT NULL,
    difficulty           INTEGER,
    dependency_threshold REAL DEFAULT 80.0
);

CREATE TABLE node_dependencies (
    node_id             TEXT,
    depends_on_node_id  TEXT,
    PRIMARY KEY (node_id, depends_on_node_id),
    FOREIGN KEY (node_id) REFERENCES nodes(node_id)
);

CREATE TABLE student_node_state (
    student_id       INTEGER,
    node_id          TEXT,
    
    -- AI / BKT Columns (RESTORED)
    mastery_score    REAL  DEFAULT 0,
    readiness_score  REAL  DEFAULT 0,
    confidence       REAL  DEFAULT 0.2,
    p_learned        REAL  DEFAULT 0.2,
    p_guess          REAL  DEFAULT 0.2,
    p_slip           REAL  DEFAULT 0.1,
    p_transition     REAL  DEFAULT 0.1,
    memory_stability REAL  DEFAULT 0.5,
    decay_lambda     REAL  DEFAULT 0.001,
    
    -- TG-NKT Columns
    S_t              REAL  DEFAULT 1.0,
    M_t              REAL  DEFAULT 20.0,
    delta_t          REAL  DEFAULT 0.0,
    error_type_vec   TEXT  DEFAULT '[0,0,0,0,0]',
    lambda_v         REAL  DEFAULT 0.05,
    centrality       REAL  DEFAULT 0.0,
    depth            INTEGER DEFAULT 0,
    
    -- Stats & Metadata (RESTORED)
    accuracy         REAL  DEFAULT 0,
    avg_response_time REAL DEFAULT 0,
    mistake_streak   INTEGER DEFAULT 0,
    attempts         INTEGER DEFAULT 0,
    correct_attempts INTEGER DEFAULT 0,
    status           TEXT  DEFAULT 'LOCKED',
    
    -- Time Tracking
    last_interaction      TEXT,
    last_attempt_timestamp TEXT,
    last_practiced        TEXT,
    next_review_time      TEXT,
    
    PRIMARY KEY (student_id, node_id),
    FOREIGN KEY (student_id) REFERENCES students(student_id),
    FOREIGN KEY (node_id)    REFERENCES nodes(node_id)
);

CREATE TABLE IF NOT EXISTS student_micro_understandings (
    student_id          INTEGER,
    node_id             TEXT,
    skill_key           TEXT,
    score               REAL DEFAULT 0.5,
    last_updated        TEXT,
    PRIMARY KEY (student_id, node_id, skill_key),
    FOREIGN KEY (student_id, node_id) REFERENCES student_node_state(student_id, node_id)
);
"""

# ─────────────────────────────────────────
# 2. KNOWLEDGE DB SCHEMA (MCQ) - Remains the same
# ─────────────────────────────────────────

KNOWLEDGE_SCHEMA = """
DROP TABLE IF EXISTS questions;
CREATE TABLE questions (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    node_id       TEXT NOT NULL,
    question_text TEXT NOT NULL,
    option_a      TEXT NOT NULL,
    option_b      TEXT NOT NULL,
    option_c      TEXT NOT NULL,
    option_d      TEXT NOT NULL,
    correct_option CHAR(1) NOT NULL,
    mistake_a     TEXT,
    mistake_b     TEXT,
    mistake_c     TEXT,
    mistake_d     TEXT,
    answer_desc   TEXT,
    difficulty    TEXT DEFAULT 'MEDIUM'
);
"""

# SEED_QUESTIONS will be loaded from JSON
SEED_QUESTIONS = []

def load_questions_from_json():
    global SEED_QUESTIONS
    try:
        with open(QUESTIONS_JSON, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        for node_id, questions in data.items():
            for q in questions:
                SEED_QUESTIONS.append((
                    node_id,
                    q["q"],
                    q["a"],
                    q["b"],
                    q["c"],
                    q["d"],
                    q["cor"],
                    q["m_a"],
                    q["m_b"],
                    q["m_c"],
                    q["m_d"],
                    q["desc"],
                    q["diff"]
                ))
        print(f"  ✓ Loaded {len(SEED_QUESTIONS)} questions from {QUESTIONS_JSON}")
    except Exception as e:
        print(f"  ⚠ Error loading questions JSON: {e}")



# ─────────────────────────────────────────
# SETUP EXECUTION
# ─────────────────────────────────────────

def setup_dbs():
    print("➤ Wiping and resetting Databases (Final Correction for Terminal Error)...")
    os.makedirs("DATABASE", exist_ok=True)
    os.makedirs("ai_learning_engine/data", exist_ok=True)

    # 1. LEARNING.DB
    conn_l = sqlite3.connect(LEARNING_DB)
    conn_l.executescript(LEARNING_SCHEMA)
    
    # Load graph JSON for nodes
    try:
        with open(GRAPH_JSON, "r", encoding="utf-8") as f:
            graph = json.load(f)
        for subj in graph:
            for chap in graph[subj]:
                for node in graph[subj][chap]:
                    conn_l.execute("INSERT INTO nodes (node_id, name, difficulty) VALUES (?, ?, ?)", 
                                  (node["id"], node["name"], node.get("difficulty", 1)))
                    # Add deps
                    for dep in node.get("dependencies", []):
                        conn_l.execute("INSERT OR IGNORE INTO node_dependencies (node_id, depends_on_node_id) VALUES (?, ?)",
                                      (node["id"], dep))
    except Exception as e:
        print(f"  ⚠ Node insertion warning: {e}")

    conn_l.commit()
    conn_l.close()
    print("  ✓ learning.db ready.")

    # 2. KNOWLEDGE.DB
    load_questions_from_json()
    conn_k = sqlite3.connect(KNOWLEDGE_DB)
    conn_k.executescript(KNOWLEDGE_SCHEMA)
    cursor_k = conn_k.cursor()
    
    for q in SEED_QUESTIONS:
        cursor_k.execute("""
            INSERT INTO questions 
            (node_id, question_text, option_a, option_b, option_c, option_d, correct_option, mistake_a, mistake_b, mistake_c, mistake_d, answer_desc, difficulty)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, q)
    
    conn_k.commit()
    conn_k.close()
    print("  ✓ knowledge.db (MCQ) ready.")
    print("\n✅ Breakthrough Setup Complete (Full Schema Corrected).")

if __name__ == "__main__":
    setup_dbs()
