import logging
import json
import aiosqlite
from typing import Dict, Any, List

from core.llm_service import generate_response
from config import settings

logger = logging.getLogger("onebuk.features.f17.forge_engine")

class ForgeEngine:
    """Extracts and manages formulas with 'when to use' context."""

    SYSTEM_PROMPT = """You are the OneBuk AI Physics/Math Assistant.
Your task is to explain WHEN and HOW to use a specific formula.
You will receive a Concept Name and its Key Formula.
You must return a structured JSON response explaining its application.

OUTPUT FORMAT MUST BE STRICTLY VALID JSON:
{
  "formula_name": "Newton's Second Law",
  "variables": [
    {"symbol": "F", "meaning": "Net Force", "unit": "Newtons (N)"},
    {"symbol": "m", "meaning": "Mass", "unit": "kilograms (kg)"},
    {"symbol": "a", "meaning": "Acceleration", "unit": "m/s²"}
  ],
  "when_to_use": "Use this when you need to find the force acting on an object, or when you know the force and mass and need to find the acceleration.",
  "common_mistake": "Forgetting that 'F' is the NET force (sum of all forces), not just a single applied force."
}
"""

    async def get_formulas_for_book(self, db: aiosqlite.Connection, book_id: int) -> List[Dict[str, Any]]:
        """Retrieves all concepts that have a key_formula."""
        cursor = await db.execute("""
            SELECT concept_id, label, topic, key_formula, definition 
            FROM dynamic_nodes 
            WHERE book_id = ? AND key_formula IS NOT NULL AND key_formula != ''
            ORDER BY topic
        """, (book_id,))
        
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]

    async def get_formula_context(self, concept_id: str, formula_str: str) -> Dict[str, Any]:
        """Uses LLM to generate the context for a specific formula."""
        user_prompt = f"Concept: {concept_id.replace('_', ' ')}\nFormula: {formula_str}"
        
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
                
            context = json.loads(raw_json.strip())
            return context
        except Exception as e:
            logger.error(f"Failed to generate formula context: {e}")
            return {
                "formula_name": concept_id.replace('_', ' ').title(),
                "variables": [],
                "when_to_use": "Context generation failed. Review your textbook for usage examples.",
                "common_mistake": "Be careful with units."
            }
