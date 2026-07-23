"""
Phase 4: Recovery Intelligence & Misconception Fingerprinting.
Classifies student struggle behavior and identifies persistent reasoning patterns.
"""
import json
import logging
from typing import Dict, List, Optional
from datetime import datetime

logger = logging.getLogger("onebuk.recovery")


class RecoveryType:
    SELF_CORRECTOR = "self_corrector"      # Fixes mistakes after a single hint
    NEEDS_SCAFFOLDING = "needs_scaffolding" # Needs explicit decomposition
    GIVES_UP = "gives_up"                   # Stops trying after 2+ failures
    UNKNOWN = "unknown"


class MisconceptionFingerprint:
    """
    A behavioral reasoning pattern, not just a label.
    Example: "Consistently confuses velocity with acceleration"
    """
    def __init__(self, pattern_id: str, description: str, frequency: int, concepts: List[str]):
        self.pattern_id = pattern_id
        self.description = description
        self.frequency = frequency
        self.concepts = concepts

    def to_dict(self) -> Dict:
        return {
            "pattern_id": self.pattern_id,
            "description": self.description,
            "frequency": self.frequency,
            "concepts": self.concepts
        }


class RecoveryEngine:
    """
    Tracks struggle patterns and classifies student recovery behavior.
    Used by the Session Mode Engine to decide how aggressively to intervene.
    """

    @staticmethod
    async def get_struggle_streak(db, student_id: int, concept_id: str) -> int:
        """Returns the number of consecutive recent struggle events."""
        cursor = await db.execute("""
            SELECT event_type FROM learning_events 
            WHERE student_id = ? AND concept_id = ? 
            ORDER BY id DESC LIMIT 10
        """, (student_id, concept_id))
        rows = await cursor.fetchall()

        streak = 0
        for row in rows:
            if row["event_type"] == "struggle":
                streak += 1
            else:
                break
        return streak

    @staticmethod
    async def classify_recovery_behavior(db, student_id: int, concept_id: str) -> str:
        """
        Analyzes the event history to classify how the student recovers from mistakes.
        Looks at the pattern of struggle → success transitions.
        """
        cursor = await db.execute("""
            SELECT event_type, value FROM learning_events 
            WHERE student_id = ? AND concept_id = ? 
            ORDER BY id DESC LIMIT 20
        """, (student_id, concept_id))
        rows = await cursor.fetchall()

        if len(rows) < 3:
            return RecoveryType.UNKNOWN

        events = [r["event_type"] for r in rows]

        # Count patterns
        struggle_then_success = 0
        long_struggle_runs = 0
        give_up_signals = 0

        for i in range(len(events) - 1):
            if events[i] == "struggle" and events[i+1] == "success":
                struggle_then_success += 1
            if i < len(events) - 2:
                if events[i] == "struggle" and events[i+1] == "struggle" and events[i+2] == "struggle":
                    long_struggle_runs += 1

        # Count consecutive struggles at the end (most recent)
        end_struggles = 0
        for e in events:
            if e == "struggle":
                end_struggles += 1
            else:
                break

        if end_struggles >= 4:
            return RecoveryType.GIVES_UP
        elif struggle_then_success >= 2:
            return RecoveryType.SELF_CORRECTOR
        elif long_struggle_runs >= 1:
            return RecoveryType.NEEDS_SCAFFOLDING
        else:
            return RecoveryType.UNKNOWN

    @staticmethod
    async def detect_breakthrough(db, student_id: int, concept_id: str) -> bool:
        """
        A breakthrough is when the student transitions from 2+ struggles to a success.
        This signals the system to enter REFLECTIVE mode.
        """
        cursor = await db.execute("""
            SELECT event_type FROM learning_events 
            WHERE student_id = ? AND concept_id = ? 
            ORDER BY id DESC LIMIT 3
        """, (student_id, concept_id))
        rows = await cursor.fetchall()
        events = [r["event_type"] for r in rows]

        # Pattern: [success, struggle, struggle] (most recent first)
        if len(events) >= 3 and events[0] == "success" and events[1] == "struggle" and events[2] == "struggle":
            return True
        return False

    @staticmethod
    async def get_misconception_fingerprints(db, student_id: int) -> List[MisconceptionFingerprint]:
        """
        Analyzes cross-concept struggle patterns to identify persistent misconception behaviors.
        Returns behavioral fingerprints, not just labels.
        """
        cursor = await db.execute("""
            SELECT concept_id, COUNT(*) as struggle_count 
            FROM learning_events 
            WHERE student_id = ? AND event_type = 'struggle'
            GROUP BY concept_id 
            HAVING struggle_count >= 3
            ORDER BY struggle_count DESC
            LIMIT 5
        """, (student_id,))
        rows = await cursor.fetchall()

        fingerprints = []
        for row in rows:
            fingerprints.append(MisconceptionFingerprint(
                pattern_id=f"persistent_struggle_{row['concept_id']}",
                description=f"Persistent difficulty with {row['concept_id'].replace('_', ' ')} ({row['struggle_count']} struggle events)",
                frequency=row["struggle_count"],
                concepts=[row["concept_id"]]
            ))

        return fingerprints

    @staticmethod
    def get_recovery_directive(recovery_type: str) -> str:
        """Returns additional prompt instructions based on recovery classification."""
        directives = {
            RecoveryType.SELF_CORRECTOR: (
                "This student typically self-corrects after a single hint. "
                "Give minimal scaffolding — a nudge is enough. Trust their process."
            ),
            RecoveryType.NEEDS_SCAFFOLDING: (
                "This student needs explicit step-by-step decomposition to recover. "
                "Break the problem into the smallest possible sub-questions. "
                "Walk them through each step individually."
            ),
            RecoveryType.GIVES_UP: (
                "CRITICAL: This student tends to give up after repeated failures. "
                "You MUST prioritize emotional stabilization. Acknowledge the difficulty. "
                "Switch to a concrete, tangible example. Do NOT ask another abstract question. "
                "Consider suggesting a brief pause or a different approach entirely."
            ),
            RecoveryType.UNKNOWN: "Adapt your scaffolding based on the student's responses."
        }
        return directives.get(recovery_type, directives[RecoveryType.UNKNOWN])
