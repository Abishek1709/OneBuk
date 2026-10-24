"""
OneBuk / IAECLS — Dynamic Quiz Engine & Queue Drainage
======================================================
Manages non-repeating quiz question delivery, active queue drainage, answer recording,
and evidence submission to the Student Brain. Ensures that answering a question
permanently retires it from the immediate queue, dynamically requesting or generating
the next appropriate question.
"""

import json
import sqlite3
import uuid
from typing import Dict, List, Any, Optional
from datetime import datetime, timezone
from pathlib import Path

from backend.core.activity_registry import activity_registry, ActivityRecord
from backend.core.governor import Governor
from backend.core.evidence_engine import EvidenceEngine, LearningEvidence

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DB_PATH = ROOT_DIR / "DATABASE" / "onebuk.db"


class DynamicQuizEngine:
    """Manages student quiz history and provides non-repeating dynamic questions."""

    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or DB_PATH
        self._init_db()

    def _get_conn(self) -> sqlite3.Connection:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        with self._get_conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS student_quiz_attempts (
                    attempt_id TEXT PRIMARY KEY,
                    student_id INTEGER NOT NULL,
                    activity_id TEXT NOT NULL,
                    topic_id TEXT NOT NULL,
                    concept_id TEXT NOT NULL,
                    selected_option INTEGER NOT NULL,
                    is_correct INTEGER NOT NULL,
                    time_spent_seconds REAL DEFAULT 0,
                    attempted_at TEXT NOT NULL
                );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_attempts_student ON student_quiz_attempts(student_id, topic_id);")
            conn.commit()

    def get_attempted_activity_ids(self, student_id: int, topic_id: str) -> List[str]:
        with self._get_conn() as conn:
            rows = conn.execute(
                "SELECT DISTINCT activity_id FROM student_quiz_attempts WHERE student_id = ? AND topic_id = ?",
                (student_id, topic_id)
            ).fetchall()
            return [r["activity_id"] for r in rows]

    def get_next_question(self, student_id: int, topic_id: str, concept_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Retrieves the next unattempted question for this student on the active topic.
        If all existing questions have been attempted, requests the Village Production Engine
        to generate a new question dynamically!
        """
        attempted_ids = set(self.get_attempted_activity_ids(student_id, topic_id))
        activities = activity_registry.get_activities_for_topic(topic_id, activity_type="QUIZ", status="READY")

        unattempted = [a for a in activities if a.activity_id not in attempted_ids]

        # Prioritize matching concept_id if provided
        if concept_id:
            concept_matches = [a for a in unattempted if concept_id in a.concept_ids]
            if concept_matches:
                return self._format_question_payload(concept_matches[0])

        if unattempted:
            return self._format_question_payload(unattempted[0])

        # All existing questions attempted! Dynamically request Village to produce another question
        from backend.core.village_production_engine import village_production
        # Resolve concept_id dynamically instead of hardcoding MAG_01
        if not concept_id:
            if activities:
                c_id = activities[0].concept_ids[0]
            else:
                try:
                    from backend.core.active_context import active_context_store
                    ctx = active_context_store.get_context(1)
                    c_id = ctx.current_concept_id if ctx and ctx.current_concept_id else "EC_01"
                except Exception:
                    c_id = "EC_01"
        else:
            c_id = concept_id
        village_production.request_activity("science", topic_id, c_id, "QUIZ", priority=0, force_new=True)

        # Re-fetch ready activities
        fresh = activity_registry.get_activities_for_topic(topic_id, activity_type="QUIZ", status="READY")
        fresh_unattempted = [a for a in fresh if a.activity_id not in attempted_ids]
        if fresh_unattempted:
            return self._format_question_payload(fresh_unattempted[0])

        # Fallback to least recently attempted question if exhaustion occurs
        if activities:
            return self._format_question_payload(activities[0], is_review=True)

        return {
            "activity_id": "none",
            "question": "Great job! You have mastered all currently prepared questions for this topic.",
            "options": [],
            "status": "COMPLETED"
        }

    def record_answer(self, student_id: int, activity_id: str, topic_id: str,
                      concept_id: str, selected_option: int, is_correct: bool,
                      time_spent_seconds: float = 15.0) -> Dict[str, Any]:
        """
        Records the answer, submits evidence to Student Brain, drains question from queue,
        and returns next question preview.
        """
        attempt_id = f"att_{uuid.uuid4().hex[:8]}"
        now = datetime.now(timezone.utc).isoformat()

        with self._get_conn() as conn:
            conn.execute("""
                INSERT INTO student_quiz_attempts (
                    attempt_id, student_id, activity_id, topic_id, concept_id,
                    selected_option, is_correct, time_spent_seconds, attempted_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                attempt_id, student_id, activity_id, topic_id, concept_id,
                selected_option, 1 if is_correct else 0, time_spent_seconds, now
            ))
            conn.commit()

        # Submit to Governor / EvidenceEngine
        governor = Governor(db_path=self.db_path)
        gov_res = governor.process_mcq_action(
            student_id=student_id,
            session_id=f"sess_quiz_{student_id}_{int(datetime.now(timezone.utc).timestamp())}",
            concept_id=concept_id,
            question_id=activity_id,
            selected_answer_text=str(selected_option),
            is_correct=is_correct,
            response_time_seconds=time_spent_seconds,
            hints_requested=0
        )

        # Get next question in queue
        next_q = self.get_next_question(student_id, topic_id, concept_id)

        return {
            "status": "success",
            "attempt_id": attempt_id,
            "is_correct": is_correct,
            "governor_decision": gov_res.get("decision", "CONTINUE"),
            "mastery": gov_res.get("new_mastery", 0.8),
            "next_question": next_q
        }

    def _format_question_payload(self, act: ActivityRecord, is_review: bool = False) -> Dict[str, Any]:
        payload = act.payload or {}
        return {
            "activity_id": act.activity_id,
            "topic_id": act.topic_id,
            "concept_id": act.concept_ids[0] if act.concept_ids else "",
            "title": act.title,
            "question": payload.get("question", act.description),
            "options": payload.get("options", []),
            "difficulty": act.difficulty,
            "is_review": is_review
        }


# Singleton
dynamic_quiz_engine = DynamicQuizEngine()