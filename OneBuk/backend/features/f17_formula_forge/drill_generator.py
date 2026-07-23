import logging
import json
import aiosqlite
import random
from typing import Dict, Any, List

from core.llm_service import generate_response
from config import settings

logger = logging.getLogger("onebuk.features.f17.drill_generator")

class DrillGenerator:
    """Generates 'Which formula?' MCQ drills."""

    SYSTEM_PROMPT = """You are the OneBuk AI Quiz Master.
Your task is to generate a short physics/math scenario where a student needs to calculate something.
Do NOT provide the answer or the formula in the scenario. Just the setup.
You will be given the correct formula and 3 distractors.

OUTPUT FORMAT MUST BE STRICTLY VALID JSON:
{
  "scenario": "A car of mass 1500 kg accelerates from rest to 20 m/s in 5 seconds. You need to find the net force acting on the car.",
  "question": "Which formula should you use?"
}
"""

    async def generate_drill(self, db: aiosqlite.Connection, book_id: int, topic: str = None) -> Dict[str, Any]:
        """Generates a scenario and provides 4 formula options to choose from."""
        # 1. Get all formulas
        query = "SELECT concept_id, label, key_formula FROM dynamic_nodes WHERE book_id = ? AND key_formula IS NOT NULL AND key_formula != ''"
        params = [book_id]
        if topic:
            query += " AND topic = ?"
            params.append(topic)
            
        cursor = await db.execute(query, tuple(params))
        all_formulas = [dict(r) for r in await cursor.fetchall()]
        
        if len(all_formulas) < 4:
            raise ValueError("Not enough formulas found to generate a drill (need at least 4).")
            
        # 2. Pick 1 correct, 3 distractors
        options = random.sample(all_formulas, 4)
        correct_concept = options[0]
        
        # Shuffle options for display
        random.shuffle(options)
        correct_index = options.index(correct_concept)
        
        # 3. Generate scenario
        user_prompt = f"Target Formula to use: {correct_concept['key_formula']} (Concept: {correct_concept['label']})"
        
        try:
            raw_json = await generate_response(
                system_prompt=self.SYSTEM_PROMPT,
                history=[],
                user_message=user_prompt,
                temperature=settings.TEMP_CREATIVE
            )
            
            if "```json" in raw_json:
                raw_json = raw_json.split("```json")[1].split("```")[0]
            elif "```" in raw_json:
                raw_json = raw_json.split("```")[1].split("```")[0]
                
            drill_data = json.loads(raw_json.strip())
            
            return {
                "scenario": drill_data.get("scenario", "Scenario generation failed."),
                "question": drill_data.get("question", "Which formula applies here?"),
                "options": [
                    {"id": opt['concept_id'], "formula": opt['key_formula'], "label": opt['label']}
                    for opt in options
                ],
                "correct_id": correct_concept['concept_id']
            }
        except Exception as e:
            logger.error(f"Failed to generate drill scenario: {e}")
            raise ValueError("Failed to generate drill.")
