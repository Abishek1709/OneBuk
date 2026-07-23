import logging
import json
import aiosqlite
from typing import Dict, Any, List

from core.llm_service import generate_response
from config import settings

logger = logging.getLogger("onebuk.features.f20.wonder_generator")

class WonderGenerator:
    """Generates mind-bending, curiosity-sparking questions and answers for a concept."""

    SYSTEM_PROMPT = """You are the OneBuk AI Curiosity Generator.
Your task is to spark deep curiosity and wonder about a specific scientific or physics concept.
Generate three mind-bending, counter-intuitive, or philosophical questions related to the concept, and provide short, fascinating answers that explain the deeper reality or mystery behind it.

OUTPUT FORMAT MUST BE STRICTLY VALID JSON:
{
  "wonders": [
    {
      "question": "If gravity pulls everything down, why doesn't the Moon fall to Earth?",
      "answer": "The Moon actually IS falling toward Earth, but it is also moving sideways so fast that as it falls, the Earth curves away beneath it. It is in a perpetual state of free-fall, constantly missing the Earth!"
    },
    {
      "question": "Can gravity bend light if light has no mass?",
      "answer": "Yes! According to General Relativity, gravity doesn't pull on mass directly; it warps the very fabric of space and time. Light simply follows the curved path of space, making it look like it's bending around massive stars."
    },
    {
      "question": "What would happen to gravity if the Sun disappeared instantly?",
      "answer": "Earth wouldn't fly off into space immediately. Gravity travels at the speed of light, so we would continue orbiting the empty space where the Sun was for exactly 8 minutes and 20 seconds before feeling the collapse of gravity."
    }
  ]
}
"""

    async def get_wonders(self, db: aiosqlite.Connection, concept_id: str) -> Dict[str, Any]:
        """Generates 3 curiosity wonders for a concept."""
        cursor = await db.execute("""
            SELECT label, definition FROM dynamic_nodes WHERE concept_id = ?
        """, (concept_id,))
        concept = await cursor.fetchone()
        
        if not concept:
            raise ValueError(f"Concept '{concept_id}' not found.")

        user_prompt = f"Concept: {concept['label']}\nDefinition: {concept['definition']}"
        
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
                
            wonders = json.loads(raw_json.strip())
            wonders["concept_id"] = concept_id
            wonders["concept_label"] = concept["label"]
            return wonders
        except Exception as e:
            logger.error(f"Failed to generate curiosity wonders: {e}")
            return {
                "concept_id": concept_id,
                "concept_label": concept["label"],
                "wonders": [
                    {
                        "question": f"Why is {concept['label']} so fundamental?",
                        "answer": f"It describes the core structure of our physical world: {concept['definition']}"
                    }
                ]
            }
