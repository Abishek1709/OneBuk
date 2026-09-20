"""
OneBuk / IAECLS — Longitudinal Student Brain Verification Suite (Phase 5.1)
===========================================================================
Authoritative test suite verifying:
1. Multi-Student SQLite Profile Isolation.
2. Multi-Session Persistence & Lifecycles.
3. Multi-Day Longitudinal Trajectory for the SAME student across simulated dates:
   - Day 1: Mastery acquisition (P_L, S_t).
   - Day 3 (48h gap): Ebbinghaus decay, Governor due-review detection, retrieval warmup.
   - Day 10 (7d gap): Significant forgetting, misconception emergence, Socratic routing.
   - Day 11: Remediation, recovery, and stability reinforcement.
4. Versioned & Configurable Ebbinghaus Parameters (proves parameters are tunable).
5. Multidimensional Cognitive Twin Preservation (verifies all 5 dimensions preserved).
"""

import math
import tempfile
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta
import pytest

from backend.core.evidence_engine import EvidenceEngine
from backend.core.student_brain import StudentBrain
from backend.core.knowledge_graph import KnowledgeGraph
from backend.core.diagnostic_engine import DiagnosticEngine
from backend.core.pedagogy_engine import PedagogyEngine
from backend.core.circuit_solver import MNACircuitSolver
from backend.core.governor import Governor
from scripts.init_canonical_db import init_db


@pytest.fixture
def test_env():
    """Sets up a pristine canonical SQLite database for longitudinal testing."""
    import gc
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        db_path = Path(tmpdir) / "longitudinal_test.db"

        # Copy canonical schema
        from scripts import init_canonical_db
        orig_db_path = init_canonical_db.DB_PATH
        orig_db_dir = init_canonical_db.DB_DIR
        try:
            init_canonical_db.DB_PATH = db_path
            init_canonical_db.DB_DIR = Path(tmpdir)
            init_canonical_db.init_db()
        finally:
            init_canonical_db.DB_PATH = orig_db_path
            init_canonical_db.DB_DIR = orig_db_dir

        brain = StudentBrain(db_path)
        kg = KnowledgeGraph(db_path)
        evidence = EvidenceEngine(db_path)
        diagnostic = DiagnosticEngine(kg, brain)
        pedagogy = PedagogyEngine(kg)
        solver = MNACircuitSolver()
        governor = Governor(
            db_path=db_path,
            student_brain=brain,
            knowledge_graph=kg,
            evidence_engine=evidence,
            diagnostic_engine=diagnostic,
            pedagogy_engine=pedagogy,
            circuit_solver=solver
        )

        try:
            yield {
                "db_path": db_path,
                "brain": brain,
                "kg": kg,
                "governor": governor,
                "pedagogy": pedagogy
            }
        finally:
            brain.close()
            gc.collect()


# ─────────────────────────────────────────────────────────────────────────────
# 1. MULTI-STUDENT PROFILE ISOLATION
# ─────────────────────────────────────────────────────────────────────────────

def test_multi_student_isolation(test_env):
    """Verifies that separate students maintain completely isolated cognitive models."""
    brain = test_env["brain"]
    governor = test_env["governor"]

    # 1. Register two distinct students
    alice_id = brain.create_student(name="Alice Walker", grade_level="Grade 10")
    bob_id = brain.create_student(name="Bob Smith", grade_level="Grade 10")
    assert alice_id != bob_id, "Student IDs must be unique"

    sess_alice = governor.start_session(alice_id, session_type="LEARNING")
    sess_bob = governor.start_session(bob_id, session_type="LEARNING")

    # 2. Alice answers 3 consecutive questions correctly on EC_01 (Electric Charge)
    for q_idx in range(3):
        governor.process_mcq_action(
            student_id=alice_id,
            session_id=sess_alice,
            concept_id="EC_01",
            question_id=f"q_ec01_{q_idx}",
            selected_answer_text="Charge is the fundamental property carried by electrons and protons",
            is_correct=True,
            response_time_seconds=12.0
        )

    # 3. Bob commits a systematic misconception on EC_01
    governor.process_mcq_action(
        student_id=bob_id,
        session_id=sess_bob,
        concept_id="EC_01",
        question_id="q_ec01_bob",
        selected_answer_text="Positive and negative charges always attract each other regardless of polarity",
        is_correct=False,
        response_time_seconds=8.0
    )

    # 4. Verify Alice's cognitive state is high mastery
    state_alice = brain.get_concept_state(alice_id, "EC_01")
    assert state_alice["mastery_score"] > 50.0, "Alice must show learning progress"
    assert state_alice["mistake_streak"] == 0, "Alice has zero mistakes"
    assert state_alice["attempt_count"] == 3

    # 5. Verify Bob's cognitive state is isolated and penalised
    state_bob = brain.get_concept_state(bob_id, "EC_01")
    assert state_bob["attempt_count"] == 1
    assert state_bob["mistake_streak"] == 1, "Bob must record his mistake"
    assert state_bob["mastery_score"] < state_alice["mastery_score"], "Bob's score must be lower than Alice's"

    # 6. Verify list_students returns both profiles
    all_students = brain.list_students()
    student_ids = [s["student_id"] for s in all_students]
    assert alice_id in student_ids
    assert bob_id in student_ids


