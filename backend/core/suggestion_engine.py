"""
OneBuk / IAECLS — Contextual Suggestion Framework & Flow Suppression (Phase 6.4)
================================================================================
Generates intelligent next-action recommendations while strictly enforcing
flow-state preservation and fatigue suppression rules.
Features:
1. Curriculum graph unlock recommendations (topological successors).
2. Spaced retrieval practice reminders (Ebbinghaus due review).
3. Targeted misconception remediation tasks.
4. Flow-state fatigue suppression rules:
   - Error cooldown suppression (do not interrupt within 60s of mistake).
   - Rapid flow-state suppression (do not interrupt during rapid fluent interaction).
   - In-progress task non-interference (suppress unsolicited tips when user is building).
"""

import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from pydantic import BaseModel

from backend.core.knowledge_graph import KnowledgeGraph
from backend.core.student_brain import StudentBrain
from backend.core.task_engine import TaskEngine, TaskState

DB_PATH = Path(__file__).resolve().parent.parent.parent / "DATABASE" / "onebuk.db"


class SuggestionItem(BaseModel):
    suggestion_id: str
    suggestion_type: str # UNLOCK_CONCEPT, DUE_REVIEW, REMEDIATE_MISCONCEPTION, CIRCUIT_CHALLENGE
    title: str
    description: str
    target_concept_id: str
    priority_score: float # 0.0 to 1.0 (higher = more urgent)
    action_payload: Dict[str, Any]


class SuggestionResult(BaseModel):
    is_suppressed: bool
    suppression_reason: Optional[str] = None
    suggestions: List[SuggestionItem] = []


