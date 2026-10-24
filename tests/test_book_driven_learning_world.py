import pytest
import sqlite3
import io
import uuid
from fastapi.testclient import TestClient
from backend.main import app, DB_PATH
from backend.core.active_context import active_context_store
from backend.core.governor import Governor

# Generate unique session IDs per test run to avoid cross-run conversation context collisions
_run_id = uuid.uuid4().hex[:8]

@pytest.fixture
def client():
    return TestClient(app)

@pytest.fixture
def governor():
    return Governor(db_path=str(DB_PATH))

@pytest.fixture(autouse=True)
def reset_student_1_context():
    """Resets active context after each test and clears stale conversation contexts."""
    # Clear stale conversation contexts from prior runs for test sessions
    try:
        import sqlite3 as _sql
        conn = _sql.connect(str(DB_PATH), timeout=10.0)
        conn.execute("DELETE FROM conversation_contexts WHERE session_id LIKE 'sess_%_test%'")
        conn.commit()
        conn.close()
    except Exception:
        pass
    yield
    active_context_store.switch_topic(
        student_id=1,
        book_id="science",
        topic_id="ncert_physics_class10_electricity",
        topic_label="Electric Circuits",
        subject="Physics",
        default_concept="EC_05",
        knowledge_pack_id="physics_electricity"
    )


def test_01_document_upload_and_hierarchy_extraction(client):
    """
    Step 1: Upload a new learning document.
    OneBuk extracts structure and content (chunks, topics, dynamic concepts).
    Home screen book listing differentiates uploaded vs curriculum books.
    """
    sample_content = (
        "# Chapter 1: Introduction to Ecology and Ecosystems\n\n"
        "An ecosystem is a structural and functional unit of ecology where living organisms interact "
        "with each other and the surrounding physical environment.\n\n"
        "## Topic: Trophic Levels and Energy Flow\n"
        "Energy enters ecosystems primarily through photosynthesis by primary producers (autotrophs). "
        "Herbivores consume producers, and carnivores consume herbivores. The 10 percent law states that "
        "only 10 percent of energy is transferred from one trophic level to the next.\n\n"
        "## Topic: Biogeochemical Cycles\n"
        "Nutrients like nitrogen and carbon circulate through living organisms and abiotic reservoirs."
    )

    file_bytes = io.BytesIO(sample_content.encode("utf-8"))

    # Upload document
    upload_res = client.post(
        "/api/ingest/upload",
        files={"file": ("Ecology_Fundamentals.md", file_bytes, "text/markdown")},
        data={"title": "Ecology & Environmental Biology", "subject": "Biology"}
    )
    assert upload_res.status_code == 200, upload_res.text
    upload_data = upload_res.json()
    assert upload_data["status"] in ("success", "complete")
    assert upload_data["book_id"] is not None
    uploaded_book_id = str(upload_data["book_id"])
    assert upload_data["chunks_count"] >= 1
    assert upload_data["concepts_count"] >= 1

    # Verify unified book catalog distinguishes uploaded from curriculum
    books_res = client.get("/api/books")
    assert books_res.status_code == 200
    all_books = books_res.json()["books"]
    
    # Check that our uploaded book is present and marked as uploaded
    uploaded_entry = next((b for b in all_books if str(b["id"]) == uploaded_book_id), None)
    assert uploaded_entry is not None
    assert uploaded_entry["is_uploaded"] is True
    assert uploaded_entry["title"] == "Ecology & Environmental Biology"

    # Check curriculum books (e.g. Science, Mathematics, History) have is_uploaded = False
    curriculum_entry = next((b for b in all_books if b["id"] == 1), None)
    assert curriculum_entry is not None
    assert curriculum_entry["is_uploaded"] is False

    # Verify hierarchical topic retrieval for uploaded book
    topics_res = client.get(f"/api/books/{uploaded_book_id}/topics")
    assert topics_res.status_code == 200
    t_data = topics_res.json()
    assert t_data["is_uploaded"] is True
    assert len(t_data["topics"]) >= 1


