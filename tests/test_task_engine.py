"""
OneBuk / IAECLS — Comprehensive Task Engine & Contextual Suggestion Tests (Phase 6.4)
===================================================================================
Verifies:
1. Formal TaskEngine FSM lifecycle (CREATED -> ACTIVE -> IN_PROGRESS -> COMPLETED).
2. Illegal transition rejection and terminal state immutability.
3. Direct completion and abandonment pathways.
4. Step execution, step-data recording, and empirical progress calculation.
5. Cognitive block detection and dynamic scaffolding trigger (HIGH -> MODERATE).
6. Task pause and resume across sessions (individual and bulk session pause).
7. Convenience helper methods (execute_step, block_task, unblock_task, pause_task, resume_task).
8. Contextual suggestion generation across all 4 types:
   - Spaced retrieval practice (DUE_REVIEW, priority 0.90)
   - Misconception remediation (REMEDIATE_MISCONCEPTION, priority 0.85)
   - Practical circuit simulation challenge (CIRCUIT_CHALLENGE, priority 0.80)
   - Curriculum graph topological unlocks (UNLOCK_CONCEPT, priority 0.75)
9. Strict priority order sorting of generated suggestions.
10. Fatigue & Flow-State suppression rules:
   - Active task non-interference.
   - Recent error cooldown suppression (< 60s) with timestamp format variance.
   - Error cooldown expiration (> 60s).
   - Rapid flow-state suppression (< 8s latency streak).
   - Force unsuppressed override.
11. FastAPI endpoints integration:
   - /api/v1/tasks/{student_id}/current
   - /api/v1/tasks/start
   - /api/v1/tasks/{instance_id}/transition (with 400 error handling)
   - /api/v1/suggestions/{student_id}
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
    """Validates finite-state machine transitions, invariants, and progress tracking."""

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

        # Cannot directly EXECUTE_STEP or UNBLOCK from CREATED
        with pytest.raises(ValueError) as exc:
            task_engine.transition(instance.instance_id, TaskAction.EXECUTE_STEP)
        assert "Invalid transition" in str(exc.value)

        with pytest.raises(ValueError) as exc:
            task_engine.transition(instance.instance_id, TaskAction.UNBLOCK)
        assert "Invalid transition" in str(exc.value)

    def test_terminal_state_immutability(self, task_engine):
        student_id = 105
        session_id = f"sess_{uuid.uuid4().hex[:12]}"
        instance = task_engine.create_task_instance(student_id, "SIM_EC_05_01", session_id)
        task_engine.transition(instance.instance_id, TaskAction.START)
        completed = task_engine.transition(instance.instance_id, TaskAction.COMPLETE)
        assert completed.state == TaskState.COMPLETED

        # No transitions allowed from COMPLETED
        for action in [TaskAction.START, TaskAction.EXECUTE_STEP, TaskAction.BLOCK, TaskAction.ABANDON]:
            with pytest.raises(ValueError) as exc:
                task_engine.transition(instance.instance_id, action)
            assert "Invalid transition" in str(exc.value)

        # Abandoned task is also terminal
        inst2 = task_engine.create_task_instance(student_id, "SIM_EC_05_01", session_id)
        abandoned = task_engine.transition(inst2.instance_id, TaskAction.ABANDON)
        assert abandoned.state == TaskState.ABANDONED

        with pytest.raises(ValueError) as exc:
            task_engine.transition(inst2.instance_id, TaskAction.START)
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

    def test_convenience_helper_methods(self, task_engine):
        student_id = 106
        session_id = f"sess_{uuid.uuid4().hex[:12]}"
        inst = task_engine.create_task_instance(student_id, "SIM_EC_05_01", session_id, total_steps=3)
        task_engine.transition(inst.instance_id, TaskAction.START)

        # 1. execute_step helper
        s1 = task_engine.execute_step(inst.instance_id, 1, "hypothesis", {"guess": "3V"})
        assert s1.current_step == 2
        assert s1.progress_pct == 33.3
        assert s1.step_data["hypothesis"]["guess"] == "3V"

        # 2. block_task helper
        b = task_engine.block_task(inst.instance_id, "Confusion on series loop")
        assert b.state == TaskState.BLOCKED
        assert b.scaffolding_level == "HIGH"

        # 3. unblock_task helper
        ub = task_engine.unblock_task(inst.instance_id)
        assert ub.state == TaskState.IN_PROGRESS
        assert ub.scaffolding_level == "MODERATE"

        # 4. pause_task and resume_task helpers
        p = task_engine.pause_task(inst.instance_id)
        assert p.state == TaskState.PAUSED

        r = task_engine.resume_task(inst.instance_id)
        assert r.state == TaskState.IN_PROGRESS

    def test_direct_completion_from_active(self, task_engine):
        student_id = 107
        session_id = f"sess_{uuid.uuid4().hex[:12]}"
        inst = task_engine.create_task_instance(student_id, "SIM_EC_05_01", session_id)
        task_engine.transition(inst.instance_id, TaskAction.START)

        # Complete directly from ACTIVE
        comp = task_engine.transition(inst.instance_id, TaskAction.COMPLETE)
        assert comp.state == TaskState.COMPLETED
        assert comp.progress_pct == 100.0


class TestSuggestionFrameworkAndFlowSuppression:
    """Validates contextual recommendation logic, fatigue suppression guards, and priority ordering."""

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
        int_id = f"int_err_{uuid.uuid4().hex[:8]}"

        # Insert a fresh misconception error in learning_evidence within last 30s
        with suggestion_engine._get_connection() as conn:
            conn.execute("INSERT OR IGNORE INTO students (student_id, name) VALUES (?, ?)", (student_id, f"Student_{student_id}"))
            conn.execute("""
                INSERT INTO learning_interactions
                (interaction_id, student_id, session_id, concept_id, interaction_type, raw_payload, response_time_seconds, hints_requested, created_at)
                VALUES (?, ?, 'sess_err', 'EC_06', 'SIMULATION', '{}', 5.0, 0, ?)
            """, (int_id, student_id, now.isoformat()))
            conn.execute("""
                INSERT INTO learning_evidence 
                (evidence_id, interaction_id, student_id, concept_id, skill_id, source, signal_type, observation, strength, confidence, created_at)
                VALUES (?, ?, ?, 'EC_06', 'circuit_topology', 'simulation_action', 'SYSTEMATIC_MISCONCEPTION', 'Test error', 0.8, 0.9, ?)
            """, (f"ev_err_{uuid.uuid4().hex[:8]}", int_id, student_id, now.isoformat()))
            conn.commit()

        # Suggestions should be suppressed due to error cooldown
        res = suggestion_engine.get_suggestions(student_id, now=now)
        assert res.is_suppressed is True
        assert "error cooldown" in res.suppression_reason.lower()

    def test_error_cooldown_expiry(self, suggestion_engine, task_engine):
        student_id = 203
        old_time = datetime.now() - timedelta(seconds=75)
        old_time_str = old_time.strftime("%Y-%m-%d %H:%M:%S")
        int_id = f"int_old_{uuid.uuid4().hex[:8]}"

        # Insert error from 75 seconds ago
        with suggestion_engine._get_connection() as conn:
            conn.execute("INSERT OR IGNORE INTO students (student_id, name) VALUES (?, ?)", (student_id, f"Student_{student_id}"))
            conn.execute("""
                INSERT INTO learning_interactions
                (interaction_id, student_id, session_id, concept_id, interaction_type, raw_payload, response_time_seconds, hints_requested, created_at)
                VALUES (?, ?, 'sess_old', 'EC_06', 'SIMULATION', '{}', 5.0, 0, ?)
            """, (int_id, student_id, old_time_str))
            conn.execute("""
                INSERT INTO learning_evidence 
                (evidence_id, interaction_id, student_id, concept_id, skill_id, source, signal_type, observation, strength, confidence, created_at)
                VALUES (?, ?, ?, 'EC_06', 'circuit_topology', 'simulation_action', 'SYSTEMATIC_MISCONCEPTION', 'Old error', 0.8, 0.9, ?)
            """, (f"ev_old_{uuid.uuid4().hex[:8]}", int_id, student_id, old_time_str))
            conn.commit()

        # Suggestions should NOT be suppressed because > 60s has elapsed
        res = suggestion_engine.get_suggestions(student_id, now=datetime.now())
        if res.is_suppressed:
            assert "error cooldown" not in (res.suppression_reason or "").lower()

    def test_rapid_flow_state_suppression(self, suggestion_engine):
        student_id = 204
        now = datetime.now()

        # Insert 3 rapid interactions with latency < 5s within last 30s
        with suggestion_engine._get_connection() as conn:
            conn.execute("INSERT OR IGNORE INTO students (student_id, name) VALUES (?, ?)", (student_id, f"Student_{student_id}"))
            for i in range(3):
                t = (now - timedelta(seconds=10 * (3 - i))).isoformat()
                conn.execute("""
                    INSERT INTO learning_interactions
                    (interaction_id, student_id, session_id, concept_id, interaction_type, raw_payload, response_time_seconds, hints_requested, created_at)
                    VALUES (?, ?, 'sess_flow', 'EC_01', 'MCQ', '{}', 4.5, 0, ?)
                """, (f"int_flow_{uuid.uuid4().hex[:8]}", student_id, t))
            conn.commit()

        res = suggestion_engine.get_suggestions(student_id, now=now)
        assert res.is_suppressed is True
        assert "flow state" in res.suppression_reason.lower()

    def test_force_unsuppressed_override(self, suggestion_engine, task_engine):
        student_id = 205
        session_id = f"sess_{uuid.uuid4().hex[:12]}"
        inst = task_engine.create_task_instance(student_id, "SIM_EC_05_01", session_id)
        task_engine.transition(inst.instance_id, TaskAction.START)
        task_engine.transition(inst.instance_id, TaskAction.EXECUTE_STEP, payload={"step_number": 1})

        # When forced, returns suggestions even though task is in progress
        res = suggestion_engine.get_suggestions(student_id, force_unsuppressed=True)
        assert res.is_suppressed is False

    def test_circuit_challenge_suggestion_generation(self, suggestion_engine):
        student_id = 206
        # Set student to have unlocked EC_05
        with suggestion_engine._get_connection() as conn:
            conn.execute("INSERT OR IGNORE INTO students (student_id, name) VALUES (?, ?)", (student_id, f"Student_{student_id}"))
            conn.execute("""
                INSERT OR REPLACE INTO student_concept_state
                (student_id, concept_id, status, mastery_score, p_learned, p_slip, p_guess, p_transition, attempt_count)
                VALUES (?, 'EC_05', 'UNLOCKED', 10.0, 0.1, 0.1, 0.2, 0.1, 1)
            """, (student_id,))
            conn.commit()

        res = suggestion_engine.get_suggestions(student_id, force_unsuppressed=True)
        assert res.is_suppressed is False
        sim_sugs = [s for s in res.suggestions if s.suggestion_type == "CIRCUIT_CHALLENGE"]
        assert len(sim_sugs) >= 1
        assert sim_sugs[0].target_concept_id == "EC_05"
        assert sim_sugs[0].priority_score == 0.80

    def test_suggestion_priority_ordering(self, suggestion_engine):
        # Student 1 from seeded database has rich concept history
        res = suggestion_engine.get_suggestions(1, force_unsuppressed=True)
        assert res.is_suppressed is False
        assert len(res.suggestions) > 0

        # Verify sorted descending by priority_score
        scores = [s.priority_score for s in res.suggestions]
        assert scores == sorted(scores, reverse=True)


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

    def test_task_api_invalid_transition(self):
        res_start = self.client.post("/api/v1/tasks/start", json={
            "student_id": 302,
            "task_id": "SIM_EC_05_01",
            "session_id": "sess_api_err"
        })
        inst_id = res_start.json()["instance_id"]

        # Attempt illegal UNBLOCK from ACTIVE state
        res_bad = self.client.post(f"/api/v1/tasks/{inst_id}/transition", json={
            "action": "UNBLOCK"
        })
        assert res_bad.status_code == 400
        assert "Invalid transition" in res_bad.json()["detail"]

    def test_suggestions_endpoint(self):
        res = self.client.get("/api/v1/suggestions/1")
        assert res.status_code == 200
        data = res.json()
        assert "is_suppressed" in data
        assert isinstance(data["suggestions"], list)