class SuggestionEngine:
    """
    Contextual recommendation coordinator with flow-state preservation.
    """

    def __init__(
        self,
        db_path: Optional[Path] = None,
        knowledge_graph: Optional[KnowledgeGraph] = None,
        student_brain: Optional[StudentBrain] = None,
        task_engine: Optional[TaskEngine] = None
    ):
        self.db_path = db_path or DB_PATH
        self.kg = knowledge_graph or KnowledgeGraph(self.db_path)
        self.brain = student_brain or StudentBrain(self.db_path)
        self.task_engine = task_engine or TaskEngine(self.db_path)

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=10.0)
        conn.row_factory = sqlite3.Row
        return conn

    def evaluate_flow_suppression(
        self,
        student_id: int,
        now: Optional[datetime] = None
    ) -> Tuple[bool, Optional[str]]:
        """
        Evaluates fatigue and flow-state suppression rules.
        Returns (is_suppressed, reason).
        """
        curr_time = now or datetime.now()

        # Rule 1: In-Progress Task Non-Interference
        # If student has an active task that is IN_PROGRESS (and NOT blocked), do not interrupt
        active_task = self.task_engine.get_active_task(student_id)
        if active_task and active_task.state == TaskState.IN_PROGRESS:
            return True, "Learner actively engaged in task execution; unsolicited suggestions suppressed."

        conn = self._get_connection()

        # Rule 2: Recent Error Cooldown (60 seconds)
        # If student encountered an error within the last 60 seconds, give cognitive breathing room
        time_limit = (curr_time - timedelta(seconds=60)).isoformat()
        err_row = conn.execute("""
            SELECT created_at FROM learning_evidence 
            WHERE student_id = ? 
              AND signal_type IN ('SYSTEMATIC_MISCONCEPTION', 'SIMULATION_SHORT_CIRCUIT', 'GENERAL_ERROR')
              AND created_at >= ?
            ORDER BY created_at DESC LIMIT 1
        """, (student_id, time_limit)).fetchone()

        if err_row:
            conn.close()
            return True, "Recent error cooldown active; suppressing interruptions to preserve focus."

        # Rule 3: Rapid Flow-State Suppression
        # If student completed 3+ successful interactions with median latency < 10s in last 2 minutes
        flow_limit = (curr_time - timedelta(seconds=120)).isoformat()
        recent_hits = conn.execute("""
            SELECT interaction_type, response_time_seconds, created_at 
            FROM learning_interactions
            WHERE student_id = ? AND created_at >= ?
            ORDER BY created_at DESC LIMIT 5
        """, (student_id, flow_limit)).fetchall()
        conn.close()

        if len(recent_hits) >= 3:
            fast_actions = [h for h in recent_hits if float(h["response_time_seconds"] or 10.0) < 8.0]
            if len(fast_actions) >= 3:
                return True, "Learner in rapid fluent flow state; interruptions suppressed."

        return False, None

    def get_suggestions(
        self,
        student_id: int,
        now: Optional[datetime] = None,
        force_unsuppressed: bool = False
    ) -> SuggestionResult:
        """
        Generates contextual suggestions filtered by flow-state suppression rules.
        """
        curr_time = now or datetime.now()

        # Check suppression rules unless forced
        if not force_unsuppressed:
            is_suppressed, reason = self.evaluate_flow_suppression(student_id, now=curr_time)
            if is_suppressed:
                return SuggestionResult(
                    is_suppressed=True,
                    suppression_reason=reason,
                    suggestions=[]
                )

        suggestions: List[SuggestionItem] = []

        # 1. Check Due Reviews (Ebbinghaus Spaced Retrieval)
        due_reviews = self.brain.get_due_reviews(student_id, at_time=curr_time) if hasattr(self.brain, "get_due_reviews") else []
        for d in due_reviews:
            cid = d["concept_id"]
            cname = self.kg.concepts_data.get(cid, {}).get("name", cid)
            suggestions.append(SuggestionItem(
                suggestion_id=f"sug_rev_{cid}",
                suggestion_type="DUE_REVIEW",
                title=f"Spaced Warmup: {cname}",
                description=f"Memory stability for {cname} has decayed. A quick 1-minute retrieval warmup will restore retention.",
                target_concept_id=cid,
                priority_score=0.90,
                action_payload={"concept_id": cid, "mode": "WARMUP"}
            ))

        # 2. Check Active Misconceptions in SQLite
        conn = self._get_connection()
        misc_rows = conn.execute("""
            SELECT m.misconception_id, m.concept_id, c.name AS concept_name, m.name AS misc_name
            FROM student_active_misconceptions s
            JOIN misconception_catalog m ON s.misconception_id = m.misconception_id
            JOIN concepts c ON m.concept_id = c.concept_id
            WHERE s.student_id = ? AND s.status = 'ACTIVE'
            LIMIT 2
        """, (student_id,)).fetchall()
        conn.close()

        for r in misc_rows:
            suggestions.append(SuggestionItem(
                suggestion_id=f"sug_misc_{r['misconception_id']}",
                suggestion_type="REMEDIATE_MISCONCEPTION",
                title=f"Targeted Challenge: {r['misc_name']}",
                description=f"Let's test an interesting counterexample circuit to clarify {r['concept_name']}.",
                target_concept_id=r["concept_id"],
                priority_score=0.85,
                action_payload={"concept_id": r["concept_id"], "misconception_id": r["misconception_id"]}
            ))

        # 3. Check Topological Unlocks in Knowledge Graph
        all_concepts = self.kg.get_all_concepts()
        for cid in all_concepts:
            state = self.brain.get_concept_state(student_id, cid)
            if state["status"] == "UNLOCKED" and float(state["mastery_score"]) < 25.0:
                cname = self.kg.concepts_data.get(cid, {}).get("name", cid)
                suggestions.append(SuggestionItem(
                    suggestion_id=f"sug_unlock_{cid}",
                    suggestion_type="UNLOCK_CONCEPT",
                    title=f"Explore {cname}",
                    description=f"All prerequisites for {cname} are mastered! You are ready to explore this new concept.",
                    target_concept_id=cid,
                    priority_score=0.75,
                    action_payload={"concept_id": cid, "mode": "LEARN"}
                ))
                break # Only suggest top unlocked frontier concept

        # Sort descending by priority
        suggestions.sort(key=lambda s: s.priority_score, reverse=True)

        return SuggestionResult(
            is_suppressed=False,
            suppression_reason=None,
            suggestions=suggestions[:3]
        )
