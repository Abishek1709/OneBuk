"""
OneBuk / IAECLS — Closed-Loop Conversational Governor Tests (Phase 6.3)
=====================================================================
Verifies:
1. Fast deterministic intent classification across all 6 pedagogical categories.
2. Concept linking and equation token extraction from dialogue.
3. Closed-loop process_conversational_turn() execution.
4. Conversational evidence extraction and conservative Student Brain mastery updates (delta <= 0.10).
5. Conversational systematic misconception detection and Socratic counterexample triggering.
6. SQLite chat history persistence and atomic decision trace auditing.
7. API Gateway chat endpoints (/api/chat/message, /api/chat/message/stream, /api/chat/session/{id}/history).
"""

import os
import json
import tempfile
import pytest
from pathlib import Path
from fastapi.testclient import TestClient

from backend.main import app, DB_PATH
from backend.core.governor import Governor
from backend.core.intent_classifier import (
    ConversationalIntentClassifier, IntentType
)
from backend.core.coach_service import CoachService


class TestConversationalIntentClassifier:
    """Validates deterministic intent parsing, confidence calibration, and formula detection."""

    def setup_method(self):
        self.classifier = ConversationalIntentClassifier()

    def test_hint_request_intent(self):
        res = self.classifier.classify("I'm totally stuck, could you please give me a hint?")
        assert res.intent == IntentType.HINT_REQUEST
        assert res.confidence >= 0.85

    def test_confusion_signal_intent(self):
        res = self.classifier.classify("I don't understand why potential difference is measured between two points.")
        assert res.intent == IntentType.CONFUSION_SIGNAL
        assert res.detected_concept_id == "EC_03"
        assert res.confidence >= 0.85

    def test_step_verification_intent(self):
        res = self.classifier.classify("Did I calculate this right? Is the current = 2.5 A?")
        assert res.intent == IntentType.STEP_VERIFICATION
        assert res.confidence >= 0.80

    def test_conceptual_explanation_and_formula_extraction(self):
        res = self.classifier.classify("Because the resistors are in series, V = I * R and current stays the same.")
        assert res.intent == IntentType.CONCEPTUAL_EXPLANATION
        assert "MATH_EQ_V_IR" in res.detected_formulas
        assert res.detected_concept_id in ("EC_05", "EC_06")

    def test_simulation_action_intent(self):
        res = self.classifier.classify("What if I change the battery to 12V and connect a switch?")
        assert res.intent == IntentType.SIMULATION_ACTION

    def test_off_topic_intent(self):
        res = self.classifier.classify("Hello! How are you today?")
        assert res.intent == IntentType.OFF_TOPIC


class TestClosedLoopConversationalGovernor:
    """Validates Governor.process_conversational_turn() end-to-end orchestration."""

    @pytest.fixture
    def governor_instance(self):
        return Governor(db_path=DB_PATH)

    def test_conversational_turn_lifecycle(self, governor_instance):
        student_id = 1
        session_id = governor_instance.start_session(student_id=student_id, session_type="LEARNING")

        # Student explains Ohm's Law
        trace = governor_instance.process_conversational_turn(
            student_id=student_id,
            user_message="According to Ohm's law, voltage is directly proportional to current, V = I * R.",
            session_id=session_id,
            concept_id="EC_05"
        )

        assert trace["cycle_id"].startswith("cyc_")
        assert trace["decision_id"].startswith("dec_")
        assert trace["observation"]["intent"] == "CONCEPTUAL_EXPLANATION"
        assert trace["shield_passed"] is True
        assert len(trace["coach_response"]) > 0

        # Verify chat history was persisted to SQLite
        history = governor_instance.get_chat_history(session_id)
        assert len(history) >= 2
        roles = [m["role"] for m in history]
        assert "user" in roles
        assert "assistant" in roles

        # Verify decision trace was recorded in governor_decisions
        with governor_instance._get_connection() as conn:
            row = conn.execute("SELECT * FROM governor_decisions WHERE decision_id = ?", (trace["decision_id"],)).fetchone()
            assert row is not None
            cycle_trace = json.loads(row["cycle_trace_json"])
            assert cycle_trace["intervention"]["strategy"] == trace["intervention"]["strategy"]

    def test_conversational_misconception_detection(self, governor_instance):
        student_id = 2
        session_id = governor_instance.start_session(student_id=student_id, session_type="LEARNING")

        # Trigger current consumption misconception
        user_text = "The current gets used up by the first resistor, so the second resistor gets less current."
        trace = governor_instance.process_conversational_turn(
            student_id=student_id,
            user_message=user_text,
            session_id=session_id,
            concept_id="EC_06"
        )

        # Misconception catalog should detect this and trigger counterexample
        evidence = trace["evidence"]
        assert evidence["signal_type"] == "SYSTEMATIC_MISCONCEPTION"
        assert trace["intervention"]["strategy"] == "SOCRATIC_COUNTEREXAMPLE"
        assert "conservation of charge" in trace["coach_response"].lower()

    def test_conservative_mastery_update(self, governor_instance):
        student_id = 3
        concept_id = "EC_02"
        state_before = governor_instance.brain.get_concept_state(student_id, concept_id)
        m_before = float(state_before["mastery_score"])

        trace = governor_instance.process_conversational_turn(
            student_id=student_id,
            user_message="Electric current is the flow of electric charges measured in amperes.",
            concept_id=concept_id
        )

        m_after = float(trace["state_after"]["mastery_score"])
        # Mastery increase from a single conversational turn must be conservative (<= 10.0 points)
        delta = m_after - m_before
        assert 0.0 <= delta <= 10.0


class TestConversationalAPIEndpoints:
    """Validates FastAPI chat endpoints with real closed-loop execution."""

    def setup_method(self):
        self.client = TestClient(app)

    def test_chat_session_lifecycle_and_history(self):
        # 1. Start chat session
        start_res = self.client.post("/api/chat/session/start", json={"student_id": 1, "concept_id": "EC_05"})
        assert start_res.status_code == 200
        session_id = start_res.json()["session_id"]

        # 2. Send message via JSON endpoint
        msg_res = self.client.post("/api/chat/message", json={
            "session_id": session_id,
            "message": "Can you give me a hint on how to find resistance if I know voltage is 10V and current is 2A?",
            "concept_id": "EC_05"
        })
        assert msg_res.status_code == 200
        trace = msg_res.json()
        assert trace["observation"]["intent"] == "HINT_REQUEST"
        assert len(trace["coach_response"]) > 0

        # 3. Retrieve chat history from SQLite
        hist_res = self.client.get(f"/api/chat/session/{session_id}/history")
        assert hist_res.status_code == 200
        messages = hist_res.json()["messages"]
        assert len(messages) == 2
        assert messages[0]["role"] == "user"
        assert messages[1]["role"] == "assistant"

    def test_chat_message_streaming_endpoint(self):
        # Stream response tokens
        stream_res = self.client.post("/api/chat/message/stream", json={
            "session_id": "sess_stream_test",
            "message": "Why does resistance increase in a series circuit?",
            "concept_id": "EC_06"
        })
        assert stream_res.status_code == 200
        full_text = stream_res.text
        assert len(full_text) > 0
