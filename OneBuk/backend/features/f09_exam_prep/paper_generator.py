import logging
import json
import random
import aiosqlite
from typing import Dict, Any, List

from core.llm_service import generate_response
from config import settings

logger = logging.getLogger("onebuk.features.f09.paper_generator")

class PaperGenerator:
    """Generates structured exam papers from ingested book challenges."""

    async def generate_paper(self, db: aiosqlite.Connection, student_id: int, book_id: int, paper_type: str, concept_ids: List[str] = None) -> Dict[str, Any]:
        """
        Generates an exam paper and stores it in the database.
        Modes:
          - quick_10: 10 random questions, mixed types.
          - chapter_test: Requires concept_ids. ~20 questions.
          - full_mock: 50 questions from across the book.
        """
        limit = 10
        time_limit = 15 # minutes
        
        if paper_type == 'quick_10':
            limit = 10
            time_limit = 15
        elif paper_type == 'chapter_test':
            limit = 20
            time_limit = 45
        elif paper_type == 'full_mock':
            limit = 50
            time_limit = 120
        else:
            limit = 10
            paper_type = 'quick_10'

        # Fetch questions from dynamic_challenges
        query = "SELECT id, challenge_id, concept_id, question, answer, explanation, difficulty, challenge_type FROM dynamic_challenges WHERE book_id = ?"
        params = [book_id]

        if concept_ids and len(concept_ids) > 0:
            placeholders = ', '.join(['?'] * len(concept_ids))
            query += f" AND concept_id IN ({placeholders})"
            params.extend(concept_ids)

        query += " ORDER BY RANDOM() LIMIT ?"
        params.append(limit)

        cursor = await db.execute(query, tuple(params))
        rows = await cursor.fetchall()
        
        questions = []
        total_marks = 0
        
        for row in rows:
            q_type = row['challenge_type']
            marks = 1 if q_type == 'multiple_choice' else (5 if q_type == 'long_answer' else 2)
            total_marks += marks
            
            questions.append({
                "id": row['id'],
                "challenge_id": row['challenge_id'],
                "concept_id": row['concept_id'],
                "question": row['question'],
                "type": q_type,
                "marks": marks,
                "difficulty": row['difficulty']
            })

        # If not enough questions, we might want to generate live, but for now we fallback to what's in DB
        if not questions:
            raise ValueError("Not enough challenges found for the selected criteria.")

        questions_json = json.dumps(questions)
        
        cursor = await db.execute("""
            INSERT INTO exam_papers (student_id, book_id, paper_type, total_marks, time_limit_min, questions)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (student_id, book_id, paper_type, total_marks, time_limit, questions_json))
        
        paper_id = cursor.lastrowid
        await db.commit()
        
        return {
            "paper_id": paper_id,
            "paper_type": paper_type,
            "total_marks": total_marks,
            "time_limit_min": time_limit,
            "questions": questions
        }

    async def get_paper(self, db: aiosqlite.Connection, paper_id: int) -> Dict[str, Any]:
        cursor = await db.execute("SELECT * FROM exam_papers WHERE id = ?", (paper_id,))
        row = await cursor.fetchone()
        if not row:
            return None
        
        return {
            "id": row['id'],
            "student_id": row['student_id'],
            "book_id": row['book_id'],
            "paper_type": row['paper_type'],
            "total_marks": row['total_marks'],
            "time_limit_min": row['time_limit_min'],
            "questions": json.loads(row['questions'])
        }
