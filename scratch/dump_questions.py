import sqlite3
import json

def dump_questions():
    conn = sqlite3.connect('DATABASE/learning.db')
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM questions")
    rows = cursor.fetchall()
    colnames = [description[0] for description in cursor.description]
    
    questions = []
    for row in rows:
        questions.append(dict(zip(colnames, row)))
    
    with open('debug_questions_dump.json', 'w') as f:
        json.dump(questions, f, indent=2)
    
    print(f"Dumped {len(questions)} questions to debug_questions_dump.json")
    conn.close()

if __name__ == "__main__":
    dump_questions()
