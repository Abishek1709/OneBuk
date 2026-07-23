import logging
import json
import aiosqlite
from typing import Dict, Any

from core.llm_service import generate_response
from config import settings

logger = logging.getLogger("onebuk.features.f04.answer_coach")

class AnswerCoach:
    """Coaches students on writing structured exam answers."""

    MODEL_ANSWER_PROMPT = """You are the OneBuk AI Writing Coach.
You are generating a MODEL ANSWER for an exam question based on a physics/science concept.
You will receive the concept name, its definition, and the textbook context.

Write a well-structured answer as if for a 5-mark board exam question.
Your answer MUST follow this structure:
1. Opening definition (1 line)
2. Core explanation (2-3 lines)
3. Key formula or diagram mention (if applicable)
4. Real-world example or application (1 line)
5. Concluding statement (1 line)

Also provide structure annotations — highlight which part of your answer covers what.

OUTPUT FORMAT MUST BE STRICTLY VALID JSON:
{
  "model_answer": "The full model answer text here...",
  "structure": [
    {"label": "Definition", "text": "The opening sentence..."},
    {"label": "Explanation", "text": "The core explanation..."},
    {"label": "Formula", "text": "The key formula mention..."},
    {"label": "Application", "text": "The real world example..."},
    {"label": "Conclusion", "text": "The closing statement..."}
  ],
  "key_terms": ["term1", "term2", "term3"],
  "marks_breakdown": "Definition: 1 mark, Explanation: 2 marks, Formula/Diagram: 1 mark, Example: 1 mark"
}
"""

    GRADING_PROMPT = """You are the OneBuk AI Writing Evaluator.
You are grading a student's written answer against a concept's expected content.

You will receive:
- The Concept Name and Definition
- The Student's Written Answer

Evaluate the answer on these criteria (each out of 5):
1. Completeness: Did they cover all key points?
2. Structure: Is it well-organized with intro, body, conclusion?
3. Key Terms: Did they use the correct scientific vocabulary?
4. Clarity: Is the explanation clear and understandable?

Provide specific, constructive feedback.

OUTPUT FORMAT MUST BE STRICTLY VALID JSON:
{
  "scores": {
    "completeness": 3,
    "structure": 4,
    "key_terms": 2,
    "clarity": 4
  },
  "total": 13,
  "max_total": 20,
  "feedback": "Your explanation of the core principle is clear, but you missed mentioning the formula. Try to include at least one real-world application.",
  "missing_points": ["Did not mention the formula F=ma", "No diagram reference"],
  "strengths": ["Clear opening definition", "Good use of examples"]
}
"""

    async def generate_model_answer(self, db: aiosqlite.Connection, concept_id: str) -> Dict[str, Any]:
        """Generates a model answer for a concept."""
        # Fetch concept details
        cursor = await db.execute("""
            SELECT label, definition, key_formula, topic 
            FROM dynamic_nodes WHERE concept_id = ?
        """, (concept_id,))
        concept = await cursor.fetchone()
        
        if not concept:
            raise ValueError(f"Concept '{concept_id}' not found.")

        # Fetch related textbook content
        cursor = await db.execute("""
            SELECT content FROM book_chunks 
            WHERE id IN (SELECT source_chunk_id FROM dynamic_nodes WHERE concept_id = ?)
            LIMIT 2
        """, (concept_id,))
        chunks = await cursor.fetchall()
        context = "\n\n".join([c['content'] for c in chunks]) if chunks else "No textbook context available."

        user_prompt = f"""Concept: {concept['label']}
Definition: {concept['definition'] or 'N/A'}
Key Formula: {concept['key_formula'] or 'N/A'}
Topic: {concept['topic'] or 'N/A'}

Textbook Context:
{context[:2000]}

Generate a model 5-mark exam answer for: "Explain {concept['label']}."
"""

        try:
            raw_json = await generate_response(
                system_prompt=self.MODEL_ANSWER_PROMPT,
                history=[],
                user_message=user_prompt,
                temperature=settings.TEMP_CREATIVE
            )
            
            if "```json" in raw_json:
                raw_json = raw_json.split("```json")[1].split("```")[0]
            elif "```" in raw_json:
                raw_json = raw_json.split("```")[1].split("```")[0]
                
            result = json.loads(raw_json.strip())
            result['concept_id'] = concept_id
            result['concept_label'] = concept['label']
            return result
        except Exception as e:
            logger.error(f"Failed to generate model answer: {e}")
            return {
                "concept_id": concept_id,
                "concept_label": concept['label'] if concept else concept_id,
                "model_answer": "Model answer generation failed. Please try again.",
                "structure": [],
                "key_terms": [],
                "marks_breakdown": "N/A"
            }

    async def grade_answer(self, db: aiosqlite.Connection, concept_id: str, student_answer: str) -> Dict[str, Any]:
        """Grades a student's written answer."""
        cursor = await db.execute("""
            SELECT label, definition, key_formula 
            FROM dynamic_nodes WHERE concept_id = ?
        """, (concept_id,))
        concept = await cursor.fetchone()
        
        if not concept:
            raise ValueError(f"Concept '{concept_id}' not found.")

        user_prompt = f"""Concept: {concept['label']}
Definition: {concept['definition'] or 'N/A'}
Key Formula: {concept['key_formula'] or 'N/A'}

Student's Answer:
{student_answer}

Grade this answer.
"""

        try:
            raw_json = await generate_response(
                system_prompt=self.GRADING_PROMPT,
                history=[],
                user_message=user_prompt,
                temperature=settings.TEMP_ANALYTICAL
            )
            
            if "```json" in raw_json:
                raw_json = raw_json.split("```json")[1].split("```")[0]
            elif "```" in raw_json:
                raw_json = raw_json.split("```")[1].split("```")[0]
                
            result = json.loads(raw_json.strip())
            return result
        except Exception as e:
            logger.error(f"Failed to grade answer: {e}")
            return {
                "scores": {"completeness": 0, "structure": 0, "key_terms": 0, "clarity": 0},
                "total": 0, "max_total": 20,
                "feedback": "Grading failed. Please try again.",
                "missing_points": [], "strengths": []
            }
