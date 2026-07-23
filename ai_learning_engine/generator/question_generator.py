import sqlite3
import random

DB_PATH = "ai_learning_engine/data/knowledge.db"

def generate_questions_for_node(node_id, concepts):
    print(f"[DEBUG] Generated questions for node: {node_id}")
    
    if not concepts:
        return
        
    concept = concepts[0]
    
    questions = [
        {
            "difficulty": "EASY",
            "question_text": f"What is the basic definition of {concept}?",
            "answer": f"It is a core concept related to {concept}.",
            "type": "multiple_choice"
        },
        {
            "difficulty": "MEDIUM",
            "question_text": f"How does {concept} function in a broader context?",
            "answer": f"It interacts with other elements to provide {concept} functionality.",
            "type": "short_answer"
        },
        {
            "difficulty": "HARD",
            "question_text": f"What are the complex implications and edge cases of {concept}?",
            "answer": f"Advanced applications of {concept} require careful consideration.",
            "type": "essay"
        }
    ]
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Clear existing questions for this node to avoid duplicates on re-run
    c.execute("DELETE FROM questions WHERE node_id = ?", (node_id,))
    
    for q in questions:
        c.execute(
            "INSERT INTO questions (node_id, question_text, difficulty, answer, type) VALUES (?, ?, ?, ?, ?)",
            (node_id, q["question_text"], q["difficulty"], q["answer"], q["type"])
        )
        
    conn.commit()
    conn.close()