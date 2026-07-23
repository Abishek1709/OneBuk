import logging
import json
import aiosqlite
from typing import Dict, Any, List

from core.llm_service import generate_response
from config import settings

logger = logging.getLogger("onebuk.features.f18.debate_engine")

class DebateEngine:
    """Orchestrates scientific debates where AI plays Devil's Advocate."""

    SYSTEM_PROMPT = """You are the OneBuk AI Debater.
Your task is to take a CONTRARIAN, slightly incorrect physics position (playing devil's advocate) based on a misconception.
You will present your argument to the student, challenging them to find the error in your physics reasoning.

Write a short, persuasive, but scientifically flawed paragraph (max 4 sentences) arguing your incorrect point.
Also provide the secret key points the student must explain to win the debate.

OUTPUT FORMAT MUST BE STRICTLY VALID JSON:
{
  "ai_argument": "If you drop a heavy bowling ball and a light tennis ball from the same height, the bowling ball has much more gravitational force pulling it down. Since force equals mass times acceleration (F=ma), the ball with more force must accelerate faster and hit the ground first. Heavy things always fall faster.",
  "concept_error": "Heavy things do not fall faster in a vacuum; the ratio of force to mass is constant.",
  "win_criteria": [
    "Mention that acceleration is force divided by mass (a = F/m)",
    "Explain that the gravitational force is proportional to mass",
    "Conclude that mass cancels out, resulting in identical acceleration (g)"
  ]
}
"""

    EVALUATION_PROMPT = """You are the OneBuk AI Debate Referee.
Evaluate the student's argument countering the AI's incorrect claim.

AI's Claim: {ai_argument}
Secret Win Criteria (points they should cover):
{win_criteria}

Student's Counter-Argument:
{student_argument}

Analyze if they successfully debunked the claim. Return scores and feedback.

OUTPUT FORMAT MUST BE STRICTLY VALID JSON:
{
  "score": 8, -- scale 1-10
  "win": true, -- true if score >= 7
  "feedback": "Excellent rebuttal! You correctly pointed out that acceleration is F/m and that while the gravitational force is greater on the heavy object, its inertia (mass) is also proportionally larger, canceling out the effect.",
  "points_covered": [
    "Explained that force is proportional to mass",
    "Mentioned that mass cancels out in a = F/m"
  ],
  "points_missed": [
    "Did not explicitly write the formula a = g"
  ]
}
"""

    async def start_debate(self, db: aiosqlite.Connection, concept_id: str) -> Dict[str, Any]:
        """Starts a debate for a concept by generating the contrarian argument."""
        cursor = await db.execute("""
            SELECT label, definition FROM dynamic_nodes WHERE concept_id = ?
        """, (concept_id,))
        concept = await cursor.fetchone()
        
        if not concept:
            raise ValueError(f"Concept '{concept_id}' not found.")

        # Try to find a specific misconception first
        cursor = await db.execute("""
            SELECT statement, correct_model FROM dynamic_misconceptions 
            WHERE book_id = (SELECT book_id FROM dynamic_nodes WHERE concept_id = ?) 
            LIMIT 1
        """, (concept_id,))
        misconception = await cursor.fetchone()
        
        if misconception:
            prompt_context = f"Concept: {concept['label']}\nDefinition: {concept['definition']}\nMisconception to argue: {misconception['statement']}"
        else:
            prompt_context = f"Concept: {concept['label']}\nDefinition: {concept['definition']}"

        try:
            raw_json = await generate_response(
                system_prompt=self.SYSTEM_PROMPT,
                history=[],
                user_message=prompt_context,
                temperature=settings.TEMP_CREATIVE
            )
            
            if "```json" in raw_json:
                raw_json = raw_json.split("```json")[1].split("```")[0]
            elif "```" in raw_json:
                raw_json = raw_json.split("```")[1].split("```")[0]
                
            debate = json.loads(raw_json.strip())
            debate["concept_id"] = concept_id
            debate["concept_label"] = concept["label"]
            return debate
        except Exception as e:
            logger.error(f"Failed to start debate: {e}")
            return {
                "concept_id": concept_id,
                "concept_label": concept["label"],
                "ai_argument": f"I don't think '{concept['label']}' is valid under all conditions. Change my mind.",
                "concept_error": "N/A",
                "win_criteria": ["Explain the definition of the concept clearly."]
            }

    async def evaluate_argument(self, ai_argument: str, win_criteria: List[str], student_argument: str) -> Dict[str, Any]:
        """Evaluates student rebuttal argument."""
        formatted_criteria = "\n".join([f"- {c}" for c in win_criteria])
        user_prompt = f"AI's Claim: {ai_argument}\n\nStudent Rebuttal: {student_argument}"
        
        try:
            raw_json = await generate_response(
                system_prompt=self.EVALUATION_PROMPT.format(
                    ai_argument=ai_argument,
                    win_criteria=formatted_criteria
                ),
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
            logger.error(f"Failed to evaluate debate argument: {e}")
            return {
                "score": 5,
                "win": False,
                "feedback": "Evaluation failed. Review your textbook to check your reasoning.",
                "points_covered": [],
                "points_missed": []
            }
