import json
import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.core.governor import Governor
from backend.core.coach_service import CoachService

class TestStagedProgressiveStreaming:
    """Rigorous tests for Staged Progressive Cognitive Streaming."""

    def setup_method(self):
        self.gov = Governor()
        self.client = TestClient(app)

    def test_governor_stream_event_sequence(self):
        """Validates that Governor yields stage1_grounding first (< 50ms), then tokens, then done."""
        events = list(self.gov.process_conversational_turn_stream(
            student_id=1,
            user_message="Why does resistance oppose current flow?",
            concept_id="EC_04"
        ))

        assert len(events) >= 3, "Stream must yield at least stage1, tokens, and done"
        
        # 1. Stage 1 Grounding Event
        first_event = events[0]
        assert first_event["type"] == "stage1_grounding"
        payload1 = first_event["payload"]
        assert payload1["concept_id"] == "EC_04"
        assert "mental_model_anchor" in payload1
        assert len(payload1["mental_model_anchor"]) > 10
        assert payload1["deterministic_ms"] < 100.0, f"Deterministic latency too high: {payload1['deterministic_ms']}ms"
        assert payload1["pedagogical_strategy"] in ("FOUNDATIONAL_EXPLANATION", "DEMAND_DEEP_EXPLANATION", "STANDARD_SCAFFOLDING")

        # 2. Stage 2 Token Events
        token_events = [e for e in events if e["type"] == "token"]
        assert len(token_events) > 0
        for te in token_events:
            assert "token" in te["payload"]

        # 3. Stage 3 Done Event
        last_event = events[-1]
        assert last_event["type"] == "done"
        payload_done = last_event["payload"]
        assert payload_done["status"] == "completed"
        assert "coach_response" in payload_done
        assert len(payload_done["coach_response"]) > 0
        assert "telemetry" in payload_done
        telemetry = payload_done["telemetry"]
        assert telemetry["deterministic_ms"] > 0
        assert telemetry["token_count"] > 0
        assert "tokens_per_second" in telemetry

    def test_api_sse_wire_format(self):
        """Validates that /api/chat/message/stream returns well-formed SSE packets."""
        res = self.client.post("/api/chat/message/stream", json={
            "session_id": "sess_sse_test",
            "message": "Can you explain Ohm's Law?",
            "concept_id": "EC_05",
            "format": "sse"
        })
        assert res.status_code == 200
        assert "text/event-stream" in res.headers["content-type"]
        assert res.headers.get("x-accel-buffering") == "no"
        assert "no-cache" in res.headers.get("cache-control", "")

        body = res.text
        lines = body.split("\n")
        events_found = [l.replace("event:", "").strip() for l in lines if l.startswith("event:")]
        assert "stage1_grounding" in events_found
        assert "token" in events_found
        assert "done" in events_found

        # Parse stage1_grounding JSON
        data_lines = [l.replace("data:", "").strip() for l in lines if l.startswith("data:")]
        stage1_data = json.loads(data_lines[0])
        assert stage1_data["concept_id"] == "EC_05"
        assert "Ohm's law" in stage1_data["mental_model_anchor"] or "voltage" in stage1_data["mental_model_anchor"]

    def test_api_raw_stream_format(self):
        """Validates that format='raw' returns plain text token stream for backward compatibility."""
        res = self.client.post("/api/chat/message/stream", json={
            "session_id": "sess_raw_test",
            "message": "What is electric current?",
            "concept_id": "EC_02",
            "format": "raw"
        })
        assert res.status_code == 200
        assert "text/plain" in res.headers["content-type"]
        assert len(res.text) > 0
        assert "event:" not in res.text

    def test_zero_llm_fast_path_gratitude(self):
        """Validates Zero-LLM Fast Path for gratitude/closure messages."""
        events = list(self.gov.process_conversational_turn_stream(
            student_id=1,
            user_message="Thank you, that helped!",
            concept_id="EC_01"
        ))
        done_event = events[-1]
        telemetry = done_event["payload"]["telemetry"]
        assert telemetry["llm_bypassed"] is True
        assert "welcome" in done_event["payload"]["coach_response"].lower()
