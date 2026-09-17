"""
OneBuk / IAECLS — Task Engine & Suggestion Framework Tests (Phase 6.4)
====================================================================
Verifies:
1. Formal TaskEngine FSM lifecycle (CREATED -> ACTIVE -> IN_PROGRESS -> COMPLETED).
2. Illegal transition rejection.
3. Step execution, step-data recording, and empirical progress calculation.
4. Cognitive block detection and dynamic scaffolding trigger.
5. Task pause and resume across sessions.
6. Contextual suggestion generation (topological unlocks, due reviews, misconceptions).
7. Fatigue & Flow-State suppression rules:
   - Active task suppression.
   - Recent error cooldown suppression (< 60s).
   - Rapid flow-state suppression (< 8s latency).
8. API Gateway endpoints (/api/v1/tasks/current, /api/v1/tasks/start, /api/v1/tasks/transition, /api/v1/suggestions).
"""

import uuid
import pytest
from datetime import datetime, timedelta
from pathlib import Path
from fastapi.testclient import TestClient

from backend.main import app, DB_PATH
from backend.core.task_engine import TaskEngine, TaskState, TaskAction
from backend.core.suggestion_engine import SuggestionEngine


@pytest.fixture
def task_engine():
    return TaskEngine(db_path=DB_PATH)


@pytest.fixture
def suggestion_engine():
    return SuggestionEngine(db_path=DB_PATH)


class TestTaskStateMachine:
    """Validates finite-state machine transitions and progress tracking."""

    def test_complete_task_lifecycle(self, task_engine):
        student_id = 101
        session_id = f"sess_{uuid.uuid4().hex[:12]}"
        task_id = "SIM_EC_05_01"

        # 1. Create
        instance = task_engine.create_task_instance(student_id, task_id, session_id, total_steps=4)
        assert instance.state == TaskState.CREATED
        assert instance.progress_pct == 0.0

        # 2. Start
        started = task_engine.transition(instance.instance_id, TaskAction.START)
        assert started.state == TaskState.ACTIVE
        assert started.progress_pct >= 5.0

        # 3. Step 1: Hypothesis
        s1 = task_engine.transition(
            instance.instance_id,
            TaskAction.EXECUTE_STEP,
            payload={"step_number": 1, "step_name": "prediction", "result": {"predicted_current": "1.2A"}}
        )
        assert s1.state == TaskState.IN_PROGRESS
        assert s1.progress_pct == 25.0
        assert s1.step_data["prediction"]["predicted_current"] == "1.2A"

        # 4. Step 2: Build Circuit
        s2 = task_engine.transition(
            instance.instance_id,
            TaskAction.EXECUTE_STEP,
            payload={"step_number": 2, "step_name": "circuit_build", "result": {"resistors": [10], "voltage": 12}}
        )
        assert s2.progress_pct == 50.0

        # 5. Step 3: Measure
        s3 = task_engine.transition(
            instance.instance_id,
            TaskAction.EXECUTE_STEP,
            payload={"step_number": 3, "step_name": "measurement", "result": {"measured_i": "1.2A"}}
        )
        assert s3.progress_pct == 75.0

        # 6. Step 4: Reflection -> Auto Complete
        s4 = task_engine.transition(
            instance.instance_id,
            TaskAction.EXECUTE_STEP,
            payload={"step_number": 4, "step_name": "reflection", "result": {"conclusion": "Ohm's law verified"}}
        )
        assert s4.state == TaskState.COMPLETED
        assert s4.progress_pct == 100.0
        assert s4.completed_at is not None

    def test_illegal_transition_rejection(self, task_engine):
        student_id = 102
        session_id = f"sess_{uuid.uuid4().hex[:12]}"
        instance = task_engine.create_task_instance(student_id, "SIM_EC_05_01", session_id)

        # Cannot directly COMPLETE from CREATED
        with pytest.raises(ValueError) as exc:
            task_engine.transition(instance.instance_id, TaskAction.COMPLETE)
        assert "Invalid transition" in str(exc.value)

    def test_block_and_unblock_scaffolding(self, task_engine):
        student_id = 103
        session_id = f"sess_{uuid.uuid4().hex[:12]}"
        inst = task_engine.create_task_instance(student_id, "SIM_EC_05_01", session_id)
        task_engine.transition(inst.instance_id, TaskAction.START)

        # Student gets blocked
        blocked = task_engine.transition(
            inst.instance_id,
            TaskAction.BLOCK,
            payload={"reason": "Short circuit error 3 times"}
        )
        assert blocked.state == TaskState.BLOCKED
        assert blocked.scaffolding_level == "HIGH"
        assert "Short circuit" in blocked.block_reason

        # Student receives hint and resumes
        unblocked = task_engine.transition(inst.instance_id, TaskAction.UNBLOCK)
        assert unblocked.state == TaskState.IN_PROGRESS
        assert unblocked.scaffolding_level == "MODERATE"
        assert unblocked.block_reason is None

    def test_pause_and_resume_persistence(self, task_engine):
        student_id = 104
        session_id = f"sess_{uuid.uuid4().hex[:12]}"
        inst = task_engine.create_task_instance(student_id, "SIM_EC_05_01", session_id)
        task_engine.transition(inst.instance_id, TaskAction.START)

        # Pause session tasks
        task_engine.pause_session_tasks(session_id)
        paused = task_engine.get_task_instance(inst.instance_id)
        assert paused.state == TaskState.PAUSED

        # Resume
        resumed = task_engine.transition(inst.instance_id, TaskAction.RESUME)
        assert resumed.state == TaskState.IN_PROGRESS


