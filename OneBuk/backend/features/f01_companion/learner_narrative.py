import json
import logging
from typing import List, Dict
from models.llm import generate_response
from config import settings

logger = logging.getLogger("onebuk.narrative")

class LearnerNarrative:
    """
    Authoritative Learner Narrative Engine.
    Manages the 'Interpret' act where dialogue is compressed into a 
    persistent, evolving prose description of student understanding.
    """

    INTERPRET_PROMPT = """You are a cognitive scientist observing a tutoring session.
Update the 'Learner Narrative' based on the latest exchange and detected signals.

CURRENT NARRATIVE:
{current_narrative}

DETECTED SIGNALS (This Turn):
{signals}

LATEST EXCHANGE:
Student: {student_msg}
Tutor: {tutor_msg}

TASK:
Write a new, updated Learner Narrative (max 150 words). 
Describe what the student understands, where they are confused, and their emotional state.
If they held a misconception, note if it is still active or has been corrected.
Use the SIGNALS provided to ground your assessment of their frustration and confusion.

Output ONLY the new prose narrative."""

    READINESS_PROMPT = """Based on the following Learner Narrative, perform a deep cognitive audit of the student's understanding.

NARRATIVE:
{narrative}

TASK:
You must audit the narrative and evaluate if the student has verified three specific learning milestones:
1. recall_milestone: (boolean) Can the student recall the definition and list primary properties or components correctly?
2. conceptual_milestone: (boolean) Does the student understand 'Why' it works? (e.g. they can explain the underlying mechanism, difference between components, or reasons behind rules).
3. application_milestone: (boolean) Can the student apply this concept to solve a practical scenario, solve a formula calculation, or resolve a misconception challenge?

Also evaluate:
- retention_decay: (0.0 - 1.0) Predicted speed of forgetting (higher = faster decay).

STRICT CRITERIA FOR BOOLEANS:
- Mark a milestone as true ONLY if the narrative clearly describes the student successfully explaining, showing, or solving that level.
- If there is any active confusion or if they haven't been tested on it yet, mark it false.

Output ONLY valid JSON:
{{
  "recall_milestone": boolean,
  "conceptual_milestone": boolean,
  "application_milestone": boolean,
  "retention_decay": float,
  "justification": "short reason",
  "active_misconceptions": ["id1", "id2"]
}}"""

    async def update(self, current_narrative: str, student_msg: str, tutor_msg: str, signals: str = "{}") -> str:
        """Runs the 'Interpret' act to evolve the narrative."""
        if not current_narrative:
            current_narrative = "The student has just started this topic. No understanding yet recorded."

        prompt = self.INTERPRET_PROMPT.format(
            current_narrative=current_narrative,
            student_msg=student_msg,
            tutor_msg=tutor_msg,
            signals=signals
        )
        
        new_narrative = await generate_response(
            system_prompt="You are an expert pedagogical observer. Be precise and concise.",
            history=[],
            user_message=prompt,
            temperature=settings.TEMP_CREATIVE
        )
        return new_narrative.strip()

    async def assess_readiness(self, narrative: str, keyword_ratio: float = 0.0) -> Dict:
        """Analyzes the narrative to produce a structured readiness score."""
        prompt = self.READINESS_PROMPT.format(narrative=narrative)
        
        raw_json = await generate_response(
            system_prompt="You are a mastery assessment engine. Output only JSON.",
            history=[],
            user_message=prompt,
            temperature=settings.TEMP_ANALYTICAL
        )
        
        try:
            # Simple cleanup in case LLM adds markdown
            if "```json" in raw_json:
                raw_json = raw_json.split("```json")[1].split("```")[0]
            data = json.loads(raw_json)
            
            # Compute cognitive profiles and readiness mathematically to ensure steady progression
            recall = 1.0 if data.get("recall_milestone") else 0.0
            conceptual = 1.0 if data.get("conceptual_milestone") else 0.0
            application = 1.0 if data.get("application_milestone") else 0.0
            
            # Milestones score: Recall (30%), Conceptual (30%), Application (40%)
            milestones_score = (0.3 * recall) + (0.3 * conceptual) + (0.4 * application)
            
            # Overall Readiness combines Milestone Progress (40%) and Keyword Coverage (60%)
            readiness = (0.4 * milestones_score) + (0.6 * keyword_ratio)
            
            return {
                "cognitive_profile": {
                    "recall": recall,
                    "conceptual": conceptual,
                    "application": application,
                    "retention_decay": data.get("retention_decay", 0.5)
                },
                "readiness": round(readiness, 2),
                "justification": f"Milestones: {milestones_score:.1f}, Keyword Coverage: {keyword_ratio * 100:.0f}%",
                "active_misconceptions": data.get("active_misconceptions", [])
            }
        except Exception as e:
            logger.error(f"Failed to parse readiness JSON: {e}")
            return {"readiness": 0.0, "justification": "Parsing error", "active_misconceptions": []}
    async def log_learning_event(self, db, student_id: int, concept_id: str, event_type: str, value: float, duration: int):
        """Logs a granular learning event for future behavioral analysis."""
        await db.execute("""
            INSERT INTO learning_events (student_id, concept_id, event_type, value, duration)
            VALUES (?, ?, ?, ?, ?)
        """, (student_id, concept_id, event_type, value, duration))
        await db.commit()

    async def get_recent_events(self, db, student_id: int, concept_id: str, limit: int = 5) -> List[Dict]:
        """Fetches recent learning events to inform the narrative engine."""
        cursor = await db.execute("""
            SELECT event_type, value, duration, timestamp 
            FROM learning_events 
            WHERE student_id = ? AND concept_id = ? 
            ORDER BY id DESC LIMIT ?
        """, (student_id, concept_id, limit))
        return [dict(r) for r in await cursor.fetchall()]
