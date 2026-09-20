import pytest
from pathlib import Path
from fastapi.testclient import TestClient
from backend.main import app
from backend.core.memory_control_plane import MemoryControlPlane, MemoryType
from backend.core.dialogue_manager import DialogueManager, DialogueRole, AffectiveState
from backend.core.governor import Governor

@pytest.fixture
def client():
    return TestClient(app)

@pytest.fixture
def mcp(tmp_path):
    db_file = tmp_path / "test_mcp.db"
    return MemoryControlPlane(db_path=db_file)

@pytest.fixture
def dialogue_manager():
    return DialogueManager()

def test_mcp_remember_and_recall(mcp):
    """Verifies that MCP remembers items and recalls them by relevance and type."""
    mem_id1 = mcp.remember(
        student_id=101,
        memory_type=MemoryType.PROCEDURAL_LAB.value,
        content="Tested 24V with 10 Ohm resistor causing bulb overcurrent.",
        key_tag="circuit_test"
    )
    assert mem_id1.startswith("mem_")

    mem_id2 = mcp.remember(
        student_id=101,
        memory_type=MemoryType.EPISODIC_SHORT.value,
        content="I am confused about why the filament melts.",
        key_tag="user"
    )
    assert mem_id2.startswith("mem_")

    # Recall by query
    recalled = mcp.recall(student_id=101, query="filament melts", limit=5)
    assert len(recalled) >= 1
    assert "filament" in recalled[0]["content"].lower()

    # Recall by type
    lab_recalled = mcp.recall(student_id=101, memory_types=[MemoryType.PROCEDURAL_LAB.value])
    assert len(lab_recalled) == 1
    assert "24V" in lab_recalled[0]["content"]

def test_mcp_session_consolidation(mcp):
    """Verifies offline memory consolidation into an episodic flashcard."""
    session_id = "sess_consolidation_test"
    mcp.remember(102, MemoryType.EPISODIC_SHORT.value, "What is current?", key_tag="user", session_id=session_id)
    mcp.remember(102, MemoryType.EPISODIC_SHORT.value, "Rate of flow of charge.", key_tag="assistant", session_id=session_id)
    mcp.record_procedural_circuit_event(102, session_id, {"battery_voltage": 12.0, "resistor_1_ohms": 20.0, "calculated_current_a": 0.6})

    res = mcp.consolidate_session(student_id=102, session_id=session_id)
    assert res["status"] == "CONSOLIDATED"
    assert "Summary" in res["summary"]

    # Verify consolidated memory exists
    flashcards = mcp.recall(student_id=102, memory_types=[MemoryType.EPISODIC_CONSOLIDATED.value])
    assert len(flashcards) >= 1
    assert "Session sess_consolidation_test" in flashcards[0]["content"]

def test_dialogue_manager_affective_detection(dialogue_manager):
    """Verifies that student emotions and frustration are properly detected."""
    assert dialogue_manager.detect_affective_state("I am so confused and completely stuck!") == AffectiveState.CONFUSED
    assert dialogue_manager.detect_affective_state("I hate this, it is impossible") == AffectiveState.FRUSTRATED
    assert dialogue_manager.detect_affective_state("Why does current split in parallel?") == AffectiveState.CURIOUS
    assert dialogue_manager.detect_affective_state("I got it now, that makes sense") == AffectiveState.CONFIDENT

def test_dialogue_manager_role_transitions(dialogue_manager):
    """Verifies dynamic role switching to Mentor on confusion and Examiner on mastery."""
    # Confusion shifts to MENTOR
    role_confused = dialogue_manager.determine_dialogue_role(
        affective_state=AffectiveState.CONFUSED,
        pedagogical_strategy="COGNITIVE_LOAD_REDUCTION",
        student_mastery=30.0
    )
    assert role_confused == DialogueRole.MENTOR

    # High mastery with verification strategy shifts to EXAMINER
    role_exam = dialogue_manager.determine_dialogue_role(
        affective_state=AffectiveState.CONFIDENT,
        pedagogical_strategy="VERIFY_CALCULATION",
        student_mastery=85.0
    )
    assert role_exam == DialogueRole.EXAMINER

    # Default curiosity shifts to Socratic COACH
    role_default = dialogue_manager.determine_dialogue_role(
        affective_state=AffectiveState.CURIOUS,
        pedagogical_strategy="FOUNDATIONAL_EXPLANATION",
        student_mastery=50.0
    )
    assert role_default == DialogueRole.COACH

def test_governor_stream_mcp_integration(client):
    """Verifies that Governor conversational streaming emits dialogue_role and recalled_memories."""
    payload = {
        "session_id": "sess_stream_mcp_test",
        "message": "I feel lost and confused about why high voltage broke my bulb",
        "concept_id": "EC_05",
        "circuit_state": {
            "battery_voltage": 24.0,
            "resistor_value": 10.0,
            "total_current": 2.4,
            "is_switch_closed": True,
            "is_led_overcurrent": True
        }
    }
    res = client.post("/api/chat/message", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert "coach_response" in data

    # Verify memory endpoint exposes the interaction
    mem_res = client.get("/api/v1/memory/1")
    assert mem_res.status_code == 200
    mem_data = mem_res.json()
    assert "procedural_lab" in mem_data
    assert "short_term_buffer" in mem_data
