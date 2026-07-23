import json
import logging
import aiosqlite
import uuid
from core.llm_service import generate_response
from config import settings

logger = logging.getLogger("onebuk.features.f05.question_generator")

class QuestionGenerator:
    """Generates dynamic multiple-choice questions for the Challenge Arena."""

    SYSTEM_PROMPT = """You are the OneBuk Arena Master. 
Your job is to generate 3 multiple-choice questions based on the provided concept and textbook context.
The questions should test deep understanding, not just memorization.

OUTPUT STRICTLY VALID JSON. NO MARKDOWN OR EXPLANATIONS.
{
  "questions": [
    {
      "id": "q1",
      "question": "What happens if...?",
      "options": ["A", "B", "C", "D"],
      "correct_answer": "B",
      "explanation": "Because..."
    }
  ]
}
"""

    async def generate_questions(self, db: aiosqlite.Connection, concept_id: str) -> list[dict]:
        # 1. Get context
        cursor = await db.execute("""
            SELECT content FROM book_chunks 
            WHERE id IN (SELECT source_chunk_id FROM dynamic_nodes WHERE concept_id = ?)
            LIMIT 3
        """, (concept_id,))
        rows = await cursor.fetchall()
        context = "\n\n".join([r["content"] for r in rows]) if rows else "No context found. Infer general knowledge."
        concept_label = concept_id.replace("_", " ").title()

        user_prompt = f"Concept: {concept_label}\nContext:\n{context}\n\nGenerate 3 questions."

        # 2. Call LLM
        raw_json = await generate_response(
            system_prompt=self.SYSTEM_PROMPT,
            history=[],
            user_message=user_prompt,
            temperature=settings.TEMP_CREATIVE
        )

        try:
            if "```json" in raw_json:
                raw_json = raw_json.split("```json")[1].split("```")[0]
            elif "```" in raw_json:
                raw_json = raw_json.split("```")[1].split("```")[0]
                
            data = json.loads(raw_json.strip())
            questions = data.get("questions", [])
            
            # Ensure unique IDs
            for q in questions:
                q["id"] = f"dyn_{uuid.uuid4().hex[:8]}"
                
            return questions
        except Exception as e:
            logger.error(f"Failed to generate questions: {e}")
            # Fallback
            return [{
                "id": f"dyn_{uuid.uuid4().hex[:8]}",
                "question": f"What is the core principle of {concept_label}?",
                "options": ["It is magic", "It follows physical laws", "Nobody knows", "It depends"],
                "correct_answer": "It follows physical laws",
                "explanation": "Science relies on discoverable laws."
            }]