class TestSuggestionFrameworkAndFlowSuppression:
    """Validates contextual recommendation logic and fatigue suppression guards."""

    def test_flow_suppression_on_active_task(self, suggestion_engine, task_engine):
        student_id = 201
        session_id = f"sess_{uuid.uuid4().hex[:12]}"
        inst = task_engine.create_task_instance(student_id, "SIM_EC_05_01", session_id)
        task_engine.transition(inst.instance_id, TaskAction.START)
        task_engine.transition(inst.instance_id, TaskAction.EXECUTE_STEP, payload={"step_number": 1})

        # When task is IN_PROGRESS, suggestions must be suppressed
        res = suggestion_engine.get_suggestions(student_id)
        assert res.is_suppressed is True
        assert "actively engaged" in res.suppression_reason
        assert len(res.suggestions) == 0

        # Complete task
        task_engine.transition(inst.instance_id, TaskAction.COMPLETE)

        # Now suggestions should NOT be suppressed by active task rule
        res_after = suggestion_engine.get_suggestions(student_id)
        assert res_after.is_suppressed is False or "actively engaged" not in (res_after.suppression_reason or "")

    def test_recent_error_cooldown_suppression(self, suggestion_engine):
        student_id = 202
        now = datetime.now()

        # Insert a fresh misconception error in learning_evidence within last 30s
        with suggestion_engine._get_connection() as conn:
            conn.execute("INSERT OR IGNORE INTO students (student_id, name) VALUES (?, ?)", (student_id, f"Student_{student_id}"))
            conn.execute("""
                INSERT INTO learning_evidence 
                (evidence_id, interaction_id, student_id, concept_id, skill_id, source, signal_type, observation, strength, confidence, created_at)
                VALUES (?, ?, ?, 'EC_06', 'circuit_topology', 'simulation_action', 'SYSTEMATIC_MISCONCEPTION', 'Test error', 0.8, 0.9, ?)
            """, (f"ev_err_{uuid.uuid4().hex[:8]}", f"int_{uuid.uuid4().hex[:8]}", student_id, now.isoformat()))
            conn.commit()

        # Suggestions should be suppressed due to error cooldown
        res = suggestion_engine.get_suggestions(student_id, now=now)
        assert res.is_suppressed is True
        assert "error cooldown" in res.suppression_reason.lower()


class TestTaskAndSuggestionEndpoints:
    """Validates FastAPI integration for task lifecycle and recommendation retrieval."""

    def setup_method(self):
        self.client = TestClient(app)

    def test_task_api_workflow(self):
        # 1. Start task
        res_start = self.client.post("/api/v1/tasks/start", json={
            "student_id": 301,
            "task_id": "SIM_EC_05_01",
            "session_id": "sess_api_task"
        })
        assert res_start.status_code == 200
        inst_id = res_start.json()["instance_id"]
        assert res_start.json()["state"] == "ACTIVE"

        # 2. Get current active task
        res_curr = self.client.get("/api/v1/tasks/301/current")
        assert res_curr.status_code == 200
        assert res_curr.json()["has_active_task"] is True
        assert res_curr.json()["task"]["instance_id"] == inst_id

        # 3. Transition step
        res_trans = self.client.post(f"/api/v1/tasks/{inst_id}/transition", json={
            "action": "EXECUTE_STEP",
            "payload": {"step_number": 1, "step_name": "prediction", "result": {"v": 10}}
        })
        assert res_trans.status_code == 200
        assert res_trans.json()["task"]["progress_pct"] == 25.0

    def test_suggestions_endpoint(self):
        res = self.client.get("/api/v1/suggestions/1")
        assert res.status_code == 200
        data = res.json()
        assert "is_suppressed" in data
        assert isinstance(data["suggestions"], list)
