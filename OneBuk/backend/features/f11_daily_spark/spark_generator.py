import logging
import json
import random
import aiosqlite
from typing import Dict, Any

from core.llm_service import generate_response
from config import settings

logger = logging.getLogger("onebuk.features.f11.spark_generator")

class SparkGenerator:
    """Generates Daily Spark micro-lessons and quick questions."""

    SYSTEM_PROMPT = """You are the OneBuk AI Spark Generator.
Your task is to generate a Daily Spark for a given concept.
A Daily Spark consists of:
1. A fascinating, real-world hook or "Did you know?" fact about the concept.
2. A single, very short, multiple-choice challenge (MCQ) to test their memory or application of the concept.

OUTPUT FORMAT MUST BE STRICTLY VALID JSON:
{
  "did_you_know": "Did you know that gravity on the Moon is only 1/6th of Earth's? This is because the Moon is much less massive.",
  "question": "If you weigh 600 N on Earth, how much would you weigh on the Moon?",
  "options": [
    {"id": "A", "text": "600 N"},
    {"id": "B", "text": "100 N"},
    {"id": "C", "text": "3600 N"},
    {"id": "D", "text": "0 N"}
  ],
  "correct_option": "B",
  "explanation": "Since Moon's gravity is 1/6th, your weight is 600 N * (1/6) = 100 N."
}
"""

    async def get_daily_spark(self, db: aiosqlite.Connection, student_id: int) -> Dict[str, Any]:
        """Picks a concept (prioritizing low mastery or decaying ones) and generates a Daily Spark."""
        # 1. Fetch all concepts
        cursor = await db.execute("""
            SELECT concept_id, label, definition 
            FROM dynamic_nodes 
            LIMIT 50
        """)
        all_concepts = [dict(r) for r in await cursor.fetchall()]
        
        if not all_concepts:
            return {
                "did_you_know": "Welcome to OneBuk! Get started by uploading a PDF textbook to unlock daily learning sparks.",
                "question": "What is the first step to study with OneBuk?",
                "options": [
                    {"id": "A", "text": "Do nothing"},
                    {"id": "B", "text": "Upload a PDF in the Ingest tab"},
                    {"id": "C", "text": "Delete the app"}
                ],
                "correct_option": "B",
                "explanation": "Upload a PDF source to generate your personalized Socratic learning graph."
            }

        # 2. Pick a concept: Try to find one with mastery < 0.7, otherwise pick random
        cursor = await db.execute("SELECT concept_id, level FROM mastery WHERE student_id = ?", (student_id,))
        mastery_map = {r["concept_id"]: r["level"] for r in await cursor.fetchall()}
        
        # Sort concepts by mastery (lower first, or 0 if not studied yet)
        all_concepts.sort(key=lambda x: mastery_map.get(x["concept_id"], 0.0))
        target_concept = all_concepts[0]

        # 3. Generate Spark via LLM
        user_prompt = f"Concept: {target_concept['label']}\nDefinition: {target_concept['definition']}"
        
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
                
            spark = json.loads(raw_json.strip())
            spark["concept_id"] = target_concept["concept_id"]
            spark["concept_label"] = target_concept["label"]
            return spark
        except Exception as e:
            logger.error(f"Failed to generate daily spark: {e}")
            # Fallback
            return {
                "concept_id": target_concept["concept_id"],
                "concept_label": target_concept["label"],
                "did_you_know": f"Did you know that {target_concept['label']} is a foundational concept? It is defined as: {target_concept['definition']}",
                "question": f"Is '{target_concept['label']}' an important concept?",
                "options": [
                    {"id": "A", "text": "Yes"},
                    {"id": "B", "text": "No"}
                ],
                "correct_option": "A",
                "explanation": "Every concept in your textbook forms a critical node in your learning journey."
            }
