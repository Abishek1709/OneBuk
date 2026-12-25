"""
OneBuk / IAECLS — Authoritative Active Learning Context Engine
=============================================================
Provides the single authoritative source of truth for the active learning environment.
Represents student, session, book, chapter, topic, subject, concept, source document,
retrieval scope, and learner state reference across service and API boundaries.
"""

import json
import sqlite3
from enum import Enum
from pathlib import Path
from typing import Dict, Any, Optional, List
from datetime import datetime, timezone
from pydantic import BaseModel, Field, model_validator

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DB_PATH = ROOT_DIR / "DATABASE" / "onebuk.db"


class ConversationLifecycleStage(str, Enum):
    """Authoritative state lifecycle transitions across teaching turns."""
    READY = "READY"
    INTENT_RESOLVED = "INTENT_RESOLVED"
    LEARNING_NEED_RESOLVED = "LEARNING_NEED_RESOLVED"
    TEACHING_PLAN_SELECTED = "TEACHING_PLAN_SELECTED"
    CONTENT_GROUNDED = "CONTENT_GROUNDED"
    RESPONSE_VALIDATED = "RESPONSE_VALIDATED"
    RESPONSE_RENDERED = "RESPONSE_RENDERED"
    WAITING_FOR_STUDENT = "WAITING_FOR_STUDENT"
    RESPONSE_EVALUATED = "RESPONSE_EVALUATED"
    NEXT_STEP_SELECTED = "NEXT_STEP_SELECTED"


class ActiveLearningContext(BaseModel):
    """
    Authoritative Active Learning Context representing the exact active learning state.
    """
    student_id: int = 1
    session_id: str = ""
    book_id: str = "science"
    chapter_id: Optional[str] = None
    topic_id: str = "ncert_physics_class10_electricity"
    topic_label: str = "Electric Circuits"
    subject: str = "Physics"
    concept_id: str = "EC_05"
    current_concept_id: str = "EC_05"
    lesson_id: str = "EC_05"
    knowledge_pack_id: Optional[str] = "physics_electricity"
    conversation_id: str = ""
    document_id: Optional[str] = None
    version: str = "1.0.0"
    source_filename: Optional[str] = None
    source_hash: Optional[str] = None
    retrieval_scope: Dict[str, Any] = Field(default_factory=dict)
    learner_state_ref: Dict[str, Any] = Field(default_factory=dict)
    current_task_id: Optional[str] = None
    current_activity_id: Optional[str] = None
    learning_goal: Optional[str] = "CURRICULUM_MASTERY"
    lifecycle_stage: str = ConversationLifecycleStage.READY.value
    teaching_state: Dict[str, Any] = Field(default_factory=dict)
    suggested_activity: Optional[Dict[str, Any]] = None
    activity_state: str = "IDLE"
    last_completed_activity: Optional[Dict[str, Any]] = None
    updated_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def transition_lifecycle(self, stage: ConversationLifecycleStage | str) -> None:
        """Transitions the conversation lifecycle state."""
        val = stage.value if isinstance(stage, ConversationLifecycleStage) else str(stage)
        self.lifecycle_stage = val
        self.teaching_state["lifecycle_stage"] = val
        self.updated_at = datetime.now(timezone.utc).isoformat()

    def set_pending_check(self, question: str, concept_id: str, objective: str = "") -> None:
        """Sets a pending understanding-check question."""
        self.teaching_state["pending_check_question"] = question
        self.teaching_state["pending_check_concept"] = concept_id
        self.teaching_state["pending_check_objective"] = objective
        self.teaching_state["check_answered"] = False
        self.transition_lifecycle(ConversationLifecycleStage.WAITING_FOR_STUDENT)

    def clear_pending_check(self) -> None:
        """Clears the pending check question once answered or dismissed."""
        self.teaching_state.pop("pending_check_question", None)
        self.teaching_state.pop("pending_check_concept", None)
        self.teaching_state.pop("pending_check_objective", None)
        self.teaching_state["check_answered"] = True

    def record_explanation(self, concept_id: str, strategy: str, analogy: Optional[str] = None) -> None:
        """Records the explanation and tracks recently used analogies to prevent repeats."""
        self.teaching_state["last_concept_explained"] = concept_id
        self.teaching_state["last_teaching_strategy"] = strategy
        if analogy:
            analogies = self.teaching_state.get("recently_used_analogies", [])
            if analogy not in analogies:
                analogies.append(analogy)
            self.teaching_state["recently_used_analogies"] = analogies[-5:]

    def get_ordered_objectives(self) -> List[Dict[str, Any]]:
        """Returns ordered curriculum objectives for the active topic."""
        return self.teaching_state.get("ordered_objectives", [])

    def set_ordered_objectives(self, objectives: List[Dict[str, Any]]) -> None:
        """Sets the ordered curriculum objectives."""
        self.teaching_state["ordered_objectives"] = objectives

    def advance_objective(self) -> Optional[str]:
        """Advances to the next ordered objective in the active chapter/topic."""
        objectives = self.get_ordered_objectives()
        if not objectives:
            return None
        current_cid = self.concept_id
        found_current = False
        next_cid = None
        for obj in objectives:
            cid = obj.get("concept_id")
            if found_current:
                next_cid = cid
                break
            if cid == current_cid:
                found_current = True
        if next_cid:
            self.concept_id = next_cid
            self.current_concept_id = next_cid
            self.lesson_id = next_cid
            self.teaching_state["current_concept_id"] = next_cid
            self.transition_lifecycle(ConversationLifecycleStage.NEXT_STEP_SELECTED)
            return next_cid
        return None

    @model_validator(mode="before")
    @classmethod
    def sync_aliases(cls, values: Any) -> Any:
        if isinstance(values, dict):
            # Sync session_id and conversation_id
            sid = values.get("session_id") or values.get("conversation_id")
            if not sid:
                bid = values.get("book_id", "book")
                tid = values.get("topic_id", "topic")
                st_id = values.get("student_id", 1)
                sid = f"sess_{st_id}_{bid}_{tid}"
            values["session_id"] = sid
            values["conversation_id"] = sid

            # Sync concept_id, current_concept_id, and lesson_id
            cid = values.get("concept_id") or values.get("current_concept_id") or values.get("lesson_id") or "CONCEPT_01"
            values["concept_id"] = cid
            values["current_concept_id"] = cid
            values["lesson_id"] = cid

            # Ensure retrieval_scope has required boundaries
            if not values.get("retrieval_scope"):
                values["retrieval_scope"] = {
                    "book_id": str(values.get("book_id", "")),
                    "topic_id": values.get("topic_id", ""),
                    "chapter_id": values.get("chapter_id"),
                    "subject": values.get("subject", "")
                }
        return values


