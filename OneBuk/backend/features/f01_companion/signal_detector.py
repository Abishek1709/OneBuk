"""
Phase 2: Deep Signal Detection (12-signal cognitive state vector).
Expanded from 5 signals to include cognitive load, confidence-competence gap,
fatigue, abstraction stress, recovery velocity, and meta-awareness.
"""
import json
import logging
from typing import Dict
from models.llm import generate_response

logger = logging.getLogger("onebuk.signals")


class SignalDetector:
    """
    Analyzes user input to extract a 12-dimensional cognitive state vector.
    These signals drive the Cognitive Session Orchestrator.
    """

    SYSTEM_PROMPT = """You are a Cognitive State Analyzer for an adaptive tutoring system.
Analyze the student's message, conversation history, and context to produce a precise cognitive state vector.

CRITICAL DISTINCTIONS:
- CONFIDENCE is how sure the student SOUNDS (linguistic markers: "I know", "definitely", "I think...")
- COMPETENCE is how CORRECT the student actually IS (based on the factual content of their response)
- These are INDEPENDENT. A student can be confidently wrong or uncertainly correct.

Signals to detect (all floats 0.0 to 1.0 unless noted):

1. confusion: How lost is the student? (0=clear, 1=completely lost)
2. frustration: Emotional distress level (0=calm, 1=about to give up)
3. partial_mastery: Student understands parts but has gaps
4. concept_drift: (boolean) Talking about something outside the current concept
5. ready_to_advance: (boolean) Has synthesized the current sub-topic correctly
6. cognitive_load: Mental effort required (0=effortless, 1=overloaded)
7. fatigue: Declining response quality over turns (0=fresh, 1=exhausted)
8. abstraction_stress: Struggling with abstract vs concrete reasoning (0=comfortable, 1=can't abstract)
9. confidence: How SURE the student sounds (linguistic analysis)
10. competence: How CORRECT the student actually is (factual analysis)
11. recovery_velocity: How quickly they bounce back from mistakes (0=slow, 1=fast)
12. meta_awareness: Does the student show awareness of their OWN learning? (0=none, 1=highly reflective)
13. is_mid_thought: (boolean) Student appears to be thinking out loud / not finished yet
14. reasoning_quality: One of "surface", "procedural", "conceptual", "creative"

Output ONLY valid JSON:
{
  "confusion": float,
  "frustration": float,
  "partial_mastery": float,
  "concept_drift": boolean,
  "ready_to_advance": boolean,
  "cognitive_load": float,
  "fatigue": float,
  "abstraction_stress": float,
  "confidence": float,
  "competence": float,
  "recovery_velocity": float,
  "meta_awareness": float,
  "is_mid_thought": boolean,
  "reasoning_quality": "surface|procedural|conceptual|creative",
  "reasoning": "one-line explanation of the dominant cognitive state"
}"""

    DEFAULT_SIGNALS = {
        "confusion": 0.0,
        "frustration": 0.0,
        "partial_mastery": 0.0,
        "concept_drift": False,
        "ready_to_advance": False,
        "cognitive_load": 0.5,
        "fatigue": 0.0,
        "abstraction_stress": 0.0,
        "confidence": 0.5,
        "competence": 0.5,
        "recovery_velocity": 0.5,
        "meta_awareness": 0.3,
        "is_mid_thought": False,
        "reasoning_quality": "surface",
        "reasoning": "Fallback — detection unavailable"
    }

    async def detect(self, user_message: str, history: list) -> Dict:
        """Runs deep cognitive state analysis on the user message."""
        try:
            response_text = await generate_response(
                system_prompt=self.SYSTEM_PROMPT,
                history=history,
                user_message=f"Analyze this student response: {user_message}"
            )

            clean_json = response_text.replace("```json", "").replace("```", "").strip()
            signals = json.loads(clean_json)

            # Ensure all expected keys exist with defaults
            for key, default in self.DEFAULT_SIGNALS.items():
                if key not in signals:
                    signals[key] = default

            logger.info(f"Detected Signals: conf={signals['confidence']:.1f} comp={signals['competence']:.1f} load={signals['cognitive_load']:.1f}")
            return signals

        except Exception as e:
            logger.error(f"Signal detection failed: {e}")
            return dict(self.DEFAULT_SIGNALS)

    @staticmethod
    def has_confidence_competence_gap(signals: Dict) -> bool:
        """Returns True if the student is confidently wrong (illusion of knowing)."""
        return signals.get("confidence", 0) > 0.7 and signals.get("competence", 0) < 0.4

    @staticmethod
    def is_overloaded(signals: Dict) -> bool:
        """Returns True if cognitive load is dangerously high."""
        return signals.get("cognitive_load", 0) > 0.75 or signals.get("fatigue", 0) > 0.7

    @staticmethod
    def is_thinking(signals: Dict) -> bool:
        """Returns True if the student is mid-thought and should not be interrupted."""
        return signals.get("is_mid_thought", False)
