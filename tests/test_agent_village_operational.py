"""
Unit & Integration Tests for OneBuk Agent Village Operational Repair
=====================================================================
Covers:
  - Phase 2: Activity-to-evidence feedback and Student Brain updates (7 test cases)
  - Phase 3: Strict concept-specific activity discovery (6 test cases)
  - Phase 4 & 5: Production factory auto-request and SQLite job persistence
  - Phase 6 & 7: Event bus real dispatch, agent heartbeats, and economy evidence scaling
"""

import os
import time
import uuid
import sqlite3
import pytest
from datetime import datetime, timezone
from pathlib import Path
from fastapi.testclient import TestClient

from backend.main import app, get_governor
from backend.core.agent_village import village, AgentVillage, VillageEvent, AgentStatus
from backend.core.activity_registry import activity_registry, ActivityRecord
from backend.core.village_production_engine import village_production, ProductionJob
from backend.core.village_game import village_game
from backend.core.evidence_engine import LearningEvidence


DB_PATH = Path(__file__).resolve().parent.parent / "DATABASE" / "onebuk.db"


def reset_student_state_db(student_id: int, concept_id: str = None):
    """Directly resets student concept state in SQLite for clean deterministic test baselines."""
    conn = sqlite3.connect(str(DB_PATH))
    if concept_id:
        conn.execute("DELETE FROM student_concept_state WHERE student_id = ? AND concept_id = ?", (student_id, concept_id))
    else:
        conn.execute("DELETE FROM student_concept_state WHERE student_id = ?", (student_id,))
    conn.commit()
    conn.close()


@pytest.fixture(scope="module")
def client():
    return TestClient(app)


@pytest.fixture(scope="module")
def gov():
    return get_governor()


# ============================================================================
# PHASE 2 REGRESSION TESTS: Activity Completion & Evidence Feedback
# ============================================================================

def test_phase2_01_successful_assessment(client, gov):
    """Case 1: Score 100 on quiz -> CONCEPTUAL_SUCCESS -> increases p_learned and con_mastery."""
    student_id = 901
    concept_id = "TEST_MATT_01"

    # Reset initial state
    reset_student_state_db(student_id, concept_id)
    initial_state = gov.brain.get_concept_state(student_id, concept_id)
    p_init = initial_state["p_learned"]
    con_init = initial_state["conceptual_mastery"]

    res = client.post("/api/activity/complete", json={
        "student_id": student_id,
        "concept_id": concept_id,
        "module_id": "quiz_matter_particles_test",
        "activity_type": "QUIZ",
        "score": 100.0,
        "duration_seconds": 45
    })
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "COMPLETED"

    updated = gov.brain.get_concept_state(student_id, concept_id)
    assert updated["p_learned"] > p_init, f"Expected p_learned to increase from {p_init}, got {updated['p_learned']}"
    assert updated["conceptual_mastery"] > con_init, f"Expected conceptual_mastery to increase from {con_init}"
    assert updated["mastery_score"] > initial_state["mastery_score"]


def test_phase2_02_unsuccessful_assessment(client, gov):
    """Case 2: Score 10 on quiz -> ACTIVITY_FAILURE -> penalizes p_learned via slip/guess."""
    student_id = 902
    concept_id = "TEST_MATT_02"

    reset_student_state_db(student_id, concept_id)
    # Set prior mastery first
    gov.brain.apply_evidence(LearningEvidence(
        evidence_id=f"evi_prior_{uuid.uuid4().hex[:6]}",
        interaction_id="prior_interaction",
        student_id=student_id,
        concept_id=concept_id,
        skill_id=f"{concept_id}_skill",
        source="mcq_assessment",
        signal_type="CONCEPTUAL_SUCCESS",
        observation="Prior mastery test setup",
        strength=0.9,
        confidence=0.9,
        metadata={},
        timestamp=datetime.now(timezone.utc).isoformat()
    ))
    state_before = gov.brain.get_concept_state(student_id, concept_id)
    p_before = state_before["p_learned"]

    res = client.post("/api/activity/complete", json={
        "student_id": student_id,
        "concept_id": concept_id,
        "module_id": "quiz_matter_particles_fail",
        "activity_type": "QUIZ",
        "score": 10.0,
        "duration_seconds": 30
    })
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "COMPLETED"

    state_after = gov.brain.get_concept_state(student_id, concept_id)
    assert state_after["p_learned"] < p_before, f"Expected p_learned penalty from {p_before}, got {state_after['p_learned']}"
    assert state_after["mistake_streak"] >= 1


