import logging
import json
import aiosqlite
from typing import Dict, Any, List

from core.llm_service import generate_response
from config import settings

logger = logging.getLogger("onebuk.features.f08.narrator")

class StoryNarrator:
    """Generates and tracks interactive stories to teach concepts."""

    STORY_PROMPT = """You are the OneBuk AI Storyteller.
Your task is to generate an interactive scenario (a story) that embeds a scientific/physics concept.
Imagine a situation where applying this concept is a matter of success or failure (e.g. astronaut in space, fixing a machine, solving a mystery).

The story should have:
1. An introduction setting the scene.
2. A critical decision point (a question).
3. Four choices (A, B, C, D) corresponding to different applications of the concept.
   - One choice MUST be correct and show correct physics/reasoning.
   - The other three should represent common misconceptions or errors.

OUTPUT FORMAT MUST BE STRICTLY VALID JSON:
{
  "title": "Adrift in the Void",
  "introduction": "You are on a spacewalk outside the ISS when your safety tether snaps. You are floating motionless 10 meters from the station. You have a heavy wrench in your tool bag. To get back to the station, you must decide how to use the wrench.",
  "question": "What action will push you back toward the space station?",
  "choices": [
    {"id": "A", "text": "Throw the wrench directly toward the station."},
    {"id": "B", "text": "Throw the wrench directly away from the station."},
    {"id": "C", "text": "Hold the wrench tightly and swing your arms back and forth."},
    {"id": "D", "text": "Drop the wrench and wait for gravity to pull you in."}
  ],
  "correct_choice": "B",
  "explanations": {
    "A": "Throwing it toward the station pushes you further away due to Newton's Third Law (action-reaction).",
    "B": "Throwing the wrench away from the station creates an equal and opposite force that propels you toward the station.",
    "C": "Swinging the wrench does not change your overall momentum in space (conservation of momentum).",
    "D": "In microgravity, dropping it leaves you completely motionless."
  }
}
"""

    async def generate_story(self, db: aiosqlite.Connection, concept_id: str) -> Dict[str, Any]:
        """Generates an interactive concept story."""
        cursor = await db.execute("""
            SELECT label, definition FROM dynamic_nodes WHERE concept_id = ?
        """, (concept_id,))
        concept = await cursor.fetchone()
        
        if not concept:
            raise ValueError(f"Concept '{concept_id}' not found.")

        user_prompt = f"Concept: {concept['label']}\nDefinition: {concept['definition']}"
        
        try:
            raw_json = await generate_response(
                system_prompt=self.STORY_PROMPT,
                history=[],
                user_message=user_prompt,
                temperature=settings.TEMP_CREATIVE
            )
            
            if "```json" in raw_json:
                raw_json = raw_json.split("```json")[1].split("```")[0]
            elif "```" in raw_json:
                raw_json = raw_json.split("```")[1].split("```")[0]
                
            story = json.loads(raw_json.strip())
            story["concept_id"] = concept_id
            story["concept_label"] = concept["label"]
            return story
        except Exception as e:
            logger.error(f"Failed to generate story: {e}")
            return {
                "concept_id": concept_id,
                "concept_label": concept["label"],
                "title": f"The Legend of {concept['label']}",
                "introduction": f"You are faced with a challenging problem involving {concept['label']}. The definition is: {concept['definition']}.",
                "question": "Which statement correctly applies this concept?",
                "choices": [
                    {"id": "A", "text": f"Apply it according to scientific consensus."},
                    {"id": "B", "text": "Apply it incorrectly."}
                ],
                "correct_choice": "A",
                "explanations": {
                    "A": "Correct explanation.",
                    "B": "Incorrect explanation."
                }
            }

    async def get_stories_list(self, db: aiosqlite.Connection, book_id: int = 1) -> List[Dict[str, Any]]:
        """Gets all concepts that can have stories."""
        cursor = await db.execute("""
            SELECT concept_id, label, topic FROM dynamic_nodes WHERE book_id = ?
        """, (book_id,))
        return [dict(r) for r in await cursor.fetchall()]
