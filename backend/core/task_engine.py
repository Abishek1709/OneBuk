"""
OneBuk / IAECLS — State-Machine Task Engine (Phase 6.4)
======================================================
Formal finite-state machine governing learner task progression:
CREATED -> ACTIVE -> IN_PROGRESS -> BLOCKED -> COMPLETED / ABANDONED (+ PAUSED).

Features:
1. Step-wise empirical progress tracking (Hypothesis -> Build -> Measure -> Reflect).
2. Cognitive block detection and dynamic scaffolding trigger (HIGH -> MODERATE).
3. Multi-session pause and resume persistence in SQLite.
4. Terminal state immutability.
5. High-throughput cached connection with synchronous=NORMAL for sub-millisecond execution.
"""

import json
import uuid
import sqlite3
from enum import Enum
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field

DB_PATH = Path(__file__).resolve().parent.parent.parent / "DATABASE" / "onebuk.db"


class TaskState(str, Enum):
    CREATED = "CREATED"
    ACTIVE = "ACTIVE"
    IN_PROGRESS = "IN_PROGRESS"
    PAUSED = "PAUSED"
    BLOCKED = "BLOCKED"
    COMPLETED = "COMPLETED"
    ABANDONED = "ABANDONED"


class TaskAction(str, Enum):
    START = "START"
    EXECUTE_STEP = "EXECUTE_STEP"
    BLOCK = "BLOCK"
    UNBLOCK = "UNBLOCK"
    PAUSE = "PAUSE"
    RESUME = "RESUME"
    COMPLETE = "COMPLETE"
    ABANDON = "ABANDON"


class TaskInstance(BaseModel):
    instance_id: str
    task_id: str
    student_id: int
    session_id: str
    state: TaskState
    current_step: int = 1
    total_steps: int = 4
    progress_pct: float = 0.0
    step_data: Dict[str, Any] = Field(default_factory=dict)
    scaffolding_level: str = "NONE"
    block_reason: Optional[str] = None
    started_at: str
    updated_at: str
    completed_at: Optional[str] = None