def test_phase2_03_successful_simulation(client, gov):
    """Case 3: Score 95 on simulation -> SIMULATION_TARGET_REACHED -> increases exp_mastery & p_learned."""
    student_id = 903
    concept_id = "TEST_SIM_MATT_03"

    reset_student_state_db(student_id, concept_id)
    state_before = gov.brain.get_concept_state(student_id, concept_id)
    exp_before = state_before["experimental_mastery"]

    res = client.post("/api/activity/complete", json={
        "student_id": student_id,
        "concept_id": concept_id,
        "module_id": "sim_kinetic_spaces_bench",
        "activity_type": "SIMULATION",
        "score": 95.0,
        "duration_seconds": 120
    })
    assert res.status_code == 200

    state_after = gov.brain.get_concept_state(student_id, concept_id)
    assert state_after["p_learned"] > state_before["p_learned"]
    assert state_after["experimental_mastery"] > exp_before, f"Expected exp_mastery increase from {exp_before}"


def test_phase2_04_partially_assisted_completion(client, gov):
    """Case 4: Score 50 on activity -> PARTIAL_UNDERSTANDING -> modest gain without full credit."""
    student_id = 904
    concept_id = "TEST_PARTIAL_04"

    reset_student_state_db(student_id, concept_id)
    state_before = gov.brain.get_concept_state(student_id, concept_id)

    res = client.post("/api/activity/complete", json={
        "student_id": student_id,
        "concept_id": concept_id,
        "module_id": "sim_partial_guided",
        "activity_type": "SIMULATION",
        "score": 50.0,
        "duration_seconds": 60
    })
    assert res.status_code == 200

    state_after = gov.brain.get_concept_state(student_id, concept_id)
    p_gain = state_after["p_learned"] - state_before["p_learned"]
    assert 0.005 <= p_gain <= 0.10, f"Expected modest gain for partial understanding, got {p_gain}"


def test_phase2_05_incomplete_or_abandoned_activity(client, gov):
    """Case 5: Score 0 -> ACTIVITY_INCOMPLETE -> minimal gain, no mistake streak penalty."""
    student_id = 905
    concept_id = "TEST_INCOMP_05"

    reset_student_state_db(student_id, concept_id)
    state_before = gov.brain.get_concept_state(student_id, concept_id)

    res = client.post("/api/activity/complete", json={
        "student_id": student_id,
        "concept_id": concept_id,
        "module_id": "sim_abandoned",
        "activity_type": "SIMULATION",
        "score": 0.0,
        "duration_seconds": 5
    })
    assert res.status_code == 200

    state_after = gov.brain.get_concept_state(student_id, concept_id)
    assert state_after["mistake_streak"] == 0


def test_phase2_06_repeated_completion_monotonic_bounds(client, gov):
    """Case 6: Repeated completions must remain bounded (p_learned <= 0.99, mastery <= 100.0)."""
    student_id = 906
    concept_id = "TEST_BOUNDS_06"

    reset_student_state_db(student_id, concept_id)
    for _ in range(5):
        client.post("/api/activity/complete", json={
            "student_id": student_id,
            "concept_id": concept_id,
            "module_id": "quiz_repeat_perfect",
            "activity_type": "QUIZ",
            "score": 100.0
        })

    state = gov.brain.get_concept_state(student_id, concept_id)
    assert state["p_learned"] <= 0.99
    assert state["mastery_score"] <= 100.0
    assert state["conceptual_mastery"] <= 100.0