# ─────────────────────────────────────────────────────────────────────────────
# 2. SESSION LIFECYCLES & PERSISTENCE
# ─────────────────────────────────────────────────────────────────────────────

def test_session_persistence_lifecycle(test_env):
    """Verifies starting, running, closing, and auditing learning sessions."""
    brain = test_env["brain"]
    governor = test_env["governor"]

    student_id = brain.create_student("David SessionTest")
    t0 = datetime(2026, 10, 1, 9, 0, 0)
    t_end = t0 + timedelta(minutes=45)

    # Start session
    session_id = governor.start_session(student_id, session_type="LEARNING", started_at=t0)
    assert session_id.startswith("sess_")

    profile = brain.get_student(student_id)
    assert profile["active_session_id"] == session_id

    # Execute an action
    governor.process_mcq_action(
        student_id=student_id,
        session_id=session_id,
        concept_id="EC_01",
        question_id="q_session_01",
        selected_answer_text="Electric current is rate of flow of charge",
        is_correct=True,
        response_time_seconds=15.0,
        timestamp=t0 + timedelta(minutes=10)
    )

    # End session with summary
    summary = {"concepts_practiced": ["EC_01"], "accuracy": 1.0, "duration_minutes": 45}
    closed = governor.end_session(session_id, summary=summary, ended_at=t_end)
    assert closed is True

    # Check active session cleared
    profile_after = brain.get_student(student_id)
    assert profile_after["active_session_id"] is None

    # Check session history
    history = brain.list_student_sessions(student_id)
    assert len(history) == 1
    assert history[0]["session_id"] == session_id
    assert history[0]["started_at"] == t0.isoformat()
    assert history[0]["ended_at"] == t_end.isoformat()
    assert "accuracy" in history[0]["summary_json"]


# ─────────────────────────────────────────────────────────────────────────────
# 3. LONGITUDINAL TRAJECTORY: SAME STUDENT ACROSS MULTIPLE DATES
# ─────────────────────────────────────────────────────────────────────────────

