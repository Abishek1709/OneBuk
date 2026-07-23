import logging
import json
import aiosqlite
from typing import Dict, Any, List

from core.llm_service import generate_response
from config import settings

logger = logging.getLogger("onebuk.features.f09.evaluator")

class ExamEvaluator:
    """Evaluates exam attempts and provides scoring and analysis."""

    SYSTEM_PROMPT = """You are the OneBuk AI Exam Grader.
You are evaluating a student's answer to an exam question.
You will be provided with:
- The Question
- The Official Answer / Explanation
- The Student's Answer
- The Maximum Marks for this question

Your task is to:
1. Determine how many marks the student deserves (from 0 to Max Marks).
2. Provide a brief, constructive feedback comment (max 2 sentences).

OUTPUT FORMAT MUST BE STRICTLY VALID JSON:
{
  "marks_awarded": 2,
  "feedback": "You correctly identified the formula, but made a calculation error in the final step."
}
"""

    async def evaluate_attempt(self, db: aiosqlite.Connection, attempt_data: Dict[str, Any], student_id: int) -> Dict[str, Any]:
        """
        Evaluates a submitted exam attempt.
        attempt_data expected format:
        {
            "paper_id": 1,
            "time_taken_sec": 1200,
            "answers": [
                {"id": 1, "challenge_id": "ch_1", "concept_id": "c_1", "answer": "Student text...", "time_spent_sec": 60}
            ]
        }
        """
        paper_id = attempt_data.get('paper_id')
        time_taken_sec = attempt_data.get('time_taken_sec', 0)
        student_answers = attempt_data.get('answers', [])

        # Fetch paper details
        cursor = await db.execute("SELECT * FROM exam_papers WHERE id = ?", (paper_id,))
        paper_row = await cursor.fetchone()
        if not paper_row:
            raise ValueError(f"Exam paper {paper_id} not found.")

        paper_questions = json.loads(paper_row['questions'])
        max_score = paper_row['total_marks']
        total_score = 0
        
        analysis_data = {}
        evaluated_answers = []

        # Fetch official answers for all questions in this paper
        q_ids = [q['id'] for q in paper_questions]
        placeholders = ', '.join(['?'] * len(q_ids))
        cursor = await db.execute(f"SELECT id, answer, explanation, challenge_type, concept_id FROM dynamic_challenges WHERE id IN ({placeholders})", tuple(q_ids))
        official_data = {row['id']: dict(row) for row in await cursor.fetchall()}

        for s_ans in student_answers:
            q_db_id = s_ans['id']
            student_text = s_ans.get('answer', '')
            
            # Find the question metadata from the paper
            q_meta = next((q for q in paper_questions if q['id'] == q_db_id), None)
            if not q_meta:
                continue

            q_official = official_data.get(q_db_id)
            if not q_official:
                continue

            marks_awarded = 0
            feedback = ""

            q_type = q_official['challenge_type']
            max_q_marks = q_meta['marks']
            concept_id = q_official['concept_id']

            if q_type == 'multiple_choice' or q_type == 'calculation': # Exact match or simple eval
                # Basic string matching for MCQs
                if student_text.strip().lower() == str(q_official['answer']).strip().lower():
                    marks_awarded = max_q_marks
                    feedback = "Correct."
                else:
                    marks_awarded = 0
                    feedback = f"Incorrect. The correct answer was: {q_official['answer']}"
            else:
                # LLM Evaluation for free text
                user_prompt = f"Question: {q_meta['question']}\nOfficial Answer/Explanation: {q_official['answer']} {q_official['explanation']}\nStudent Answer: {student_text}\nMax Marks: {max_q_marks}"
                
                try:
                    raw_json = await generate_response(
                        system_prompt=self.SYSTEM_PROMPT,
                        history=[],
                        user_message=user_prompt,
                        temperature=settings.TEMP_ANALYTICAL
                    )
                    
                    if "```json" in raw_json:
                        raw_json = raw_json.split("```json")[1].split("```")[0]
                    elif "```" in raw_json:
                        raw_json = raw_json.split("```")[1].split("```")[0]
                        
                    eval_result = json.loads(raw_json.strip())
                    marks_awarded = min(float(eval_result.get('marks_awarded', 0)), max_q_marks)
                    feedback = eval_result.get('feedback', '')
                except Exception as e:
                    logger.error(f"Failed to parse LLM evaluation: {e}")
                    # Fallback evaluation
                    marks_awarded = 0
                    feedback = "Failed to automatically evaluate. Requires manual grading."

            total_score += marks_awarded
            
            evaluated_answers.append({
                "id": q_db_id,
                "challenge_id": s_ans['challenge_id'],
                "concept_id": concept_id,
                "student_answer": student_text,
                "marks_awarded": marks_awarded,
                "max_marks": max_q_marks,
                "feedback": feedback,
                "time_spent_sec": s_ans.get('time_spent_sec', 0)
            })

            # Update topic breakdown
            if concept_id not in analysis_data:
                analysis_data[concept_id] = {"earned": 0, "total": 0}
            analysis_data[concept_id]["earned"] += marks_awarded
            analysis_data[concept_id]["total"] += max_q_marks

        # Save attempt
        answers_json = json.dumps(evaluated_answers)
        analysis_json = json.dumps(analysis_data)
        
        cursor = await db.execute("""
            INSERT INTO exam_attempts (paper_id, student_id, answers, score, max_score, time_taken_sec, analysis)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (paper_id, student_id, answers_json, total_score, max_score, time_taken_sec, analysis_json))
        
        attempt_id = cursor.lastrowid
        await db.commit()

        return {
            "attempt_id": attempt_id,
            "score": total_score,
            "max_score": max_score,
            "analysis": analysis_data,
            "evaluated_answers": evaluated_answers
        }

    async def get_attempt(self, db: aiosqlite.Connection, attempt_id: int) -> Dict[str, Any]:
        cursor = await db.execute("SELECT * FROM exam_attempts WHERE id = ?", (attempt_id,))
        row = await cursor.fetchone()
        if not row:
            return None
        
        return {
            "id": row['id'],
            "paper_id": row['paper_id'],
            "student_id": row['student_id'],
            "answers": json.loads(row['answers']),
            "score": row['score'],
            "max_score": row['max_score'],
            "time_taken_sec": row['time_taken_sec'],
            "analysis": json.loads(row['analysis']),
            "submitted_at": row['submitted_at']
        }