def test_phase2_07_mismatched_concept_isolation(client, gov):
    """Case 7: Completing activity for concept A does NOT mutate concept B."""
    student_id = 907
    concept_a = "CONCEPT_TARGET_A"
    concept_b = "CONCEPT_UNTOUCHED_B"

    reset_student_state_db(student_id, concept_a)
    reset_student_state_db(student_id, concept_b)
    state_b_before = gov.brain.get_concept_state(student_id, concept_b)

    client.post("/api/activity/complete", json={
        "student_id": student_id,
        "concept_id": concept_a,
        "module_id": "quiz_target_a",
        "activity_type": "QUIZ",
        "score": 100.0
    })

    state_b_after = gov.brain.get_concept_state(student_id, concept_b)
    assert state_b_after["p_learned"] == state_b_before["p_learned"]
    assert state_b_after["mastery_score"] == state_b_before["mastery_score"]


# ============================================================================
# PHASE 3 REGRESSION TESTS: Strict Concept-Specific Activity Discovery
# ============================================================================

def test_phase3_01_existing_topic_and_matching_concept():
    """Case 1: Topic and concept both match -> returns the matching activity."""
    topic = f"test_topic_discovery_{uuid.uuid4().hex[:6]}"
    act_id = f"test_act_{uuid.uuid4().hex[:6]}"
    activity_registry.register_activity(ActivityRecord(
        activity_id=act_id,
        book_id="TEST_BOOK",
        topic_id=topic,
        concept_ids=["CONCEPT_ALPHA"],
        activity_type="SIMULATION",
        title="Alpha Simulation",
        status="READY"
    ))

    found = activity_registry.find_ready_activity(topic, concept_id="CONCEPT_ALPHA")
    assert found is not None
    assert found.activity_id == act_id
    assert "CONCEPT_ALPHA" in found.concept_ids


def test_phase3_02_existing_topic_and_missing_concept_returns_none():
    """Case 2: Topic exists but requested concept does not match ANY activity -> MUST return None.
    CRITICAL INVARIANT: Never fall through to return an unrelated activity from the same topic!"""
    topic = f"test_topic_strict_isolation_{uuid.uuid4().hex[:6]}"
    act_id = f"test_act_{uuid.uuid4().hex[:6]}"
    activity_registry.register_activity(ActivityRecord(
        activity_id=act_id,
        book_id="TEST_BOOK",
        topic_id=topic,
        concept_ids=["CONCEPT_EXISTING_ONLY"],
        activity_type="QUIZ",
        title="Unrelated Quiz",
        status="READY"
    ))

    # Request a concept that DOES NOT exist in this topic
    found = activity_registry.find_ready_activity(
        topic,
        concept_id="CONCEPT_MISSING_TOTALLY"
    )
    assert found is None, f"Expected None for missing concept, but got unrelated activity: {found.activity_id if found else None}"


def test_phase3_03_multiple_activities_disambiguation():
    """Case 3: Multiple activities in same topic -> returns the one matching the concept."""
    topic = f"test_multi_activity_topic_{uuid.uuid4().hex[:6]}"
    act_c1 = f"test_act_{uuid.uuid4().hex[:6]}"
    act_c2 = f"test_act_{uuid.uuid4().hex[:6]}"

    activity_registry.register_activity(ActivityRecord(
        activity_id=act_c1,
        book_id="TEST_BOOK",
        topic_id=topic,
        concept_ids=["CONCEPT_FIRST"],
        activity_type="QUIZ",
        title="First Quiz",
        status="READY"
    ))
    activity_registry.register_activity(ActivityRecord(
        activity_id=act_c2,
        book_id="TEST_BOOK",
        topic_id=topic,
        concept_ids=["CONCEPT_SECOND"],
        activity_type="SIMULATION",
        title="Second Simulation",
        status="READY"
    ))

    found1 = activity_registry.find_ready_activity(topic, concept_id="CONCEPT_FIRST")
    found2 = activity_registry.find_ready_activity(topic, concept_id="CONCEPT_SECOND")

    assert found1 is not None and found1.activity_id == act_c1
    assert found2 is not None and found2.activity_id == act_c2


def test_phase3_04_missing_topic_returns_none():
    """Case 4: Unknown topic returns None."""
    found = activity_registry.find_ready_activity("non_existent_topic_xyz_123")
    assert found is None