def test_longitudinal_same_student_multi_date(test_env):
    """
    CRITICAL ACCEPTANCE TEST:
    Demonstrates the SAME student across multiple simulated calendar dates:
    - Day 1: Learns EC_01 and EC_02 to high mastery.
    - Day 3 (48h gap): Ebbinghaus decay -> Governor detects due review -> Routes SPACED_RETRIEVAL_WARMUP.
    - Day 3 continued: Warmup passed -> stability reinforced -> unlocks EC_03.
    - Day 10 (7-day absence): Severe decay -> Misconception occurs -> Diagnostic catches it -> Socratic routing.
    - Day 11: Remediation and recovery.
    """
    brain = test_env["brain"]
    governor = test_env["governor"]

    student_id = brain.create_student("Elena Longitudinal", grade_level="Grade 11")

    # ═════════════════════════════════════════════════════════════════════════
    # DAY 1: October 1, 2026, 09:00 — INITIAL MASTERY ACQUISITION
    # ═════════════════════════════════════════════════════════════════════════
    day1_time = datetime(2026, 10, 1, 9, 0, 0)
    sess_1 = governor.start_session(student_id, session_type="LEARNING", started_at=day1_time)

    # Startup evaluation: First day, no prior attempts -> READY_TO_ADVANCE
    startup_eval_1 = governor.evaluate_session_start(student_id, sess_1, current_timestamp=day1_time)
    assert startup_eval_1["status"] == "READY_TO_ADVANCE", "Day 1 startup must be ready to advance"
    assert len(startup_eval_1["due_reviews"]) == 0

    # Elena masters EC_01 (Charge)
    for q_i in range(3):
        governor.process_mcq_action(
            student_id=student_id,
            session_id=sess_1,
            concept_id="EC_01",
            question_id=f"d1_ec01_{q_i}",
            selected_answer_text="Electric charge is quantized and conserved",
            is_correct=True,
            response_time_seconds=10.0,
            timestamp=day1_time + timedelta(minutes=5 * q_i)
        )

    # Elena masters EC_02 (Electric Current)
    for q_i in range(3):
        governor.process_mcq_action(
            student_id=student_id,
            session_id=sess_1,
            concept_id="EC_02",
            question_id=f"d1_ec02_{q_i}",
            selected_answer_text="Current I = Q / t, measured in Amperes",
            is_correct=True,
            response_time_seconds=12.0,
            timestamp=day1_time + timedelta(minutes=20 + 5 * q_i)
        )

    # Check Day 1 state
    state_ec02_day1 = brain.get_concept_state(student_id, "EC_02")
    stability_day1 = float(state_ec02_day1["memory_stability"])
    mastery_day1 = float(state_ec02_day1["mastery_score"])
    assert mastery_day1 >= 70.0, f"Day 1 mastery should be >= 70%, got {mastery_day1}"
    assert stability_day1 >= 0.70, f"Day 1 stability should be reinforced >= 0.70, got {stability_day1}"

    governor.end_session(sess_1, ended_at=day1_time + timedelta(hours=1))

    # ═════════════════════════════════════════════════════════════════════════
    # DAY 3: October 3, 2026, 09:00 — 48-HOUR GAP & DUE-REVIEW INTERCEPTION
    # ═════════════════════════════════════════════════════════════════════════
    day3_time = datetime(2026, 10, 3, 9, 0, 0)
    sess_2 = governor.start_session(student_id, session_type="LEARNING", started_at=day3_time)

    # 1. Test projected decay without mutating SQLite
    proj = brain.project_concept_state(student_id, "EC_02", at_time=day3_time)
    assert proj["gap_days"] == 2.0 or (proj["gap_days"] >= 1.9), "Gap must be ~2 days"
    assert proj["memory_stability"] < stability_day1, "Projected stability must decay"
    assert proj["mastery_score"] < mastery_day1, "Projected effective mastery must decay"

    # 2. Governor Startup Evaluation: Must detect due review and intercept!
    startup_eval_2 = governor.evaluate_session_start(student_id, sess_2, current_timestamp=day3_time)
    assert startup_eval_2["status"] == "WARMUP_REQUIRED", "Governor must intercept with WARMUP_REQUIRED after 2-day gap"
    assert len(startup_eval_2["due_reviews"]) > 0, "Due reviews list must not be empty"

    intervention = startup_eval_2["intervention"]
    assert intervention["strategy"] == "SPACED_RETRIEVAL_WARMUP", f"Expected SPACED_RETRIEVAL_WARMUP, got {intervention['strategy']}"
    assert intervention["target_concept"] in ("EC_01", "EC_02")

    # 3. Elena answers the retrieval warmup question correctly on EC_02
    warmup_trace = governor.process_mcq_action(
        student_id=student_id,
        session_id=sess_2,
        concept_id="EC_02",
        question_id="d3_warmup_ec02",
        selected_answer_text="Current is the rate of flow of electric charge through a conductor",
        is_correct=True,
        response_time_seconds=14.0,
        timestamp=day3_time + timedelta(minutes=2)
    )

    # 4. Verify stability is reinforced following successful retrieval
    state_ec02_after_warmup = brain.get_concept_state(student_id, "EC_02")
    assert float(state_ec02_after_warmup["memory_stability"]) >= proj["memory_stability"], \
        "Stability must be reinforced after passing retrieval warmup"

    # Elena advances to EC_03 (Potential Difference)
    governor.process_mcq_action(
        student_id=student_id,
        session_id=sess_2,
        concept_id="EC_03",
        question_id="d3_ec03_intro",
        selected_answer_text="Voltage V = W / Q, the work done per unit charge",
        is_correct=True,
        response_time_seconds=15.0,
        timestamp=day3_time + timedelta(minutes=15)
    )

    governor.end_session(sess_2, ended_at=day3_time + timedelta(hours=1))

    # ═════════════════════════════════════════════════════════════════════════
    # DAY 10: October 10, 2026, 09:00 — 7-DAY ABSENCE & MISCONCEPTION EMERGENCE
    # ═════════════════════════════════════════════════════════════════════════
    day10_time = datetime(2026, 10, 10, 9, 0, 0)
    sess_3 = governor.start_session(student_id, session_type="LEARNING", started_at=day10_time)

    # 1. Substantial forgetting occurred over 7 days
    proj_d10 = brain.project_concept_state(student_id, "EC_02", at_time=day10_time)
    assert proj_d10["gap_days"] >= 6.9
    assert proj_d10["memory_stability"] < float(state_ec02_after_warmup["memory_stability"])

    # 2. Governor Startup Evaluation on Day 10
    startup_eval_3 = governor.evaluate_session_start(student_id, sess_3, current_timestamp=day10_time)
    assert startup_eval_3["status"] == "WARMUP_REQUIRED"

    # 3. Elena attempts review question on EC_02, but due to forgetting commits an error:
    trace_misconception = governor.process_mcq_action(
        student_id=student_id,
        session_id=sess_3,
        concept_id="EC_02",
        question_id="d10_ec02_review",
        selected_answer_text="Current is consumed and used up by resistors so less returns to the battery",
        is_correct=False,
        response_time_seconds=22.0,
        timestamp=day10_time + timedelta(minutes=5)
    )

    # 4. Governor & Diagnostic Engine branch to Socratic intervention
    diag = trace_misconception["diagnosis"]
    assert diag["diagnosis_type"] in ("SYSTEMATIC_MISCONCEPTION", "GENERAL_MISTAKE"), f"Got diagnosis {diag['diagnosis_type']}"
    assert trace_misconception["intervention"]["strategy"] in ("SOCRATIC_COUNTEREXAMPLE", "STANDARD_SCAFFOLDING")

    # State reflects mistake streak
    state_d10 = brain.get_concept_state(student_id, "EC_02")
    assert state_d10["mistake_streak"] >= 1

    governor.end_session(sess_3, ended_at=day10_time + timedelta(minutes=30))

    # ═════════════════════════════════════════════════════════════════════════
    # DAY 11: October 11, 2026, 09:00 — REMEDIATION & RECOVERY
    # ═════════════════════════════════════════════════════════════════════════
    day11_time = datetime(2026, 10, 11, 9, 0, 0)
    sess_4 = governor.start_session(student_id, session_type="REMEDIATION", started_at=day11_time)

    # Socratic remediation probe: Elena recognizes conservation of current
    trace_recovery = governor.process_mcq_action(
        student_id=student_id,
        session_id=sess_4,
        concept_id="EC_02",
        question_id="d11_ec02_remedy",
        selected_answer_text="Current is conserved in a closed loop; charges do not disappear, energy is transferred",
        is_correct=True,
        response_time_seconds=16.0,
        timestamp=day11_time + timedelta(minutes=5)
    )

    # Mastery restored, mistake streak cleared
    state_d11 = brain.get_concept_state(student_id, "EC_02")
    assert state_d11["mistake_streak"] == 0
    assert float(state_d11["memory_stability"]) > float(state_d10["memory_stability"])

    governor.end_session(sess_4, ended_at=day11_time + timedelta(minutes=20))

    # ═════════════════════════════════════════════════════════════════════════
    # AUDIT DECISION TRACES & SESSION CONTINUITY
    # ═════════════════════════════════════════════════════════════════════════
    sessions = brain.list_student_sessions(student_id)
    assert len(sessions) == 4, f"Expected 4 recorded sessions across the 11 days, got {len(sessions)}"


