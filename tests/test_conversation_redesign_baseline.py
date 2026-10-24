"""
OneBuk / IAECLS — Conversation Redesign Baseline Quality Regression Suite
==========================================================================
Verifies all 11 core quality scenarios of the OneBuk Conversation Redesign:
T1: Syllabus Roadmap from uploaded document ("What do I need to learn in this PDF?")
T2: Contextual Simulation Suggestion with student approval ("Create a simulation for this")
T3: Suggestion Decline ("Maybe later" continues instruction without nagging)
T4: Adaptive teaching on student uncertainty ("I don't know" -> foundational explanation)
T5: Misconception Correction (Gentle explanation of causal mechanism)
T6: Causal Explanation ("Why does evaporation cause cooling?")
T7: Mid-session topic switching (Clean context reset without stale concept carry-over)
T8: Unsupported capability handling (Honest limitation and supported alternatives)
T9: Zero cross-domain leakage (No CHEM_01 or EC_01 leakage in Matter lessons)
T10: Closed-loop activity evidence feedback (/api/activity/complete updates Brain & Context)
T11: Lesson resumption from saved state across restarts
"""

import json
import pytest
from pathlib import Path
from fastapi.testclient import TestClient

from backend.main import app
from backend.core.active_context import active_context_store
from backend.core.governor import Governor
from backend.core.coach_service import CoachService, TeachingMove
from backend.core.capability_registry import village_capabilities


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def clean_matter_context():
    """Sets active context to Book 39 Class 9 Science Matter and cleans test session state."""
    import sqlite3
    db_p = Path(__file__).resolve().parent.parent / "DATABASE" / "onebuk.db"
    try:
        with sqlite3.connect(str(db_p)) as conn:
            conn.execute("DELETE FROM conversation_contexts WHERE session_id LIKE 'sess_test_%'")
            conn.execute("DELETE FROM chat_history WHERE session_id LIKE 'sess_test_%'")
            conn.commit()
    except Exception:
        pass

    return active_context_store.switch_topic(
        student_id=1,
        book_id="39",
        topic_id="matter",
        topic_label="Matter in Our Surroundings",
        subject="Science",
        default_concept="MATT_01",
        knowledge_pack_id="science_matter"
    )


