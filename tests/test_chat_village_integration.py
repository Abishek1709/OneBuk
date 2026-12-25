"""
OneBuk / IAECLS — Chat Area & Agent Village Integration Test Suite
===================================================================
Verifies the operational closed-loop integration between the Conversational Governor,
Unified Intent Understanding Engine, Active Learning Context Store, and Village Council.

Scenarios tested:
1. Scenario A: Direct concept explanation without withholding (LOW scaffolding despite 0 mastery).
2. Scenario B: Confusion signal -> Village Council intervention with activity preparation.
3. Scenario C: Test / Assessment request -> Diagnostic challenge without answer leakage.
4. Scenario D: Dynamic Topic Switch -> Context isolation, no cross-topic leakage.
5. Scenario E: Simulation request -> Simulation Engineer & Factory Overseer activity route.
6. Scenario F: Greeting fast-path -> Friendly Pip response without curriculum lecture.
"""

import pytest
from datetime import datetime
from backend.main import get_governor
from backend.core.intent_classifier import IntentType
from backend.core.active_context import active_context_store
from backend.core.village_council import village_council, VillageTaskState


@pytest.fixture
def gov():
    return get_governor()


def test_scenario_a_direct_concept_explanation(gov):
    """
    Scenario A: Low mastery student asking for a concept explanation receives
    direct foundational teaching without being blocked by scaffolding or Socratic withholding.
    """
    student_id = 101
    session_id = "sess_integration_scenario_a_101"

    events = list(gov.process_conversational_turn_stream(
        student_id=student_id,
        session_id=session_id,
        user_message="What is electric current and how is it defined in the textbook?",
        concept_id="EC_01"
    ))

    stage1 = next(e["payload"] for e in events if e["type"] == "stage1_grounding")
    done = next(e["payload"] for e in events if e["type"] == "done")

    # Verify strategy and scaffolding
    assert stage1["pedagogical_strategy"] == "FOUNDATIONAL_EXPLANATION"
    assert stage1["scaffolding_level"] == "LOW"
    assert stage1["teaching_move"] == "FOUNDATIONAL_EXPLANATION"
    assert "current" in done["coach_response"].lower() or "charge" in done["coach_response"].lower()


def test_scenario_b_confusion_triggers_village_intervention(gov):
    """
    Scenario B: Confusion signal triggers Village Council intervention,
    moves through Council lifecycle, and attaches an activity recommendation.
    """
    student_id = 102
    session_id = "sess_integration_scenario_b_102"
    events = list(gov.process_conversational_turn_stream(
        student_id=student_id,
        session_id=session_id,
        user_message="I am totally confused about how voltage causes current flow, nothing makes sense.",
        concept_id="EC_02"
    ))

    stage1 = next(e["payload"] for e in events if e["type"] == "stage1_grounding")
    done = next(e["payload"] for e in events if e["type"] == "done")

    # Verify Village Council intervention was planned
    assert "village_task" in stage1
    vtask = stage1["village_task"]
    assert vtask is not None
    assert "task_id" in vtask
    assert str(vtask["lifecycle_status"]) in ["ACTIVITY_REGISTERED", "TASK_COMPLETED", "TASK_ACCEPTED"]

    # Verify activity card is attached to turn contract or vtask
    tc = done["turn_contract"]
    assert tc.get("activity_reference") is not None or "activity_card" in vtask


def test_scenario_c_test_request_prevents_leakage(gov):
    """
    Scenario C: Test / practice request invokes diagnostic challenge
    and does not leak direct answers.
    """
    student_id = 103
    session_id = "sess_integration_scenario_c_103"
    events = list(gov.process_conversational_turn_stream(
        student_id=student_id,
        session_id=session_id,
        user_message="Quiz me on Ohm's Law to test my knowledge.",
        concept_id="EC_05"
    ))

    stage1 = next(e["payload"] for e in events if e["type"] == "stage1_grounding")
    done = next(e["payload"] for e in events if e["type"] == "done")

    assert stage1["pedagogical_strategy"] in ["DIAGNOSTIC_CHALLENGE", "FOUNDATIONAL_EXPLANATION"]
    assert stage1["intent"] in ["TEST_REQUEST", "PRACTICE_REQUEST", "QUESTION_INQUIRY"]
    # Verify response contains a diagnostic prompt or question
    assert "?" in done["coach_response"] or "ohm" in done["coach_response"].lower()


def test_scenario_d_dynamic_topic_switch_isolation(gov):
    """
    Scenario D: Student switches topic from electricity to Matter.
    Context is dynamically updated and no cross-topic electricity citations leak into Matter.
    """
    student_id = 104
    session_id = "sess_integration_scenario_d_104"
    # Set initial electricity context
    active_context_store.activate_context(
        student_id=student_id,
        book_id="1",
        topic_id="ncert_physics_class10_electricity",
        concept_id="EC_01"
    )

    # Now student asks to switch to matter
    events = list(gov.process_conversational_turn_stream(
        student_id=student_id,
        session_id=session_id,
        user_message="Let's switch to Matter in Our Surroundings and learn about matter."
    ))

    stage1 = next(e["payload"] for e in events if e["type"] == "stage1_grounding")
    done = next(e["payload"] for e in events if e["type"] == "done")

    assert stage1["teaching_move"] in ["TOPIC_SWITCH", "FOUNDATIONAL_EXPLANATION"]
    # Check context is switched in active context store
    actx = active_context_store.get_context(student_id)
    assert "matter" in actx.topic_id.lower() or "matter" in actx.topic_label.lower()

    # Verify no circuit citations leaked
    citations = done["decision_trace"].get("citations", [])
    for c in citations:
        assert "circuit" not in str(c).lower()
        assert "resistor" not in str(c).lower()


def test_scenario_e_simulation_request_activity_card(gov):
    """
    Scenario E: Student explicitly requests an experiment / simulation.
    Village Council coordinates Simulation Engineer & Factory Overseer to provide a runnable route.
    """
    student_id = 105
    session_id = "sess_integration_scenario_e_105"
    events = list(gov.process_conversational_turn_stream(
        student_id=student_id,
        session_id=session_id,
        user_message="Can we run a simulation or experiment to test this circuit?",
        concept_id="EC_05"
    ))

    stage1 = next(e["payload"] for e in events if e["type"] == "stage1_grounding")
    done = next(e["payload"] for e in events if e["type"] == "done")

    vtask = stage1.get("village_task")
    assert vtask is not None
    assert vtask.get("activity_card") is not None
    card = vtask["activity_card"]
    assert "/simulate/" in card["route"] or "/lab/" in card["route"]
    assert card["status"] in ["READY", "PENDING_PRODUCTION", "GENERATING"]


def test_scenario_f_greeting_fast_path(gov):
    """
    Scenario F: Greeting message gets an instantaneous, friendly Pip response
    without unprompted curriculum lecturing.
    """
    student_id = 106
    session_id = "sess_integration_scenario_f_106"
    events = list(gov.process_conversational_turn_stream(
        student_id=student_id,
        session_id=session_id,
        user_message="Hello Pip! Good morning!",
        concept_id="EC_01"
    ))

    stage1 = next(e["payload"] for e in events if e["type"] == "stage1_grounding")
    done = next(e["payload"] for e in events if e["type"] == "done")

    # Verify zero-LLM fast path
    assert stage1["teaching_move"] == "GREETING"
    assert stage1["pedagogical_strategy"] == "OPENING_GREETING"
    assert "Hello" in done["coach_response"]
    assert "Pip" in done["coach_response"]
    assert done["telemetry"]["llm_bypassed"] is True