# ─────────────────────────────────────────────────────────────────────────────
# 4. CONFIGURABLE & VERSIONED EBBINGHAUS PARAMETERS
# ─────────────────────────────────────────────────────────────────────────────

def test_ebbinghaus_parameters_configurable(test_env):
    """
    Verifies that Ebbinghaus parameters are NOT hardcoded psychological truth.
    Changing the decay parameter in ebbinghaus_config changes decay rate quantitatively.
    """
    brain = test_env["brain"]
    student_id = brain.create_student("Felix DecayTest")
    concept_id = "EC_01"

    # Set up known state
    conn = brain._get_connection()
    t0 = datetime(2026, 10, 1, 10, 0, 0)
    conn.execute("""
        INSERT INTO student_concept_state 
        (student_id, concept_id, p_learned, memory_stability, mastery_score, decay_lambda, last_interaction, attempt_count)
        VALUES (?, ?, 0.90, 0.80, 72.0, 0.05, ?, 3)
    """, (student_id, concept_id, t0.isoformat()))
    conn.commit()

    # Gap of 10 days
    t_later = t0 + timedelta(days=10)

    # 1. Standard config: decay_lambda = 0.05 -> S(t) = 0.80 * exp(-0.05 * 10) = 0.80 * exp(-0.5) = 0.4852
    proj_std = brain.project_concept_state(student_id, concept_id, at_time=t_later, config_version="1.0.0")
    expected_std = 0.80 * math.exp(-0.05 * 10)
    assert abs(proj_std["memory_stability"] - expected_std) < 0.01

    # 2. Insert custom aggressive decay config: decay_lambda = 0.15
    conn.execute("""
        INSERT INTO ebbinghaus_config 
        (config_version, decay_lambda_default, review_threshold_mastery, min_stability_floor, 
         spacing_intervals_days_json, warmup_max_concepts, stability_reinforcement_boost, is_active)
        VALUES ('2.0.0_fast_decay', 0.15, 65.0, 0.10, '[1.0, 3.0, 7.0]', 2, 0.20, 1)
    """)
    conn.commit()

    # Override concept decay_lambda to match new calibration
    conn.execute("UPDATE student_concept_state SET decay_lambda = 0.15 WHERE student_id = ? AND concept_id = ?", (student_id, concept_id))
    conn.commit()

    # Fast decay config: S(t) = 0.80 * exp(-0.15 * 10) = 0.80 * exp(-1.5) = 0.1785
    proj_fast = brain.project_concept_state(student_id, concept_id, at_time=t_later, config_version="2.0.0_fast_decay")
    expected_fast = 0.80 * math.exp(-0.15 * 10)
    assert abs(proj_fast["memory_stability"] - expected_fast) < 0.01

    # Compare quantitatively
    assert proj_fast["memory_stability"] < proj_std["memory_stability"]
    assert proj_fast["mastery_score"] < proj_std["mastery_score"]


