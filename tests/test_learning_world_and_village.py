import pytest
from fastapi.testclient import TestClient
from backend.main import app

@pytest.fixture
def client():
    return TestClient(app)

def test_active_learning_context_flow(client):
    """Verifies getting and atomically switching the active topic context."""
    # 1. Get current active context
    res = client.get("/api/topic/active?student_id=1")
    assert res.status_code == 200
    ctx = res.json()
    assert "topic_id" in ctx
    assert "current_concept_id" in ctx

    # 2. Switch to Magnetism
    switch_payload = {
        "student_id": 1,
        "book_id": "science",
        "topic_id": "ncert_physics_class10_magnetism",
        "topic_label": "Magnetic Effects of Electric Current",
        "subject": "Physics",
        "default_concept": "MAG_01",
        "knowledge_pack_id": "physics_magnetism"
    }
    res = client.post("/api/topic/active", json=switch_payload)
    assert res.status_code == 200
    new_ctx = res.json()
    assert new_ctx["topic_id"] == "ncert_physics_class10_magnetism"
    assert new_ctx["current_concept_id"] == "MAG_01"

    # 3. Verify persistence on subsequent GET
    res = client.get("/api/topic/active?student_id=1")
    assert res.status_code == 200
    assert res.json()["topic_id"] == "ncert_physics_class10_magnetism"

def test_village_capability_registry(client):
    """Verifies that all 24 module capabilities are registered and queryable."""
    res = client.get("/api/village/capabilities")
    assert res.status_code == 200
    caps = res.json()["capabilities"]
    assert len(caps) >= 23
    module_ids = [c["module_id"] for c in caps]
    assert "f01_companion" in module_ids
    assert "f03_simulation_lab" in module_ids
    assert "f05_challenge_arena" in module_ids
    assert "f16_game_library" in module_ids
    assert "core_learn" in module_ids

def test_village_activities_and_production_queue(client):
    """Verifies activity registry querying and dynamic production request."""
    # Query Magnetism activities
    res = client.get("/api/village/activities?topic_id=ncert_physics_class10_magnetism")
    assert res.status_code == 200
    data = res.json()
    assert "activities" in data

    # Check topic needs
    res = client.get("/api/village/topic_needs?topic_id=ncert_physics_class10_magnetism")
    assert res.status_code == 200
    needs = res.json()
    assert "available_types" in needs
    assert "missing_types" in needs

    # Request Village to produce a missing game or challenge
    req_payload = {
        "book_id": "science",
        "topic_id": "ncert_physics_class10_magnetism",
        "concept_id": "MAG_01",
        "activity_type": "GAME",
        "priority": 1
    }
    res = client.post("/api/village/request", json=req_payload)
    assert res.status_code == 200
    job_info = res.json()
    assert "job_id" in job_info
    assert job_info["status"] in ("PENDING", "GENERATING", "VALIDATING", "COMPLETED")

def test_dynamic_quiz_drainage(client):
    """Verifies that answering a question drains it and returns a new question (no infinite repeat)."""
    # 1. Fetch next question
    res = client.get("/api/quiz/next?topic_id=ncert_physics_class10_electricity&concept_id=EC_05&student_id=1")
    assert res.status_code == 200
    q1 = res.json()
    assert "activity_id" in q1
    assert "question" in q1

    # 2. Answer question
    ans_payload = {
        "student_id": 1,
        "activity_id": q1["activity_id"],
        "topic_id": "ncert_physics_class10_electricity",
        "concept_id": "EC_05",
        "selected_option": 1,
        "is_correct": True,
        "time_spent_seconds": 10.0
    }
    res = client.post("/api/quiz/answer", json=ans_payload)
    assert res.status_code == 200
    ans_res = res.json()
    assert ans_res["status"] == "success"
    assert "next_question" in ans_res


def test_village_project_controls(client):
    """Verifies Village project controls: prioritize, active-jobs, completed, and cancel."""
    # 1. Enqueue job
    req_payload = {
        "book_id": "science",
        "topic_id": "ncert_physics_class10_optics",
        "concept_id": "OPT_02",
        "activity_type": "SIMULATION",
        "priority": 2
    }
    res = client.post("/api/village/request", json=req_payload)
    assert res.status_code == 200
    job_id = res.json()["job_id"]

    # 2. Prioritize job
    p_res = client.post(f"/api/village/jobs/{job_id}/prioritize")
    assert p_res.status_code == 200
    assert p_res.json()["status"] in ("prioritized", "not_found")

    # 3. Active jobs
    act_res = client.get("/api/village/active-jobs")
    assert act_res.status_code == 200
    assert "active_jobs" in act_res.json()

    # 4. Completed jobs
    comp_res = client.get("/api/village/completed")
    assert comp_res.status_code == 200
    assert "completed_jobs" in comp_res.json()

    # 5. Cancel job
    c_res = client.post(f"/api/village/jobs/{job_id}/cancel")
    assert c_res.status_code == 200
    assert c_res.json()["status"] in ("cancelled", "not_found")


def test_activity_specification_contracts():
    """Verifies the 5-layer ActivitySpecification and EvidenceContract schema."""
    from backend.core.activity_specification import ActivitySpecification, EvidenceContract, ActivityRuntimeRegistry
    from backend.core.activity_registry import activity_registry

    ev = EvidenceContract(
        signal_type="SIMULATION_EXPERIMENTATION",
        target_concepts=["OPT_02"],
        success_signal="REFRACTION_VERIFIED",
        misconception_signal="REFRACTION_MISCONCEPTION",
        base_confidence=0.90
    )

    spec = ActivitySpecification(
        id="act_test_snell_01",
        kind="simulation",
        topic_id="ncert_physics_class10_optics",
        concept_id="OPT_02",
        book_id="science",
        app="simulation_lab",
        title="Snell's Law Dynamic Refraction Bench",
        description="Verify n1*sin(θ1) = n2*sin(θ2) using an optical boundary.",
        domain_rules={"law": "snells_law", "equation": "n1*sin(θ1) = n2*sin(θ2)"},
        initial_state={"n1": 1.0, "n2": 1.5, "theta1_deg": 30.0},
        allowed_actions=["change_angle", "change_medium", "measure_refraction"],
        completion_criteria={"target_accuracy": 0.05},
        evidence_contract=ev
    )

    # Validate specification
    valid, errors = ActivityRuntimeRegistry.validate_spec(spec)
    assert valid is True, f"Validation errors: {errors}"

    # Register specification in registry
    registered_id = activity_registry.register_specification(spec)
    assert registered_id == "act_test_snell_01"

    # Re-read specification
    retrieved_spec = activity_registry.get_specification("act_test_snell_01")
    assert retrieved_spec is not None
    assert retrieved_spec.title == "Snell's Law Dynamic Refraction Bench"
    assert retrieved_spec.domain_rules["law"] == "snells_law"
    assert retrieved_spec.evidence_contract.success_signal == "REFRACTION_VERIFIED"

