import pytest
from pathlib import Path
from backend.core.agent_village import village, VillageEvent, AgentStatus
from backend.core.governor import Governor

DB_PATH = Path("DATABASE/onebuk.db")

def test_agent_village_event_dispatch():
    """Verify AgentVillage event dispatch updates processed count and latency."""
    gov_agent = village.get_agent("governor")
    assert gov_agent is not None
    initial_count = gov_agent.total_events_processed

    evt = VillageEvent(
        event_type="TEST_EVENT",
        source_agent="governor",
        target_agent="student_brain",
        payload={"test": 123}
    )
    village.dispatch_event(evt)

    assert gov_agent.total_events_processed == initial_count + 1
    events = village.get_events(limit=5, event_type="TEST_EVENT")
    assert len(events) >= 1
    assert events[-1].payload.get("test") == 123

def test_governor_turn_dispatches_events():
    """Verify Governor streaming turn dispatches real lifecycle events to AgentVillage."""
    gov = Governor(db_path=DB_PATH)
    events_before = len(village.get_events(limit=500))

    # Run a quick conversational turn stream
    stream = gov.process_conversational_turn_stream(
        student_id=1,
        user_message="hello test governor stream",
        concept_id="EC_01"
    )
    chunks = list(stream)
    assert len(chunks) > 0

    events_after = len(village.get_events(limit=500))
    assert events_after > events_before

    recent_events = village.get_events(limit=10)
    event_types = [e.event_type for e in recent_events]
    assert "TURN_STARTED" in event_types or "TURN_COMPLETED" in event_types