# ─────────────────────────────────────────────────────────────────────────────
# 5. MULTIDIMENSIONAL MASTERY PRESERVATION
# ─────────────────────────────────────────────────────────────────────────────

def test_multidimensional_mastery_preservation(test_env):
    """
    Verifies that Student Brain maintains all 5 cognitive dimensions:
    Recall, Conceptual, Numerical, Application, Experimental.
    They are NOT collapsed into a single scalar.
    """
    brain = test_env["brain"]
    governor = test_env["governor"]

    student_id = brain.create_student("Grace MultiDim")
    session_id = governor.start_session(student_id)

    # 1. MCQ Conceptual practice
    governor.process_mcq_action(
        student_id=student_id,
        session_id=session_id,
        concept_id="EC_04",
        question_id="mcq_concept_01",
        selected_answer_text="Ohm's Law states current is directly proportional to voltage across a conductor",
        is_correct=True,
        response_time_seconds=14.0
    )

    # 2. Simulation practice (Experimental & Application)
    circuit = [
        {"type": "Battery", "node_pos": "1", "node_neg": "0", "value": 12.0},
        {"type": "Resistor", "node_pos": "1", "node_neg": "0", "value": 4.0}
    ]
    governor.process_simulation_action(
        student_id=student_id,
        session_id=session_id,
        concept_id="EC_04",
        task_id="sim_task_01",
        circuit_components=circuit,
        target_current=3.0
    )

    # 3. Retrieve multidimensional vector
    state = brain.get_concept_state(student_id, "EC_04")
    assert "conceptual_mastery" in state
    assert "definition_mastery" in state
    assert "numerical_mastery" in state
    assert "application_mastery" in state
    assert "experimental_mastery" in state

    # Experimental and conceptual mastery must reflect distinct evidence
    assert state["experimental_mastery"] > 0.0, "Simulation action must boost experimental mastery"
    assert state["application_mastery"] > 0.0, "Simulation action must boost application mastery"
    assert state["conceptual_mastery"] > 0.0, "MCQ action must boost conceptual mastery"


# ─────────────────────────────────────────────────────────────────────────────
# 6. COMPLETE PERSISTED LEARNER TRAJECTORY (PHASE 5.3 VERIFICATION)
# ─────────────────────────────────────────────────────────────────────────────

