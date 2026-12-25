import pytest
from fastapi.testclient import TestClient
from backend.main import app

@pytest.fixture
def client():
    return TestClient(app)

def test_brain_map_html_served(client):
    """Verifies that /brain_map serves the bespoke D3.js Brain Map HTML."""
    res = client.get("/brain_map")
    assert res.status_code == 200
    assert "text/html" in res.headers["content-type"]
    assert "brain-map-svg" in res.text
    assert "Your Learning Journey" in res.text

def test_brain_map_data_endpoint(client):
    """Verifies that /api/brain_map_data returns nodes, edges, session stats, and alerts."""
    res = client.get("/api/brain_map_data?student_id=1")
    assert res.status_code == 200
    data = res.json()
    assert "nodes" in data
    assert "edges" in data
    assert "session_stats" in data
    assert "my_path" in data
    assert "whats_next" in data
    assert len(data["nodes"]) >= 10
    
    first_node = data["nodes"][0]
    assert "id" in first_node
    assert "name" in first_node
    assert "bkt_score" in first_node
    assert 0.0 <= first_node["bkt_score"] <= 1.0

def test_brain_map_topic_filter_optics(client):
    """Verifies that selecting 'Optics' filters specifically to Optics concepts with valid edges."""
    res = client.get("/api/brain_map_data?topic=Optics")
    assert res.status_code == 200
    data = res.json()
    assert data["active_chapter"] == "Optics"
    assert len(data["nodes"]) == 5
    node_ids = set(n["id"] for n in data["nodes"])
    # All edges must only link nodes present in this active view
    for e in data["edges"]:
        assert e["source"] in node_ids
        assert e["target"] in node_ids
        assert e["source"] != e["target"]

def test_brain_map_topic_filter_all(client):
    """Verifies that requesting 'all' returns all concepts across chapters."""
    res = client.get("/api/brain_map_data?topic=all")
    assert res.status_code == 200
    data = res.json()
    assert data["active_chapter"] == "All Concepts"
    assert len(data["nodes"]) > 20
    assert "available_chapters" in data
    assert "Optics" in data["available_chapters"]
    assert "Electric Current & Circuits" in data["available_chapters"] or "Electric Circuits" in data["available_chapters"]

def test_circuit_state_aware_coach(client):
    """Verifies that the Socratic Coach is aware of live circuit parameters and answers intelligently."""
    import uuid
    payload = {
        "session_id": f"sess_circuit_test_{uuid.uuid4().hex[:8]}",
        "message": "why high voltage bust the bulb",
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
    coach_text = data.get("coach_response", "")
    # Should discuss heating, filament, melting, voltage, or current, NOT the generic canned non-sequitur
    assert any(term in coach_text.lower() for term in ["filament", "heat", "current", "voltage", "joule", "melt", "thermal"])
