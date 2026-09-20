"""
Unit & Integration Tests for OneBuk Agent Village Runtime & OS Hub
===================================================================
Validates:
  1. 12-Agent registration, metadata, and singleton behavior.
  2. Asynchronous circular event bus dispatch and trace buffer.
  3. Hardware telemetry, RAM, CPU, and thermal load-shedding states.
  4. Sub-15ms deterministic cognitive cycle compliance.
  5. FastAPI Village REST endpoints (/api/village/*).
"""

import pytest
from fastapi.testclient import TestClient
from backend.core.agent_village import village, AgentVillage, VillageEvent
from backend.main import app


def test_agent_village_singleton_and_registration():
    v1 = AgentVillage()
    v2 = AgentVillage()
    assert v1 is v2, "AgentVillage must be a strict singleton."

    agents = village.get_agents()
    assert len(agents) == 12, f"Expected 12 specialized agents, got {len(agents)}"

    expected_roles = {
        "governor": "Central Orchestrator",
        "evidence_engine": "Signal Ingestion",
        "student_brain": "Cognitive Twin",
        "knowledge_graph": "Prerequisite DAG",
        "diagnostic": "Misconception Hunter",
        "pedagogy": "Arbitrator",
        "coach": "Expressive Articulator",
        "simulation": "Physics Solver",
        "hardware_bridge": "Edge GPIO Interface",
        "resource_monitor": "Hardware Sentinel",
        "documentation": "Audit & Reports",
        "qa": "Invariant Watchdog"
    }

    for agent_id, expected_role in expected_roles.items():
        agent = village.get_agent(agent_id)
        assert agent is not None, f"Agent {agent_id} not registered"
        assert agent.role == expected_role
        assert agent.color.startswith("#")
        assert len(agent.description) > 10


def test_event_bus_dispatch_and_history():
    initial_count = len(village.get_events())
    
    test_evt = VillageEvent(
        event_type="TEST_UNIT_SIGNAL",
        source_agent="diagnostic",
        target_agent="pedagogy",
        payload={"diagnostic_score": 0.88, "unit_test": True}
    )
    dispatched = village.dispatch_event(test_evt)

    assert dispatched.event_id.startswith("evt_")
    assert dispatched.latency_ms >= 0.0

    recent_events = village.get_events(limit=50)
    assert len(recent_events) >= initial_count + 1

    matched = [e for e in recent_events if e.event_type == "TEST_UNIT_SIGNAL"]
    assert len(matched) > 0
    assert matched[-1].payload.get("unit_test") is True


def test_resource_monitor_telemetry():
    telemetry = village.get_telemetry()
    assert telemetry.ram_total_mb > 0
    assert telemetry.ram_used_mb >= 0
    assert telemetry.cpu_percent >= 0.0
    assert telemetry.temperature_c > 0.0
    assert telemetry.thermal_state in ["NOMINAL", "THROTTLED", "CRITICAL"]
    assert telemetry.uptime_seconds >= 0.0


def test_deterministic_cycle_benchmark():
    benchmark = village.run_deterministic_cycle_benchmark(
        concept_id="EC_04",
        answer="V = I * R"
    )

    assert benchmark["budget_compliance"] is True, f"Deterministic cycle exceeded 15ms: {benchmark['total_latency_ms']} ms"
    assert benchmark["total_latency_ms"] < 15.0
    assert benchmark["headroom_pct"] > 0.0

    stages = benchmark["stages"]
    assert "evidence_engine" in stages
    assert "student_brain" in stages
    assert "knowledge_graph" in stages
    assert "diagnostic" in stages
    assert "pedagogy" in stages
    assert "governor_dispatch" in stages

    outcome = benchmark["outcome"]
    assert outcome["action"] == "ADVANCE_TOPIC"
    assert "EC_05" in outcome["unlocked_next"]


def test_api_village_endpoints():
    client = TestClient(app)

    # 1. GET /api/village/status
    res = client.get("/api/village/status")
    assert res.status_code == 200
    data = res.json()
    assert data["total_agents"] == 12
    assert data["village_status"] == "OPERATIONAL"

    # 2. GET /api/village/events
    res = client.get("/api/village/events")
    assert res.status_code == 200
    data = res.json()
    assert "events" in data
    assert len(data["events"]) > 0

    # 3. POST /api/village/dispatch
    res = client.post("/api/village/dispatch", json={
        "event_type": "API_INTEGRATION_TEST_EVENT",
        "source_agent": "governor",
        "target_agent": "all",
        "payload": {"ping": "pong"}
    })
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "success"
    assert data["event"]["event_type"] == "API_INTEGRATION_TEST_EVENT"

    # 4. GET /api/village/telemetry
    res = client.get("/api/village/telemetry")
    assert res.status_code == 200
    data = res.json()
    assert "thermal_state" in data
    assert "cpu_percent" in data

    # 5. POST /api/village/benchmark
    res = client.post("/api/village/benchmark", json={
        "concept_id": "EC_04",
        "answer": "V = I * R"
    })
    assert res.status_code == 200
    data = res.json()
    assert data["budget_compliance"] is True
    assert data["total_latency_ms"] < 15.0