def test_02_mathematics_quadrilaterals_learning_world(client, governor):
    """
    Step 2 & 3: Select Mathematics -> Quadrilaterals.
    Verify authoritative active context, roadmap, retrieval, and ZERO electricity contamination.
    """
    # 1. Switch Active Context to Quadrilaterals
    switch_res = client.post("/api/topic/active", json={
        "student_id": 1,
        "book_id": "2",
        "topic_id": "quadrilaterals",
        "topic_label": "Quadrilaterals & Geometry",
        "subject": "Mathematics",
        "default_concept": "QUAD_01"
    })
    assert switch_res.status_code == 200
    ctx = switch_res.json()
    assert ctx["topic_id"] == "quadrilaterals"
    assert ctx["subject"] == "Mathematics"
    assert ctx["current_concept_id"] == "QUAD_01"

    # 2. Ask "What do I need to learn in quadrilaterals?"
    # Process turn through Governor
    turn_res = governor.process_conversational_turn(
        session_id=f"sess_math_quad_test_{_run_id}",
        student_id=1,
        user_message="What do I need to learn in quadrilaterals?",
        concept_id="QUAD_01",
        book_id="2",
        topic_id="quadrilaterals"
    )
    coach_text = turn_res["coach_response"]
    citations = turn_res["citations"]

    # Assert topic fidelity
    assert any(term in coach_text.lower() for term in ["quadrilateral", "angle", "four", "geometry", "polygon"])
    
    # CRITICAL: Verify ZERO Electric Circuits or Physics contamination
    assert "electric" not in coach_text.lower()
    assert "circuit" not in coach_text.lower()
    assert "ohm" not in coach_text.lower()
    assert "resistor" not in coach_text.lower()
    assert "volts" not in coach_text.lower()

    # Verify citations are Mathematics citations
    assert len(citations) >= 1
    for cit in citations:
        assert "Mathematics" in cit or "Quadrilateral" in cit
        assert "Electricity" not in cit
        assert "Physics" not in cit

    # 3. Verify Brain Map returns Quadrilateral nodes
    bm_res = client.get("/api/brain-map/graph?student_id=1")
    assert bm_res.status_code == 200
    bm_nodes = bm_res.json()["nodes"]
    assert any("QUAD" in n["id"] for n in bm_nodes)
    assert not any("EC_" in n["id"] for n in bm_nodes)

    # 4. Record learning evidence & verify saved progress
    prog_res = client.post("/api/learner/progress", json={
        "student_id": 1,
        "topic_id": "quadrilaterals",
        "concept_id": "QUAD_01",
        "mastery_delta": 0.35,
        "time_spent_delta": 180
    })
    assert prog_res.status_code == 200
    p_data = prog_res.json()
    assert p_data["concept_id"] == "QUAD_01"
    assert p_data["mastery"] >= 0.35


def test_03_history_french_revolution_learning_world(client, governor):
    """
    Step 7 & 8: Switch to History -> The French Revolution.
    Verify context switches completely to History with zero math/physics contamination.
    """
    # 1. Switch Active Context to French Revolution
    switch_res = client.post("/api/topic/active", json={
        "student_id": 1,
        "book_id": "3",
        "topic_id": "the_french_revolution",
        "topic_label": "The French Revolution",
        "subject": "Social Science",
        "default_concept": "FR_01"
    })
    assert switch_res.status_code == 200
    ctx = switch_res.json()
    assert ctx["topic_id"] == "the_french_revolution"
    assert ctx["subject"] == "Social Science"
    assert ctx["current_concept_id"] == "FR_01"

    # 2. Ask "What caused the French Revolution?"
    turn_res = governor.process_conversational_turn(
        session_id=f"sess_history_fr_test_{_run_id}",
        student_id=1,
        user_message="What factors and events caused the French Revolution?",
        concept_id="FR_01",
        book_id="3",
        topic_id="the_french_revolution"
    )
    coach_text = turn_res["coach_response"]
    citations = turn_res["citations"]

    # Assert historical fidelity
    assert any(term in coach_text.lower() for term in ["french", "revolution", "estate", "society", "louis", "bastille", "peasant", "tax"])

    # CRITICAL: Verify ZERO Electric Circuits or Quadrilaterals contamination
    assert "electric" not in coach_text.lower()
    assert "circuit" not in coach_text.lower()
    assert "quadrilateral" not in coach_text.lower()
    assert "ohm" not in coach_text.lower()

    # Verify citations are World History citations
    assert len(citations) >= 1
    for cit in citations:
        assert "History" in cit or "French Revolution" in cit
        assert "Electricity" not in cit
        assert "Mathematics" not in cit

    # 3. Verify Brain Map returns History nodes
    bm_res = client.get("/api/brain-map/graph?student_id=1")
    assert bm_res.status_code == 200
    bm_nodes = bm_res.json()["nodes"]
    assert any("FR_" in n["id"] for n in bm_nodes)
    assert not any("QUAD_" in n["id"] for n in bm_nodes)
    assert not any("EC_" in n["id"] for n in bm_nodes)

    # 4. Check simulation lab availability for history topic
    # History does not have a physical simulation; VillageActivityPreparingCard / honest alternative
    activities_res = client.get("/api/village/activities?topic_id=the_french_revolution")
    assert activities_res.status_code == 200
    act_data = activities_res.json()
    # Confirm it does not substitute circuit lab
    sim_activities = [a for a in act_data.get("activities", []) if a.get("type") == "CIRCUIT_SIMULATION"]
    assert len(sim_activities) == 0