def test_phase3_05_type_filtering():
    """Case 5: Filtering by activity_type returns only matching type."""
    topic = f"test_type_filter_topic_{uuid.uuid4().hex[:6]}"
    act_sim = f"test_sim_{uuid.uuid4().hex[:6]}"
    act_quiz = f"test_quiz_{uuid.uuid4().hex[:6]}"

    activity_registry.register_activity(ActivityRecord(
        activity_id=act_sim,
        book_id="TEST_BOOK",
        topic_id=topic,
        concept_ids=["CONCEPT_TYPE_TEST"],
        activity_type="SIMULATION",
        title="Sim Type",
        status="READY"
    ))
    activity_registry.register_activity(ActivityRecord(
        activity_id=act_quiz,
        book_id="TEST_BOOK",
        topic_id=topic,
        concept_ids=["CONCEPT_TYPE_TEST"],
        activity_type="QUIZ",
        title="Quiz Type",
        status="READY"
    ))

    found_sim = activity_registry.find_ready_activity(topic, concept_id="CONCEPT_TYPE_TEST", activity_type="SIMULATION")
    found_quiz = activity_registry.find_ready_activity(topic, concept_id="CONCEPT_TYPE_TEST", activity_type="QUIZ")

    assert found_sim is not None and found_sim.activity_type == "SIMULATION"
    assert found_quiz is not None and found_quiz.activity_type == "QUIZ"


def test_phase3_06_non_ready_activities_filtered():
    """Case 6: Non-READY activities (GENERATING, FAILED) are never returned by find_ready_activity."""
    topic = f"test_status_filter_topic_{uuid.uuid4().hex[:6]}"
    act_gen = f"test_gen_{uuid.uuid4().hex[:6]}"
    act_fail = f"test_fail_{uuid.uuid4().hex[:6]}"

    activity_registry.register_activity(ActivityRecord(
        activity_id=act_gen,
        book_id="TEST_BOOK",
        topic_id=topic,
        concept_ids=["CONCEPT_STATUS_TEST"],
        activity_type="SIMULATION",
        title="Generating Sim",
        status="GENERATING"
    ))
    activity_registry.register_activity(ActivityRecord(
        activity_id=act_fail,
        book_id="TEST_BOOK",
        topic_id=topic,
        concept_ids=["CONCEPT_STATUS_TEST"],
        activity_type="QUIZ",
        title="Failed Quiz",
        status="FAILED"
    ))

    found = activity_registry.find_ready_activity(topic, concept_id="CONCEPT_STATUS_TEST")
    assert found is None


# ============================================================================
# PHASE 4 & 5 REGRESSION TESTS: Factory & SQLite Job Persistence
# ============================================================================

def test_phase4_analyze_topic_needs_and_auto_request():
    """Phase 4: analyze_topic_needs identifies missing activity types."""
    topic = f"test_needs_topic_{uuid.uuid4().hex[:6]}"
    needs = village_production.analyze_topic_needs("TEST_BOOK", topic)

    assert "missing_types" in needs
    assert len(needs["missing_types"]) > 0
    assert "SIMULATION" in needs["missing_types"]
    assert "QUIZ" in needs["missing_types"]


def test_phase5_sqlite_job_persistence_and_lifecycle():
    """Phase 5: Production jobs are persisted into SQLite and survive memory reset."""
    job_id = f"test_job_{uuid.uuid4().hex[:8]}"
    job = ProductionJob(
        job_id=job_id,
        book_id="TEST_BOOK",
        topic_id="test_persistence_topic",
        concept_id="CONCEPT_PERSIST_TEST",
        activity_type="QUIZ",
        priority=1,
        status="PENDING"
    )

    village_production._persist_job(job)

    # Verify directly in SQLite
    conn = sqlite3.connect(str(DB_PATH))
    cur = conn.cursor()
    cur.execute("SELECT job_id, status, concept_id FROM village_production_jobs WHERE job_id = ?", (job_id,))
    row = cur.fetchone()
    conn.close()

    assert row is not None
    assert row[0] == job_id
    assert row[1] == "PENDING"
    assert row[2] == "CONCEPT_PERSIST_TEST"


