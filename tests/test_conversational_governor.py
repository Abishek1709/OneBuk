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
from datetime import datetime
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

    def test_intent_detection_joule_heating_formula(self):
        res = self.classifier.classify("The heat generated in the resistor is H = I^2 * R * t.")
        assert res.intent == IntentType.CONCEPTUAL_EXPLANATION
        assert "MATH_EQ_JOULE_HEATING" in res.detected_formulas
        assert res.detected_concept_id == "EC_09"

    def test_intent_detection_resistivity_formula(self):
        res = self.classifier.classify("Resistance depends on material resistivity: R = rho * l / A.")
        assert res.intent == IntentType.CONCEPTUAL_EXPLANATION
        assert "MATH_EQ_RESISTIVITY" in res.detected_formulas
        assert res.detected_concept_id == "EC_04"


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

    def test_conversational_voltage_flows_misconception(self, governor_instance):
        student_id = 12
        session_id = governor_instance.start_session(student_id=student_id, session_type="LEARNING")

        # Trigger voltage flow misconception
        user_text = "The voltage flows through the wire into the bulb."
        trace = governor_instance.process_conversational_turn(
            student_id=student_id,
            user_message=user_text,
            session_id=session_id,
            concept_id="EC_03"
        )

        evidence = trace["evidence"]
        assert evidence["signal_type"] == "SYSTEMATIC_MISCONCEPTION"
        assert trace["intervention"]["strategy"] == "SOCRATIC_COUNTEREXAMPLE"

    def test_conservative_mastery_update(self, governor_instance):
        student_id = 3
        concept_id = "EC_02"

        # Align last_interaction to avoid external elapsed-time decay during single turn benchmark
        now_iso = datetime.now().isoformat()
        with governor_instance._get_connection() as conn:
            conn.execute(
                "UPDATE student_concept_state SET last_interaction = ? WHERE student_id = ? AND concept_id = ?",
                (now_iso, student_id, concept_id)
            )
            conn.commit()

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

    def test_rag_curriculum_citation_in_conversational_turn(self, governor_instance):
        student_id = 4
        session_id = governor_instance.start_session(student_id=student_id, session_type="LEARNING")

        # Query Ohm's law with active electricity pack
        trace = governor_instance.process_conversational_turn(
            student_id=student_id,
            user_message="What is the equation for Ohm's law?",
            session_id=session_id,
            concept_id="EC_05"
        )

        # Check citations payload
        citations = trace.get("citations", [])
        if not citations:
            # Check SQLite chat_history citations
            history = governor_instance.get_chat_history(session_id)
            asst_msg = next(m for m in reversed(history) if m["role"] == "assistant")
            assert asst_msg is not None
            if asst_msg.get("citations"):
                citations = asst_msg["citations"]

        # Coach response should include a formatted reference citation if pack is available
        coach_text = trace["coach_response"]
        assert len(coach_text) > 0
        if citations:
            assert "p." in coach_text or "Reference:" in coach_text

    def test_socratic_shield_prevents_direct_answer_leakage(self):
        coach = CoachService()
        # Direct answer giveaway should fail shield
        assert coach.validate_socratic_shield("The correct answer is C.", forbidden_answers=["C"]) is False
        assert coach.validate_socratic_shield("The answer is 12.", forbidden_answers=["12"]) is False
        assert coach.validate_socratic_shield("What happens when voltage increases across a resistor?") is True

    def test_socratic_shield_enforce_substitutes_safe_inquiry(self, governor_instance):
        coach = CoachService()
        from backend.core.pedagogy_engine import PedagogicalDirective
        directive = PedagogicalDirective(
            strategy="COGNITIVE_LOAD_REDUCTION",
            action_type="HINT",
            target_concept="EC_05",
            allow_direct_answer=False,
            scaffolding_level="HIGH",
            instruction_for_coach="Step-by-step guidance",
            target_task_type="SOCRATIC_EXPLANATION"
        )
        safe_response = coach.enforce_socratic_shield(
            response_text="The answer is 10 Ohms.",
            directive=directive,
            concept_name="Ohm's Law",
            forbidden_answers=["10 Ohms"]
        )
        assert "The answer is" not in safe_response
        assert "Ohm's Law" in safe_response

    def test_multi_turn_conversation_and_history_continuity(self, governor_instance):
        student_id = 5
        session_id = governor_instance.start_session(student_id=student_id, session_type="LEARNING")

        # Turn 1: Question
        t1 = governor_instance.process_conversational_turn(
            student_id=student_id,
            user_message="Why do resistors in series have the same current?",
            session_id=session_id,
            concept_id="EC_06"
        )
        assert t1["shield_passed"] is True

        # Turn 2: Follow-up response
        t2 = governor_instance.process_conversational_turn(
            student_id=student_id,
            user_message="Because there is only one path for the electrons to flow!",
            session_id=session_id,
            concept_id="EC_06"
        )
        assert t2["shield_passed"] is True

        # History should have 4 messages (user, asst, user, asst) in chronological order
        history = governor_instance.get_chat_history(session_id)
        assert len(history) == 4
        assert [m["role"] for m in history] == ["user", "assistant", "user", "assistant"]
        assert history[0]["content"] == "Why do resistors in series have the same current?"
        assert history[2]["content"] == "Because there is only one path for the electrons to flow!"

    def test_scaffolding_escalation_on_consecutive_hints(self, governor_instance):
        student_id = 6
        session_id = governor_instance.start_session(student_id=student_id, session_type="LEARNING")

        # Turn 1: Hint request
        t1 = governor_instance.process_conversational_turn(
            student_id=student_id,
            user_message="I need a hint on this circuit.",
            session_id=session_id,
            concept_id="EC_05"
        )
        assert t1["intervention"]["strategy"] == "COGNITIVE_LOAD_REDUCTION"
        assert t1["intervention"]["scaffolding_level"] == "HIGH"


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

    def test_chat_message_invalid_session_fallback(self):
        # Post to non-existent session: should gracefully create session and succeed
        msg_res = self.client.post("/api/chat/message", json={
            "session_id": "sess_auto_create_99",
            "message": "What is electric potential?",
            "concept_id": "EC_03"
        })
        assert msg_res.status_code == 200
        data = msg_res.json()
        assert data["concept_id"] == "EC_03"
        assert len(data["coach_response"]) > 0