def test_04_topic_switching_progress_preservation(client):
    """
    Step 10: Return to Quadrilaterals and verify saved progress is preserved.
    """
    # 1. Record progress in Math / Quadrilaterals first
    client.post("/api/learner/progress", json={
        "student_id": 1,
        "topic_id": "quadrilaterals",
        "concept_id": "QUAD_01",
        "mastery_delta": 0.35,
        "time_spent_delta": 180
    })

    # 2. Record progress in History
    client.post("/api/learner/progress", json={
        "student_id": 1,
        "topic_id": "the_french_revolution",
        "concept_id": "FR_01",
        "mastery_delta": 0.40,
        "time_spent_delta": 240
    })

    # 2. Switch back to Quadrilaterals
    switch_res = client.post("/api/topic/active", json={
        "student_id": 1,
        "book_id": "2",
        "topic_id": "quadrilaterals",
        "topic_label": "Quadrilaterals & Geometry",
        "subject": "Mathematics",
        "default_concept": "QUAD_01"
    })
    assert switch_res.status_code == 200

    # 3. Check progress query for student 1 on QUAD_01
    with sqlite3.connect(str(DB_PATH)) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        quad_row = cur.execute(
            "SELECT level FROM mastery WHERE student_id = 1 AND concept_id = 'QUAD_01'"
        ).fetchone()
        assert quad_row is not None
        assert quad_row["level"] >= 0.35

        fr_row = cur.execute(
            "SELECT level FROM mastery WHERE student_id = 1 AND concept_id = 'FR_01'"
        ).fetchone()
        assert fr_row is not None
        assert fr_row["level"] >= 0.40


def test_05_in_flight_topic_switch_isolation(governor):
    """
    Step 11: In-flight topic switching:
    When a query explicitly passes book_id="2" and topic_id="quadrilaterals",
    it must retrieve and generate within Quadrilaterals even if student active context
    was temporarily switched or vice versa.
    """
    # Force student active context to French Revolution
    active_context_store.switch_topic(
        student_id=1,
        book_id="3",
        topic_id="the_french_revolution",
        topic_label="The French Revolution",
        subject="Social Science",
        default_concept="FR_01"
    )

    # But request payload explicitly specifies Quadrilaterals (e.g. earlier queued turn)
    turn_res = governor.process_conversational_turn(
        session_id=f"sess_math_isolated_{_run_id}",
        student_id=1,
        user_message="Tell me about angle sum in a four-sided shape",
        concept_id="QUAD_01",
        book_id="2",
        topic_id="quadrilaterals"
    )

    # Verifies that explicit request scope takes priority over background active context drift
    assert any("quadrilateral" in cit.lower() or "mathematics" in cit.lower() for cit in turn_res["citations"])
    assert not any("bastille" in cit.lower() or "french" in cit.lower() for cit in turn_res["citations"])


def test_06_failure_states_and_honest_reporting(client):
    """
    Step 12: Test failure states:
    - Missing book returns 404 cleanly
    - Missing concept defaults dynamically to first book node, not EC_01
    """
    # 1. Non-existent book ID returns 404
    res = client.get("/api/books/999999/topics")
    assert res.status_code == 404
    assert "not found" in res.json()["detail"].lower()

    # 2. Switching with non-existent topic still safely resolves to book's dynamic node
    switch_res = client.post("/api/topic/active", json={
        "student_id": 1,
        "book_id": "2",
        "topic_id": "non_existent_topic",
        "topic_label": "Unknown Math Topic",
        "subject": "Mathematics"
    })
    assert switch_res.status_code == 200
    # Must resolve to a real Mathematics concept (QUAD_01), NOT EC_01 or EC_05
    assert switch_res.json()["current_concept_id"].startswith("QUAD")