class ActiveContextStore:
    """Persistent SQLite store for ActiveLearningContext per student."""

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
                CREATE TABLE IF NOT EXISTS active_learning_contexts (
                    student_id INTEGER PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    book_id TEXT NOT NULL,
                    chapter_id TEXT,
                    topic_id TEXT NOT NULL,
                    topic_label TEXT NOT NULL,
                    subject TEXT NOT NULL,
                    concept_id TEXT NOT NULL,
                    lesson_id TEXT NOT NULL,
                    knowledge_pack_id TEXT,
                    current_concept_id TEXT NOT NULL,
                    conversation_id TEXT NOT NULL,
                    document_id TEXT,
                    version TEXT DEFAULT '1.0.0',
                    source_filename TEXT,
                    source_hash TEXT,
                    retrieval_scope_json TEXT,
                    learner_state_ref_json TEXT,
                    current_task_id TEXT,
                    current_activity_id TEXT,
                    learning_goal TEXT DEFAULT 'CURRICULUM_MASTERY',
                    teaching_state_json TEXT,
                    suggested_activity_json TEXT,
                    activity_state TEXT DEFAULT 'IDLE',
                    last_completed_activity_json TEXT,
                    updated_at TEXT NOT NULL
                );
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS suspended_learning_contexts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id INTEGER NOT NULL,
                    context_json TEXT NOT NULL,
                    suspended_at TEXT NOT NULL
                );
            """)
            # Auto-migrate columns if old schema exists
            cur = conn.cursor()
            cur.execute("PRAGMA table_info(active_learning_contexts);")
            cols = {r["name"] for r in cur.fetchall()}
            needed = {
                "session_id": "TEXT NOT NULL DEFAULT ''",
                "chapter_id": "TEXT",
                "concept_id": "TEXT NOT NULL DEFAULT ''",
                "document_id": "TEXT",
                "version": "TEXT DEFAULT '1.0.0'",
                "source_filename": "TEXT",
                "source_hash": "TEXT",
                "retrieval_scope_json": "TEXT",
                "learner_state_ref_json": "TEXT",
                "learning_goal": "TEXT DEFAULT 'CURRICULUM_MASTERY'",
                "teaching_state_json": "TEXT",
                "suggested_activity_json": "TEXT",
                "activity_state": "TEXT DEFAULT 'IDLE'",
                "last_completed_activity_json": "TEXT"
            }
            for col, col_def in needed.items():
                if col not in cols:
                    try:
                        conn.execute(f"ALTER TABLE active_learning_contexts ADD COLUMN {col} {col_def};")
                    except Exception:
                        pass
            conn.commit()

    def get_context(self, student_id: int = 1) -> ActiveLearningContext:
        with self._get_conn() as conn:
            row = conn.execute(
                "SELECT * FROM active_learning_contexts WHERE student_id = ?",
                (student_id,)
            ).fetchone()
            if row:
                d = dict(row)
                ret_scope = {}
                if d.get("retrieval_scope_json"):
                    try:
                        ret_scope = json.loads(d["retrieval_scope_json"])
                    except Exception:
                        pass
                learner_ref = {}
                if d.get("learner_state_ref_json"):
                    try:
                        learner_ref = json.loads(d["learner_state_ref_json"])
                    except Exception:
                        pass
                teaching_state = {}
                if d.get("teaching_state_json"):
                    try:
                        teaching_state = json.loads(d["teaching_state_json"])
                    except Exception:
                        pass
                suggested_activity = None
                if d.get("suggested_activity_json"):
                    try:
                        suggested_activity = json.loads(d["suggested_activity_json"])
                    except Exception:
                        pass
                last_completed = None
                if d.get("last_completed_activity_json"):
                    try:
                        last_completed = json.loads(d["last_completed_activity_json"])
                    except Exception:
                        pass

                return ActiveLearningContext(
                    student_id=d["student_id"],
                    session_id=d.get("session_id") or d.get("conversation_id", ""),
                    book_id=d["book_id"],
                    chapter_id=d.get("chapter_id"),
                    topic_id=d["topic_id"],
                    topic_label=d["topic_label"],
                    subject=d["subject"],
                    concept_id=d.get("concept_id") or d.get("current_concept_id", "CONCEPT_01"),
                    current_concept_id=d.get("current_concept_id") or d.get("concept_id", "CONCEPT_01"),
                    lesson_id=d.get("lesson_id", "CONCEPT_01"),
                    knowledge_pack_id=d.get("knowledge_pack_id"),
                    conversation_id=d.get("conversation_id", ""),
                    document_id=d.get("document_id"),
                    version=d.get("version", "1.0.0"),
                    source_filename=d.get("source_filename"),
                    source_hash=d.get("source_hash"),
                    retrieval_scope=ret_scope,
                    learner_state_ref=learner_ref,
                    current_task_id=d.get("current_task_id"),
                    current_activity_id=d.get("current_activity_id"),
                    learning_goal=d.get("learning_goal") or "CURRICULUM_MASTERY",
                    lifecycle_stage=teaching_state.get("lifecycle_stage", ConversationLifecycleStage.READY.value),
                    teaching_state=teaching_state,
                    suggested_activity=suggested_activity,
                    activity_state=d.get("activity_state") or "IDLE",
                    last_completed_activity=last_completed,
                    updated_at=d["updated_at"]
                )

            # Default initial context
            default_ctx = ActiveLearningContext(student_id=student_id)
            self.save_context(default_ctx)
            return default_ctx

    def save_context(self, ctx: ActiveLearningContext) -> ActiveLearningContext:
        ctx.updated_at = datetime.now(timezone.utc).isoformat()
        with self._get_conn() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO active_learning_contexts (
                    student_id, session_id, book_id, chapter_id, topic_id, topic_label, subject,
                    concept_id, lesson_id, knowledge_pack_id, current_concept_id,
                    conversation_id, document_id, version, source_filename, source_hash,
                    retrieval_scope_json, learner_state_ref_json, current_task_id, current_activity_id,
                    learning_goal, teaching_state_json, suggested_activity_json, activity_state,
                    last_completed_activity_json, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                ctx.student_id, ctx.session_id, ctx.book_id, ctx.chapter_id, ctx.topic_id, ctx.topic_label, ctx.subject,
                ctx.concept_id, ctx.lesson_id, ctx.knowledge_pack_id, ctx.current_concept_id,
                ctx.conversation_id, ctx.document_id, ctx.version, ctx.source_filename, ctx.source_hash,
                json.dumps(ctx.retrieval_scope), json.dumps(ctx.learner_state_ref),
                ctx.current_task_id, ctx.current_activity_id,
                ctx.learning_goal, json.dumps(ctx.teaching_state),
                json.dumps(ctx.suggested_activity) if ctx.suggested_activity else None,
                ctx.activity_state,
                json.dumps(ctx.last_completed_activity) if ctx.last_completed_activity else None,
                ctx.updated_at
            ))
            conn.commit()
        return ctx

    def update_teaching_state(self, student_id: int, teaching_state: Dict[str, Any]) -> ActiveLearningContext:
        ctx = self.get_context(student_id)
        ctx.teaching_state.update(teaching_state)
        return self.save_context(ctx)

    def set_suggested_activity(self, student_id: int, activity: Dict[str, Any]) -> ActiveLearningContext:
        ctx = self.get_context(student_id)
        ctx.suggested_activity = activity
        ctx.activity_state = activity.get("status", "PENDING_APPROVAL")
        ctx.current_activity_id = activity.get("activity_id") or activity.get("module_id")
        return self.save_context(ctx)

    def update_activity_status(self, student_id: int, status: str, outcome: Optional[Dict[str, Any]] = None) -> ActiveLearningContext:
        ctx = self.get_context(student_id)
        ctx.activity_state = status
        if ctx.suggested_activity:
            ctx.suggested_activity["status"] = status
        if outcome:
            ctx.last_completed_activity = outcome
        return self.save_context(ctx)

    def switch_topic(
        self,
        student_id: int,
        book_id: str,
        topic_id: str,
        topic_label: Optional[str] = None,
        subject: Optional[str] = None,
        chapter_id: Optional[str] = None,
        default_concept: Optional[str] = None,
        knowledge_pack_id: Optional[str] = None
    ) -> ActiveLearningContext:
        """
        Atomically switches the authoritative learning context to a new topic.
        Resolves real book metadata, concepts, and student learner state.
        """
        resolved_subject = subject or "General"
        resolved_label = topic_label or topic_id.replace("_", " ").title()
        resolved_concept = default_concept
        source_filename = None
        source_hash = None
        doc_id = None

        with self._get_conn() as conn:
            # 1. Inspect book_sources if numeric or matching id
            try:
                b_row = None
                if str(book_id).isdigit():
                    b_row = conn.execute("SELECT * FROM book_sources WHERE id = ?", (int(book_id),)).fetchone()
                else:
                    b_row = conn.execute("SELECT * FROM book_sources WHERE LOWER(filename) LIKE ? OR LOWER(title) LIKE ?",
                                         (f"%{book_id}%", f"%{book_id}%")).fetchone()
                if b_row:
                    source_filename = b_row["filename"]
                    if not subject or subject == "General":
                        resolved_subject = b_row["subject"] or resolved_subject
                    doc_id = f"doc_book_{b_row['id']}"
            except Exception:
                pass

            # 2. Inspect dynamic_nodes to find concepts belonging to this topic & book
            if not resolved_concept:
                try:
                    cur = conn.cursor()
                    n_row = None
                    if str(book_id).isdigit():
                        n_row = cur.execute(
                            "SELECT concept_id, label FROM dynamic_nodes WHERE book_id = ? AND (? LIKE '%' || LOWER(topic) || '%' OR LOWER(topic) LIKE ?) ORDER BY id ASC LIMIT 1",
                            (int(book_id), topic_id.lower(), f"%{topic_id.lower()}%")
                        ).fetchone()
                        if not n_row:
                            n_row = cur.execute(
                                "SELECT concept_id, label FROM dynamic_nodes WHERE book_id = ? ORDER BY id ASC LIMIT 1",
                                (int(book_id),)
                            ).fetchone()
                    if not n_row and topic_id:
                        n_row = cur.execute(
                            "SELECT concept_id, label FROM dynamic_nodes WHERE ? LIKE '%' || LOWER(topic) || '%' OR LOWER(topic) LIKE ? ORDER BY id ASC LIMIT 1",
                            (topic_id.lower(), f"%{topic_id.lower()}%")
                        ).fetchone()
                    if n_row:
                        resolved_concept = n_row["concept_id"]
                except Exception:
                    pass

            # 3. Fallback to topic_id-derived concept if none found in dynamic_nodes
            if not resolved_concept:
                resolved_concept = f"{topic_id.upper()[:6]}_01"

            # 4. Fetch learner state for the student on this topic / concept
            learner_state = {"mastery_score": 0.0, "status": "NOT_STARTED", "p_learned": 0.1}
            try:
                m_row = conn.execute(
                    "SELECT mastery_score, status, p_learned FROM student_concept_state WHERE student_id = ? AND concept_id = ?",
                    (student_id, resolved_concept)
                ).fetchone()
                if m_row:
                    learner_state = {
                        "mastery_score": float(m_row["mastery_score"] or 0.0),
                        "status": m_row["status"] or "LEARNING",
                        "p_learned": float(m_row["p_learned"] or 0.1)
                    }
                else:
                    # Check mastery table
                    m2 = conn.execute(
                        "SELECT level FROM mastery WHERE student_id = ? AND concept_id = ?",
                        (student_id, resolved_concept)
                    ).fetchone()
                    if m2:
                        learner_state = {"mastery_score": float(m2["level"] or 0.0) * 100.0, "status": "LEARNING", "p_learned": float(m2["level"] or 0.1)}
            except Exception:
                pass

        # 5. Deterministic topic session ID
        session_id = f"sess_{student_id}_{book_id}_{topic_id}"

        # 6. Build scoped retrieval boundary
        ret_scope = {
            "book_id": str(book_id),
            "topic_id": topic_id,
            "chapter_id": chapter_id,
            "subject": resolved_subject
        }

        new_ctx = ActiveLearningContext(
            student_id=student_id,
            session_id=session_id,
            book_id=str(book_id),
            chapter_id=chapter_id,
            topic_id=topic_id,
            topic_label=resolved_label,
            subject=resolved_subject,
            concept_id=resolved_concept,
            current_concept_id=resolved_concept,
            lesson_id=resolved_concept,
            knowledge_pack_id=knowledge_pack_id or f"{resolved_subject.lower()}_{topic_id}",
            conversation_id=session_id,
            document_id=doc_id,
            version="1.0.0",
            source_filename=source_filename,
            source_hash=source_hash,
            retrieval_scope=ret_scope,
            learner_state_ref=learner_state,
            current_task_id=None,
            current_activity_id=None,
            learning_goal="CURRICULUM_MASTERY",
            teaching_state={},
            suggested_activity=None,
            activity_state="IDLE",
            last_completed_activity=None
        )
        return self.save_context(new_ctx)

    def activate_context(
        self,
        student_id: int,
        book_id: str,
        topic_id: str,
        concept_id: Optional[str] = None,
        chapter_id: Optional[str] = None,
        topic_label: Optional[str] = None,
        subject: Optional[str] = None
    ) -> ActiveLearningContext:
        """Explicit lifecycle method: Activates a new context for the learner."""
        ctx = self.switch_topic(
            student_id=student_id,
            book_id=book_id,
            topic_id=topic_id,
            topic_label=topic_label,
            subject=subject,
            chapter_id=chapter_id,
            default_concept=concept_id
        )
        ctx.activity_state = "ACTIVE"
        return self.save_context(ctx)

    def update_context(
        self,
        student_id: int,
        **kwargs: Any
    ) -> ActiveLearningContext:
        """Explicit lifecycle method: Selectively updates fields on the active context."""
        ctx = self.get_context(student_id)
        for key, val in kwargs.items():
            if hasattr(ctx, key) and val is not None:
                setattr(ctx, key, val)
        return self.save_context(ctx)

    def suspend_context(self, student_id: int) -> bool:
        """Explicit lifecycle method: Suspends the active context, snapshotting it to DB."""
        ctx = self.get_context(student_id)
        ctx_json = ctx.json()
        now_str = datetime.now(timezone.utc).isoformat()
        try:
            with self._get_conn() as conn:
                conn.execute(
                    "INSERT INTO suspended_learning_contexts (student_id, context_json, suspended_at) VALUES (?, ?, ?)",
                    (student_id, ctx_json, now_str)
                )
            ctx.activity_state = "SUSPENDED"
            self.save_context(ctx)
            return True
        except Exception as e:
            print(f"⚠️ suspend_context error: {e}")
            return False

    def restore_context(self, student_id: int) -> Optional[ActiveLearningContext]:
        """Explicit lifecycle method: Restores the most recently suspended context."""
        try:
            with self._get_conn() as conn:
                row = conn.execute(
                    "SELECT context_json FROM suspended_learning_contexts WHERE student_id = ? ORDER BY id DESC LIMIT 1",
                    (student_id,)
                ).fetchone()
                if row and row["context_json"]:
                    data = json.loads(row["context_json"])
                    ctx = ActiveLearningContext(**data)
                    ctx.activity_state = "ACTIVE"
                    return self.save_context(ctx)
        except Exception as e:
            print(f"⚠️ restore_context error: {e}")
        return None

    def clear_invalid_context(self, student_id: int) -> ActiveLearningContext:
        """Explicit lifecycle method: Clears corrupted context and restores valid baseline."""
        try:
            with self._get_conn() as conn:
                conn.execute("DELETE FROM active_learning_contexts WHERE student_id = ?", (student_id,))
        except Exception:
            pass
        return self.get_context(student_id)


active_context_store = ActiveContextStore()