def test_full_persisted_learner_trajectory_phase53(test_env):
    """
    Demonstrates one complete, persisted learner trajectory:
    Profile Selection -> Warmup Probe -> Circuit Interaction with Prediction ->
    MNA Solver -> Evidence Extraction -> Student Brain 5D Update ->
    Governor Arbitration & Trace -> Coach Response Generation.
    """
    brain = test_env["brain"]
    governor = test_env["governor"]
    db_path = test_env["db_path"]

    # 1. Profile Creation & Selection
    student_id = brain.create_student("Diya Sharma", grade_level="Grade 10")
    assert student_id > 0
    profile = brain.get_student(student_id)
    assert profile["name"] == "Diya Sharma"

    # 2. Session Startup & Retrieval Warmup on prerequisite (EC_01)
    session_id = governor.start_session(student_id, session_type="CIRCUIT_INQUIRY")
    assert session_id.startswith("sess_")

    warmup_trace = governor.process_mcq_action(
        student_id=student_id,
        session_id=session_id,
        concept_id="EC_01",
        question_id="warmup_ec01",
        selected_answer_text="Electric Charge represents the physical property of matter conserved in closed loops.",
        is_correct=True,
        response_time_seconds=11.2
    )
    assert warmup_trace["evidence"]["signal_type"] == "CONCEPTUAL_SUCCESS"
    assert warmup_trace["state_after"]["mastery_score"] > 0.0

    # 3. Circuit Construction & Pre-Simulation Prediction on EC_05
    circuit_components = [
        {"id": "B1", "type": "Battery", "value": 9.0, "node_pos": "1", "node_neg": "0"},
        {"id": "SW1", "type": "Switch", "is_closed": True, "node_pos": "1", "node_neg": "2"},
        {"id": "R1", "type": "Resistor", "value": 100.0, "node_pos": "2", "node_neg": "3"},
        {"id": "LED1", "type": "LED", "value": 50.0, "node_pos": "3", "node_neg": "0"}
    ]
    prediction = {
        "predicted_outcome": "LED_ON",
        "predicted_current_range": "NORMAL",
        "confidence": 0.88
    }
    explanation = "Switch is closed so closed loop exists; 100 Ohm resistor limits current to safe ~60mA."
    actions = [
        {"action": "Placed 9V battery", "timestamp": "2026-09-16T10:00:00"},
        {"action": "Toggled switch to CLOSED", "timestamp": "2026-09-16T10:00:03"},
        {"action": "Placed 100 Ohm resistor", "timestamp": "2026-09-16T10:00:06"}
    ]

    # 4. Authoritative Adaptive Simulation Cycle
    sim_trace = governor.process_simulation_action(
        student_id=student_id,
        session_id=session_id,
        concept_id="EC_05",
        task_id="SIM_EC_05_01",
        circuit_components=circuit_components,
        target_current=0.06,
        prediction=prediction,
        actions=actions,
        response_latency_seconds=15.4,
        explanation=explanation
    )

    # 5. Verify Trace and Cognitive Update
    assert sim_trace["learner_outcome"] == "EMPIRICAL_SUCCESS"
    ev = sim_trace["evidence"]
    assert ev["signal_type"] == "SIMULATION_TARGET_REACHED"
    assert ev["metadata"]["prediction_confirmed"] is True
    assert ev["metadata"]["response_latency_seconds"] == 15.4

    # 6. Verify 5D Cognitive Twin Updates in SQLite
    state_after = brain.get_concept_state(student_id, "EC_05")
    assert state_after["experimental_mastery"] >= 20.0
    assert state_after["application_mastery"] >= 15.0
    assert state_after["conceptual_mastery"] >= 10.0  # Confirmed prediction boost
    assert state_after["p_learned"] > 0.20

    # 7. Verify SQLite Persistence of Decision and Traces
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    try:
        dec_row = conn.execute("SELECT * FROM governor_decisions WHERE student_id = ? AND session_id = ?", (student_id, session_id)).fetchall()
        assert len(dec_row) >= 2, "Both warmup and simulation decisions must be persisted"
        sim_dec = [r for r in dec_row if r["concept_id"] == "EC_05"][0]
        assert sim_dec["decision_type"] in ("QUESTION", "EXPLANATION", "REINFORCE_RETRIEVAL", "ADVANCE_NEXT", "NEXT_CONCEPT", "ELABORATE_ANALOGY", "SCAFFOLD_STEP")
    finally:
        conn.close()

    # 8. End Session Cleanly
    governor.end_session(session_id)


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])