class TaskEngine:
    """
    Authoritative state-machine coordinator for interactive learning tasks.
    """

    ALLOWED_TRANSITIONS = {
        TaskState.CREATED: [TaskAction.START, TaskAction.ABANDON],
        TaskState.ACTIVE: [TaskAction.EXECUTE_STEP, TaskAction.PAUSE, TaskAction.BLOCK, TaskAction.COMPLETE, TaskAction.ABANDON],
        TaskState.IN_PROGRESS: [TaskAction.EXECUTE_STEP, TaskAction.PAUSE, TaskAction.BLOCK, TaskAction.COMPLETE, TaskAction.ABANDON],
        TaskState.PAUSED: [TaskAction.RESUME, TaskAction.ABANDON],
        TaskState.BLOCKED: [TaskAction.UNBLOCK, TaskAction.PAUSE, TaskAction.ABANDON],
        TaskState.COMPLETED: [],
        TaskState.ABANDONED: []
    }

    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or DB_PATH
        self._conn: Optional[sqlite3.Connection] = None
        self._ensure_task_tables()

    def _get_connection(self) -> sqlite3.Connection:
        """Returns a cached, high-throughput SQLite connection with foreign keys and WAL mode."""
        if self._conn is not None:
            try:
                _ = self._conn.total_changes
            except Exception:
                self._conn = None

        if self._conn is None:
            self._conn = sqlite3.connect(str(self.db_path), timeout=10.0, check_same_thread=False)
            self._conn.row_factory = sqlite3.Row
            self._conn.execute("PRAGMA foreign_keys = ON;")
            self._conn.execute("PRAGMA journal_mode = WAL;")
            self._conn.execute("PRAGMA synchronous = NORMAL;")
            self._conn.execute("PRAGMA busy_timeout = 5000;")
        return self._conn

    def close(self):
        """Closes the cached SQLite connection if open."""
        if self._conn is not None:
            try:
                self._conn.close()
            except Exception:
                pass
            self._conn = None

    def _ensure_task_tables(self):
        """Ensures task_instances table and indexes exist in SQLite."""
        if not self.db_path.exists():
            return
        try:
            conn = self._get_connection()
            conn.execute("""
                CREATE TABLE IF NOT EXISTS task_instances (
                    instance_id TEXT PRIMARY KEY,
                    task_id TEXT NOT NULL,
                    student_id INTEGER NOT NULL,
                    session_id TEXT NOT NULL,
                    state TEXT NOT NULL,
                    current_step INTEGER DEFAULT 1,
                    total_steps INTEGER DEFAULT 4,
                    progress_pct REAL DEFAULT 0.0,
                    step_data_json TEXT,
                    scaffolding_level TEXT DEFAULT 'NONE',
                    block_reason TEXT,
                    started_at DATETIME,
                    updated_at DATETIME,
                    completed_at DATETIME,
                    FOREIGN KEY(student_id) REFERENCES students(student_id)
                );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_task_inst_student ON task_instances(student_id, state);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_task_inst_session ON task_instances(session_id);")
            conn.commit()
        except Exception as e:
            print(f"⚠️ Warning ensuring task_instances table: {e}")

    @staticmethod
    def _row_to_instance(row: sqlite3.Row) -> TaskInstance:
        """Helper to deserialize a sqlite3.Row into a TaskInstance."""
        data = dict(row)
        step_data = json.loads(data.get("step_data_json") or "{}")
        return TaskInstance(
            instance_id=data["instance_id"],
            task_id=data["task_id"],
            student_id=int(data["student_id"]),
            session_id=data["session_id"],
            state=TaskState(data["state"]),
            current_step=int(data["current_step"]),
            total_steps=int(data["total_steps"]),
            progress_pct=float(data["progress_pct"]),
            step_data=step_data,
            scaffolding_level=data.get("scaffolding_level", "NONE"),
            block_reason=data.get("block_reason"),
            started_at=data["started_at"],
            updated_at=data["updated_at"],
            completed_at=data.get("completed_at")
        )

    def create_task_instance(
        self,
        student_id: int,
        task_id: str,
        session_id: str,
        total_steps: int = 4
    ) -> TaskInstance:
        """Initializes a new task instance in CREATED state."""
        instance_id = f"inst_{uuid.uuid4().hex[:12]}"
        now = datetime.now().isoformat()

        conn = self._get_connection()
        conn.execute("INSERT OR IGNORE INTO students (student_id, name) VALUES (?, ?)", (int(student_id), f"Student_{student_id}"))

        conn.execute("""
            INSERT INTO task_instances 
            (instance_id, task_id, student_id, session_id, state, current_step, total_steps, progress_pct, step_data_json, started_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            instance_id, task_id, int(student_id), session_id,
            TaskState.CREATED.value, 1, total_steps, 0.0, json.dumps({}),
            now, now
        ))
        conn.commit()

        return TaskInstance(
            instance_id=instance_id,
            task_id=task_id,
            student_id=int(student_id),
            session_id=session_id,
            state=TaskState.CREATED,
            current_step=1,
            total_steps=total_steps,
            progress_pct=0.0,
            step_data={},
            started_at=now,
            updated_at=now
        )

    def get_task_instance(self, instance_id: str) -> Optional[TaskInstance]:
        """Retrieves a specific task instance by ID."""
        conn = self._get_connection()
        row = conn.execute("SELECT * FROM task_instances WHERE instance_id = ?", (instance_id,)).fetchone()
        if not row:
            return None
        return self._row_to_instance(row)

    def get_active_task(self, student_id: int) -> Optional[TaskInstance]:
        """Returns the current non-terminal task instance for a student if any."""
        conn = self._get_connection()
        row = conn.execute("""
            SELECT * FROM task_instances 
            WHERE student_id = ? AND state IN ('ACTIVE', 'IN_PROGRESS', 'BLOCKED', 'PAUSED')
            ORDER BY updated_at DESC LIMIT 1
        """, (int(student_id),)).fetchone()
        if not row:
            return None
        return self._row_to_instance(row)

    def transition(
        self,
        instance_id: str,
        action: TaskAction,
        payload: Optional[Dict[str, Any]] = None
    ) -> TaskInstance:
        """
        Executes a formal state machine transition on the task instance.
        Enforces allowed transitions, immutable terminal states, and updates progress.
        """
        instance = self.get_task_instance(instance_id)
        if not instance:
            raise ValueError(f"Task instance {instance_id} not found")

        current_state = instance.state
        allowed_actions = self.ALLOWED_TRANSITIONS.get(current_state, [])
        if action not in allowed_actions:
            raise ValueError(f"Invalid transition {action.value} from state {current_state.value}")

        now = datetime.now().isoformat()
        payload = payload or {}
        new_state = current_state
        new_step = instance.current_step
        new_progress = instance.progress_pct
        new_step_data = dict(instance.step_data)
        scaffolding = instance.scaffolding_level
        block_reason = instance.block_reason
        completed_at = instance.completed_at

        if action == TaskAction.START:
            new_state = TaskState.ACTIVE
            new_progress = max(5.0, new_progress)

        elif action == TaskAction.EXECUTE_STEP:
            new_state = TaskState.IN_PROGRESS
            step_num = payload.get("step_number", instance.current_step)
            step_name = payload.get("step_name", f"step_{step_num}")

            # Capture structured empirical data flexibly
            result_data = payload.get("result")
            if result_data is None:
                result_data = payload.get("data")
            if result_data is None:
                result_data = {k: v for k, v in payload.items() if k not in ("step_number", "step_name", "complete")}

            new_step_data[step_name] = result_data
            new_step = min(instance.total_steps, step_num + 1)
            new_progress = round((step_num / float(instance.total_steps)) * 100.0, 1)

            # Check if all steps completed or explicitly marked complete
            if step_num >= instance.total_steps or payload.get("complete", False):
                new_state = TaskState.COMPLETED
                new_progress = 100.0
                completed_at = now

        elif action == TaskAction.BLOCK:
            new_state = TaskState.BLOCKED
            block_reason = payload.get("reason", "Student encountered repeated errors")
            scaffolding = "HIGH"

        elif action == TaskAction.UNBLOCK:
            new_state = TaskState.IN_PROGRESS
            block_reason = None
            scaffolding = "MODERATE"

        elif action == TaskAction.PAUSE:
            new_state = TaskState.PAUSED

        elif action == TaskAction.RESUME:
            new_state = TaskState.IN_PROGRESS

        elif action == TaskAction.COMPLETE:
            new_state = TaskState.COMPLETED
            new_progress = 100.0
            completed_at = now

        elif action == TaskAction.ABANDON:
            new_state = TaskState.ABANDONED

        # Save to SQLite atomically
        conn = self._get_connection()
        conn.execute("""
            UPDATE task_instances SET
                state = ?,
                current_step = ?,
                progress_pct = ?,
                step_data_json = ?,
                scaffolding_level = ?,
                block_reason = ?,
                updated_at = ?,
                completed_at = ?
            WHERE instance_id = ?
        """, (
            new_state.value, new_step, new_progress, json.dumps(new_step_data),
            scaffolding, block_reason, now, completed_at, instance_id
        ))
        conn.commit()

        instance.state = new_state
        instance.current_step = new_step
        instance.progress_pct = new_progress
        instance.step_data = new_step_data
        instance.scaffolding_level = scaffolding
        instance.block_reason = block_reason
        instance.updated_at = now
        instance.completed_at = completed_at
        return instance

    def execute_step(
        self,
        instance_id: str,
        step_number: int,
        step_name: str = "",
        result: Optional[Dict[str, Any]] = None
    ) -> TaskInstance:
        """Convenience method to execute a single task step."""
        return self.transition(
            instance_id,
            TaskAction.EXECUTE_STEP,
            payload={
                "step_number": step_number,
                "step_name": step_name or f"step_{step_number}",
                "result": result or {}
            }
        )

    def block_task(self, instance_id: str, reason: str = "Learner blocked") -> TaskInstance:
        """Convenience method to flag a task as blocked with high scaffolding."""
        return self.transition(instance_id, TaskAction.BLOCK, payload={"reason": reason})

    def unblock_task(self, instance_id: str) -> TaskInstance:
        """Convenience method to unblock a task with moderated scaffolding."""
        return self.transition(instance_id, TaskAction.UNBLOCK)

    def pause_task(self, instance_id: str) -> TaskInstance:
        """Convenience method to pause a task."""
        return self.transition(instance_id, TaskAction.PAUSE)

    def resume_task(self, instance_id: str) -> TaskInstance:
        """Convenience method to resume a task."""
        return self.transition(instance_id, TaskAction.RESUME)

    def pause_session_tasks(self, session_id: str):
        """Pauses all active or in-progress tasks for a session across multi-session trajectories."""
        conn = self._get_connection()
        conn.execute("""
            UPDATE task_instances SET state = 'PAUSED', updated_at = ?
            WHERE session_id = ? AND state IN ('ACTIVE', 'IN_PROGRESS')
        """, (datetime.now().isoformat(), session_id))
        conn.commit()