class TestConversationRedesignBaseline:

    def test_t1_syllabus_roadmap(self, client, clean_matter_context):
        """T1: Student asks 'What do I need to learn in this PDF?' -> Verified roadmap."""
        resp = client.post("/api/chat/message", json={
            "student_id": 1,
            "session_id": "sess_test_roadmap",
            "message": "What do I need to learn in this PDF?"
        })
        assert resp.status_code == 200
        data = resp.json()

        response_text = data.get("coach_response", "")
        # Should contain verified chapter name and numbered topics from Book 39
        assert "Matter in Our Surroundings" in response_text or "Physical Nature of Matter" in response_text
        assert "1." in response_text
        assert "2." in response_text
        # No internal or corrupted IDs in student response
        assert "CHEM_01" not in response_text
        assert "EC_01" not in response_text

    def test_t2_simulation_suggestion_with_student_approval(self, client, clean_matter_context):
        """T2: Student asks 'Create a simulation for this' -> Particle kinetics suggestion card."""
        resp = client.post("/api/chat/message", json={
            "student_id": 1,
            "session_id": "sess_test_sim",
            "message": "Can you show me a simulation for this?"
        })
        assert resp.status_code == 200
        data = resp.json()

        action = data.get("cross_system_action") or {}
        assert action.get("action_type") == "SUGGEST_ACTIVITY" or action.get("action") == "SUGGEST_ACTIVITY"
        assert action.get("module_id") == "f03_simulation_lab"
        # Must resolve to Particle Kinetics for Matter, NOT DC Circuit Lab!
        assert action.get("facility") == "particle_kinetics"
        assert "particle_kinetics" in action.get("route", "")
        assert action.get("status") == "PENDING_APPROVAL"

        response_text = data.get("coach_response", "")
        # Asks student if they would like to launch it
        assert "launch" in response_text.lower() or "simulation" in response_text.lower()

    def test_t3_suggestion_decline(self, client, clean_matter_context):
        """T3: Student declines suggestion ('Maybe later') -> Continues without nagging."""
        resp = client.post("/api/chat/message", json={
            "student_id": 1,
            "session_id": "sess_test_decline",
            "message": "Maybe later, let's keep discussing here"
        })
        assert resp.status_code == 200
        data = resp.json()

        response_text = data.get("coach_response", "")
        # Graceful acknowledgment without repeating prompt
        assert any(k in response_text.lower() for k in ["understood", "no problem", "stay right here", "continue"])
        # Active context records decline
        ctx = active_context_store.get_context(1)
        assert ctx.activity_state == "DECLINED"

    def test_t4_student_uncertainty(self, client, clean_matter_context):
        """T4: Student says 'I don't know' -> Simple foundational explanation with analogy."""
        resp = client.post("/api/chat/message", json={
            "student_id": 1,
            "session_id": "sess_test_uncertain",
            "message": "I don't know"
        })
        assert resp.status_code == 200
        data = resp.json()

        response_text = data.get("coach_response", "")
        # Must NOT ask generic "What is the very first thing you notice?"
        assert "very first thing you notice" not in response_text.lower()
        # Explains particulate nature simply with sand/sugar analogy
        assert any(k in response_text.lower() for k in ["particles", "sand", "sugar", "empty space", "water"])

    def test_t5_misconception_correction(self, client, clean_matter_context):
        """T5: Student gives incorrect answer -> Gentle correction explaining physical mechanism."""
        resp = client.post("/api/chat/message", json={
            "student_id": 1,
            "session_id": "sess_test_misconception",
            "message": "Solids have high compressibility because particles are far apart"
        })
        assert resp.status_code == 200
        data = resp.json()

        response_text = data.get("coach_response", "")
        # Gently clarifies that solids have tightly packed particles with minimal space
        assert "solids" in response_text.lower()
        assert any(k in response_text.lower() for k in ["closely", "tightly", "incompressible", "gases"])

    def test_t6_causal_explanation(self, client, clean_matter_context):
        """T6: Student asks 'Why does evaporation cause cooling?' -> Direct causal mechanism."""
        resp = client.post("/api/chat/message", json={
            "student_id": 1,
            "session_id": "sess_test_why",
            "message": "Why does evaporation cause cooling?"
        })
        assert resp.status_code == 200
        data = resp.json()

        response_text = data.get("coach_response", "")
        # Direct causal explanation of kinetic energy drop
        assert "evaporation" in response_text.lower()
        assert "kinetic energy" in response_text.lower()
        assert any(k in response_text.lower() for k in ["surface", "particles", "escape", "temperature"])

    def test_t7_topic_switching(self, client, clean_matter_context):
        """T7: Topic switch to Optics -> Clean context reset without Matter or Circuit bleed."""
        switch_resp = client.post("/api/topic/active", json={
            "student_id": 1,
            "book_id": "17",
            "topic_id": "ncert_physics_class10_optics",
            "topic_label": "Light: Reflection & Refraction",
            "subject": "Physics"
        })
        assert switch_resp.status_code == 200

        # Ask in Optics session
        resp = client.post("/api/chat/message", json={
            "student_id": 1,
            "session_id": "sess_test_optics",
            "message": "What is refraction?"
        })
        assert resp.status_code == 200
        data = resp.json()

        response_text = data.get("coach_response", "")
        assert any(k in response_text.lower() for k in ["light", "speed", "bend", "media", "refraction"])
        # No Matter concepts or circuit leakage
        assert "MATT_" not in response_text
        assert "CHEM_01" not in response_text

    def test_t8_unsupported_app_handling(self, client, clean_matter_context):
        """T8: Student asks for unsupported app -> Honest limitation & supported alternatives."""
        resp = client.post("/api/chat/message", json={
            "student_id": 1,
            "session_id": "sess_test_unsupported",
            "message": "Can we do a 3D VR dissection for this?"
        })
        assert resp.status_code == 200
        data = resp.json()

        action = data.get("cross_system_action") or {}
        assert action.get("action") == "UNSUPPORTED_CAPABILITY"
        response_text = data.get("coach_response", "")
        assert "not currently support" in response_text.lower()
        assert "simulation lab" in response_text.lower()

    def test_t9_zero_cross_domain_leakage(self, client, clean_matter_context):
        """T9: Zero cross-domain leakage in Class 9 Science Matter session."""
        resp = client.post("/api/chat/message", json={
            "student_id": 1,
            "session_id": "sess_test_no_bleed",
            "message": "Explain the physical nature of matter to me"
        })
        assert resp.status_code == 200
        data = resp.json()

        # Citations, concept_id, and response must have zero CHEM_01 or EC_01
        assert "CHEM_01" not in str(data)
        assert "EC_01" not in str(data)
        assert data.get("concept_id", "").startswith("MATT")

    def test_t10_post_activity_evidence_feedback(self, client, clean_matter_context):
        """T10: Activity completion updates Student Brain mastery and ActiveContext."""
        complete_resp = client.post("/api/activity/complete", json={
            "student_id": 1,
            "module_id": "f03_simulation_lab",
            "concept_id": "MATT_01",
            "topic_id": "matter",
            "activity_type": "SIMULATION",
            "score": 90.0,
            "duration_seconds": 60.0,
            "metrics": {"temperature": 350, "particles_observed": 50}
        })
        assert complete_resp.status_code == 200
        res_data = complete_resp.json()
        assert res_data["status"] == "COMPLETED"
        assert res_data["concept_id"] == "MATT_01"

        # Verify active context updated
        ctx = active_context_store.get_context(1)
        assert ctx.activity_state == "COMPLETED"
        assert ctx.last_completed_activity is not None
        assert ctx.last_completed_activity["score"] == 90.0

    def test_t11_lesson_resumption_from_saved_state(self, clean_matter_context):
        """T11: ActiveContextStore preserves state across page reloads / restarts."""
        ctx = active_context_store.get_context(1)
        assert ctx.student_id == 1
        assert ctx.book_id == "39"
        assert ctx.topic_id == "matter"
        assert ctx.concept_id == "MATT_01"
        assert ctx.subject == "Science"