def test_phase5_stale_job_recovery():
    """Phase 5: Stale jobs in GENERATING status are recovered to FAILED on startup."""
    stale_job_id = f"stale_job_{uuid.uuid4().hex[:8]}"
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("""
        INSERT INTO village_production_jobs (job_id, book_id, topic_id, concept_id, activity_type, priority, status)
        VALUES (?, 'TEST_BOOK', 'test_topic', 'TEST_CONCEPT', 'SIMULATION', 1, 'GENERATING')
    """, (stale_job_id,))
    conn.commit()
    conn.close()

    # Run recovery
    village_production._recover_stale_jobs()

    conn = sqlite3.connect(str(DB_PATH))
    cur = conn.cursor()
    cur.execute("SELECT status, error_msg FROM village_production_jobs WHERE job_id = ?", (stale_job_id,))
    row = cur.fetchone()
    conn.close()

    assert row is not None
    assert row[0] == "FAILED"
    assert "Stale" in row[1]


# ============================================================================
# PHASE 6 & 7 REGRESSION TESTS: Event Bus Dispatch, Agent Heartbeats & Economy
# ============================================================================

def test_phase6_event_bus_updates_heartbeats_and_counts():
    """Phase 6: Dispatched events genuinely update agent heartbeats and counters."""
    agent_id = "simulation"
    agent = village.get_agent(agent_id)
    initial_processed = agent.total_events_processed

    evt = VillageEvent(
        event_type="TEST_HEARTBEAT_DISPATCH",
        source_agent=agent_id,
        target_agent="governor",
        payload={"ping": "pong"}
    )
    village.dispatch_event(evt)

    assert agent.total_events_processed == initial_processed + 1
    assert agent.status == AgentStatus.ACTIVE
    assert agent.last_heartbeat is not None


def test_phase6_non_runtime_agents_honestly_idle():
    """Phase 6: Non-executable roles (documentation, qa) are IDLE by default, not fake ACTIVE."""
    doc_agent = village.get_agent("documentation")
    qa_agent = village.get_agent("qa")

    assert doc_agent is not None
    assert qa_agent is not None
    assert doc_agent.status == AgentStatus.IDLE
    assert qa_agent.status == AgentStatus.IDLE


def test_phase6_deterministic_benchmark_no_synthetic_sleep():
    """Phase 6: Deterministic benchmark executes real BKT computation in < 15ms with 0 sleep."""
    bm = village.run_deterministic_cycle_benchmark(
        concept_id="EC_04",
        answer="V = I * R"
    )
    assert bm["budget_compliance"] is True
    # Real math takes < 2ms (previously slept for 5.4ms synthetically)
    assert bm["total_latency_ms"] < 10.0
    assert bm["stages"]["student_brain"] >= 0.0
    assert bm["stages"]["evidence_engine"] >= 0.0


def test_phase7_village_economy_evidence_scaling():
    """Phase 7: Resource harvest scales with student's recent learning evidence."""
    test_sid = 999
    conn = sqlite3.connect(str(DB_PATH))
    # Clear test student 999 evidence
    conn.execute("DELETE FROM learning_evidence WHERE student_id = ?", (test_sid,))
    conn.commit()

    harvest_base = village_game.collect_resources(student_id=test_sid)
    assert harvest_base["status"] == "success"
    gold_1 = harvest_base["collected_gold"]
    assert gold_1 == 200, f"Expected base gold 200 for 0 evidence, got {gold_1}"

    # Insert 5 recent learning evidence records for test student 999
    for i in range(5):
        conn.execute("""
            INSERT INTO learning_evidence (evidence_id, interaction_id, student_id, concept_id, skill_id, source, signal_type, observation, strength, confidence, metadata_json, created_at)
            VALUES (?, 'test_session', ?, 'TEST_CONCEPT', 'TEST_SKILL', 'mcq_assessment', 'CONCEPTUAL_SUCCESS', 'Unit test observation', 0.9, 0.9, '{}', datetime('now'))
        """, (f"test_evi_econ_{i}_{uuid.uuid4().hex[:6]}", test_sid))
    conn.commit()
    conn.close()

    harvest_scaled = village_game.collect_resources(student_id=test_sid)
    gold_2 = harvest_scaled["collected_gold"]

    assert gold_2 > gold_1, f"Expected evidence-based harvest ({gold_2}) to exceed baseline ({gold_1})"
    assert gold_2 == 200 + (5 * 130)  # 850
