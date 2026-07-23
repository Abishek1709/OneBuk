"""
Phase 3: Thinking Path Reconstruction Engine.
Reconstructs the student's reasoning chain from their response,
maps each step to graph concepts, and identifies the exact break-point.
"""
import json
import logging
from typing import Dict, List, Optional
from models.llm import generate_response
from config import settings

logger = logging.getLogger("onebuk.thinking_path")


class ThinkingStep:
    """A single step in a reconstructed reasoning chain."""
    def __init__(self, step_number: int, description: str, correct: bool, concept_id: str = None, note: str = ""):
        self.step_number = step_number
        self.description = description
        self.correct = correct
        self.concept_id = concept_id
        self.note = note

    def to_dict(self) -> Dict:
        return {
            "step": self.step_number,
            "description": self.description,
            "correct": self.correct,
            "concept_id": self.concept_id,
            "note": self.note
        }


class ThinkingPath:
    """A complete reconstructed reasoning chain."""
    def __init__(self, steps: List[ThinkingStep], break_point: Optional[int] = None):
        self.steps = steps
        self.break_point = break_point  # Step number where reasoning failed

    @property
    def is_valid(self) -> bool:
        return self.break_point is None

    @property
    def summary(self) -> str:
        parts = []
        for s in self.steps:
            mark = "✓" if s.correct else "✗ BREAK"
            parts.append(f"[Step {s.step_number}: {s.description} {mark}]")
        return " → ".join(parts)

    def to_dict(self) -> Dict:
        return {
            "steps": [s.to_dict() for s in self.steps],
            "break_point": self.break_point,
            "is_valid": self.is_valid,
            "summary": self.summary
        }


class ThinkingPathEngine:
    """
    Reconstructs and analyzes the student's reasoning process.
    Instead of evaluating only the final answer, this traces the
    logical chain to find the exact point of confusion.
    """

    RECONSTRUCTION_PROMPT = """You are a cognitive reasoning analyst. Analyze the student's response and reconstruct their thinking path.

CONCEPT BEING STUDIED: {concept_label}
STUDENT'S RESPONSE: {student_message}
TUTOR'S PREVIOUS QUESTION: {tutor_question}

TASK:
Break down the student's reasoning into discrete logical steps.
For each step, determine:
1. What logical claim or assumption the student made
2. Whether that step is correct or incorrect
3. If incorrect, what the specific error is

Output ONLY valid JSON:
{{
  "steps": [
    {{
      "step": 1,
      "description": "what the student claimed or assumed",
      "correct": true/false,
      "note": "explanation of error if incorrect, empty if correct"
    }}
  ],
  "break_point": null or step_number_where_reasoning_failed,
  "was_breakthrough": false,
  "reasoning_quality": "surface|procedural|conceptual|creative"
}}"""

    async def reconstruct(self, concept_label: str, student_message: str, tutor_question: str) -> ThinkingPath:
        """Reconstructs the student's thinking path from their response."""
        try:
            prompt = self.RECONSTRUCTION_PROMPT.format(
                concept_label=concept_label,
                student_message=student_message,
                tutor_question=tutor_question
            )

            raw = await generate_response(
                system_prompt="You are a precise reasoning analyst. Output only valid JSON.",
                history=[],
                user_message=prompt,
                temperature=settings.TEMP_ANALYTICAL
            )

            if "```json" in raw:
                raw = raw.split("```json")[1].split("```")[0]
            data = json.loads(raw.strip())

            steps = []
            for s in data.get("steps", []):
                steps.append(ThinkingStep(
                    step_number=s["step"],
                    description=s["description"],
                    correct=s["correct"],
                    note=s.get("note", "")
                ))

            return ThinkingPath(
                steps=steps,
                break_point=data.get("break_point")
            )

        except Exception as e:
            logger.error(f"Thinking path reconstruction failed: {e}")
            return ThinkingPath(steps=[], break_point=None)

    async def persist(self, db, session_id: int, student_id: int, concept_id: str, path: ThinkingPath):
        """Stores the thinking path for long-term analysis."""
        await db.execute("""
            INSERT INTO thinking_paths (session_id, student_id, concept_id, path_data, break_point)
            VALUES (?, ?, ?, ?, ?)
        """, (session_id, student_id, concept_id, json.dumps(path.to_dict()), path.break_point))
        await db.commit()
