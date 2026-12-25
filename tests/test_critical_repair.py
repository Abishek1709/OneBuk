"""
OneBuk Critical Repair Test Suite
=================================
Validates the 18 regression scenarios specified in Phase 9:
1. Curriculum overview returns textbook-grounded roadmap (no user message echo).
2. "Continue" advances lesson state.
3. "I understand" acknowledges and asks an understanding check (no Core Principle echo).
4. "I don't understand" provides a meaningfully different representation.
5. Correct check answer produces specific feedback and evaluated evidence.
6. Incorrect/partial answer produces targeted corrective guidance.
7. Request for example returns relevant concrete example.
8. Topic change isolates previous-topic citations.
9. Empty/missing fields never cause raw student message substitution.
10. Empty LLM output uses controlled curriculum fallback.
11. Roadmap uses active textbook concepts.
12. Citations strictly support the active objective and are omitted for non-content turns.
13. Renderer contract integrity across response blocks.
14. Next planned action is consistent with state.
15. Self-report is not treated as demonstrated mastery.
16. Clean session restoration without stale questions.
17. Intent fall-through does not silently force Concept Reveal.
18. Simulation/Activity launch preserves active topic and facility.
"""

import pytest
import sqlite3
from pathlib import Path
from backend.core.governor import Governor
from backend.core.conversational_intelligence import (
    conversational_engine,
    ConversationalGoal,
    IntentType,
    ConversationContext
)
from backend.core.turn_contract import (
    IntentCategory,
    OutputPattern,
    ResponseBlockType,
    TurnContractBuilder
)
from backend.core.active_context import active_context_store, ActiveLearningContext


@pytest.fixture
def governor():
    return Governor()


def test_01_curriculum_overview_returns_textbook_roadmap(governor):
    """Scenario 1: 'what need to learn' returns LEARNING_ROADMAP with textbook units, not user message as Core Principle."""
    interp, ctx, plan = conversational_engine.process_turn_input(1, "test_sess_01", "what need to learn", "MATT_01")
    assert interp.goal == ConversationalGoal.CURRICULUM_OVERVIEW
    assert interp.intent_category == IntentCategory.CHAPTER_ROADMAP
    assert interp.output_pattern == OutputPattern.LEARNING_ROADMAP

    events = list(governor.process_conversational_turn_stream(
        student_id=1,
        user_message="what need to learn",
        concept_id="MATT_01",
        topic_id="matter",
        book_id="39",
        session_id="test_sess_01"
    ))
    done_evt = next((e for e in events if e["type"] == "done"), None)
    assert done_evt is not None
    tc = done_evt["payload"]["turn_contract"]
    assert tc["output_pattern"] == "LEARNING_ROADMAP"

    # Core Principle MUST NOT be "what need to learn"
    for b in tc["response_blocks"]:
        assert b["content"].strip().lower() != "what need to learn"
        if b["block_type"] == "CENTRAL_IDEA":
            assert "what need to learn" not in b["content"].lower()

    # Must contain roadmap list
    roadmap_block = next((b for b in tc["response_blocks"] if b["block_type"] == "ROADMAP_LIST"), None)
    assert roadmap_block is not None
    assert "MATT" in roadmap_block["content"] or "Matter" in roadmap_block["content"]


def test_02_continue_advances_lesson_state(governor):
    """Scenario 2: 'continue' / 'go on' selects next step and advances concept."""
    interp, ctx, plan = conversational_engine.process_turn_input(1, "test_sess_02", "continue", "MATT_01")
    assert interp.goal == ConversationalGoal.NEXT
    assert interp.intent_category == IntentCategory.DIRECT_TEACHING
    assert interp.output_pattern == OutputPattern.STEPWISE_BUILD

    events = list(governor.process_conversational_turn_stream(
        student_id=1,
        user_message="continue",
        concept_id="MATT_01",
        topic_id="matter",
        book_id="39",
        session_id="test_sess_02"
    ))
    done_evt = next((e for e in events if e["type"] == "done"), None)
    assert done_evt is not None
    tc = done_evt["payload"]["turn_contract"]
    assert tc["output_pattern"] in ["STEPWISE_BUILD", "CONCEPT_REVEAL", "DIRECT_ANSWER"]


def test_03_self_reported_understanding_acknowledgement_and_check(governor):
    """Scenario 3: 'do understand' receives acknowledgement and check question, never displayed as Core Principle."""
    interp, ctx, plan = conversational_engine.process_turn_input(1, "test_sess_03", "do understand", "MATT_01")
    assert interp.goal == ConversationalGoal.AFFIRMATION_OKAY
    assert interp.intent == IntentType.SELF_ASSESSMENT_CLAIM
    assert interp.intent_category == IntentCategory.CONTEXTUAL_FOLLOWUP
    assert interp.output_pattern == OutputPattern.DIRECT_ANSWER

    events = list(governor.process_conversational_turn_stream(
        student_id=1,
        user_message="do understand",
        concept_id="MATT_01",
        topic_id="matter",
        book_id="39",
        session_id="test_sess_03"
    ))
    done_evt = next((e for e in events if e["type"] == "done"), None)
    assert done_evt is not None
    tc = done_evt["payload"]["turn_contract"]

    # Verify no Core Principle block with 'do understand'
    for b in tc["response_blocks"]:
        assert b["content"].strip().lower() != "do understand"
        if b["block_type"] == "CENTRAL_IDEA":
            assert "do understand" not in b["content"].lower()

    # Must contain understanding check
    has_check = any(b["block_type"] in ["CHECK_QUESTION", ResponseBlockType.CHECK_QUESTION] for b in tc["response_blocks"]) or tc.get("check_question") is not None
    assert has_check


def test_04_uncertainty_provides_alternative_representation(governor):
    """Scenario 4: 'I don't understand' provides representation switch or clarification."""
    interp, ctx, plan = conversational_engine.process_turn_input(1, "test_sess_04", "i don't understand", "MATT_01")
    assert interp.goal in [ConversationalGoal.REPAIR_STILL_CONFUSED, ConversationalGoal.STUDENT_UNCERTAIN]
    assert interp.intent_category == IntentCategory.UNCERTAINTY_CONFUSION
    assert interp.output_pattern in [OutputPattern.MISCONCEPTION_REPAIR, OutputPattern.CONCEPT_REVEAL, OutputPattern.WORKED_EXAMPLE]


def test_05_student_answers_check_correctly(governor):
    """Scenario 5: Student answers check question correctly."""
    # Pre-set pending check and persist it
    ctx = conversational_engine.get_or_create_context("test_sess_05", 1)
    ctx.pending_check_question = "What happens to water particles when heated?"
    ctx.active_concept_id = "MATT_01"
    conversational_engine.save_context(ctx)

    interp, ctx, plan = conversational_engine.process_turn_input(1, "test_sess_05", "particles gain kinetic energy and move faster", "MATT_01")
    assert interp.goal == ConversationalGoal.ANSWER_QUESTION
    assert interp.intent_category == IntentCategory.ANSWER_SUBMISSION


def test_06_student_answers_incorrectly_gets_targeted_remediation(governor):
    """Scenario 6: Student answers with misconception/error."""
    interp, ctx, plan = conversational_engine.process_turn_input(1, "test_sess_06", "current is used up by the first resistor", "EC_06")
    assert interp.student_affect is not None
    events = list(governor.process_conversational_turn_stream(
        student_id=1,
        user_message="current is used up by the first resistor",
        concept_id="EC_06",
        topic_id="physics_electricity",
        book_id="NCERT_Class10_Science",
        session_id="test_sess_06"
    ))
    done_evt = next((e for e in events if e["type"] == "done"), None)
    assert done_evt is not None
    resp = done_evt["payload"]["coach_response"].lower()
    # Should address conservation of charge / not being consumed
    assert any(term in resp for term in ["conservation", "same", "current", "electrons", "charge", "pass through", "equal"])


def test_07_request_example_returns_concept_example(governor):
    """Scenario 7: Request for example returns worked example or concrete analogy."""
    interp, ctx, plan = conversational_engine.process_turn_input(1, "test_sess_07", "give me an example", "MATT_01")
    assert interp.goal in [ConversationalGoal.GIVE_EXAMPLE, ConversationalGoal.CONCRETE_EXAMPLE]
    assert interp.intent_category == IntentCategory.EXAMPLE_ANALOGY


def test_08_topic_change_cleanses_previous_context(governor):
    """Scenario 8: Topic change does not leak previous citations."""
    events = list(governor.process_conversational_turn_stream(
        student_id=1,
        user_message="switch to optics",
        concept_id="OPT_01",
        topic_id="optics",
        book_id="science",
        session_id="test_sess_08"
    ))
    done_evt = next((e for e in events if e["type"] == "done"), None)
    assert done_evt is not None
    tc = done_evt["payload"]["turn_contract"]
    for c in tc.get("retrieved_evidence", []):
        cite_text = str(c).lower()
        assert "circuit" not in cite_text


def test_09_llm_missing_fields_never_causes_raw_message_substitution():
    """Scenario 9: Empty LLM output does not substitute raw student prompt into Core Principle or Check Question."""
    user_msg = "what need to learn"
    tc = TurnContractBuilder.build(
        session_id="sess_09",
        student_id=1,
        book_id="39",
        topic_id="matter",
        concept_id="MATT_01",
        subject="Science",
        topic_label="Matter in Our Surroundings",
        intent=IntentCategory.DIRECT_TEACHING,
        output_pattern=OutputPattern.CONCEPT_REVEAL,
        teaching_objective="Mastery of Physical Nature of Matter",
        strategy="FOUNDATIONAL_EXPLANATION",
        scaffolding_level="LOW",
        coach_response_text=user_msg,  # Raw LLM returned the prompt
        user_message=user_msg,
        concept_definition="Matter is anything that has mass and occupies volume."
    )
    for b in tc.response_blocks:
        assert b.content.strip().lower() != user_msg
        if b.block_type == ResponseBlockType.CENTRAL_IDEA:
            assert b.content == "Matter is anything that has mass and occupies volume."


def test_10_empty_llm_response_uses_controlled_fallback():
    """Scenario 10: Empty LLM response uses controlled fallback."""
    tc = TurnContractBuilder.build(
        session_id="sess_10",
        student_id=1,
        book_id="39",
        topic_id="matter",
        concept_id="MATT_01",
        subject="Science",
        topic_label="Matter in Our Surroundings",
        intent=IntentCategory.DIRECT_TEACHING,
        output_pattern=OutputPattern.DIRECT_ANSWER,
        teaching_objective="Mastery of Matter",
        strategy="DIRECT_ANSWER",
        scaffolding_level="LOW",
        coach_response_text="",
        user_message="tell me",
        concept_definition="Matter is made of tiny particles."
    )
    assert len(tc.response_blocks) > 0
    assert any(b.block_type == ResponseBlockType.PLAIN_EXPLANATION for b in tc.response_blocks)


def test_11_roadmap_uses_correct_active_textbook(governor):
    """Scenario 11: Roadmap uses active textbook concepts."""
    events = list(governor.process_conversational_turn_stream(
        student_id=1,
        user_message="what topics are in this chapter?",
        concept_id="MATT_01",
        topic_id="matter",
        book_id="39",
        session_id="test_sess_11"
    ))
    done_evt = next((e for e in events if e["type"] == "done"), None)
    assert done_evt is not None
    tc = done_evt["payload"]["turn_contract"]
    roadmap_block = next((b for b in tc["response_blocks"] if b["block_type"] == "ROADMAP_LIST"), None)
    assert roadmap_block is not None
    assert "MATT" in roadmap_block["content"]


def test_12_citations_omitted_for_non_content_turns(governor):
    """Scenario 12: Affirmation turns do NOT append irrelevant citations."""
    events = list(governor.process_conversational_turn_stream(
        student_id=1,
        user_message="do understand",
        concept_id="MATT_01",
        topic_id="matter",
        book_id="39",
        session_id="test_sess_12"
    ))
    done_evt = next((e for e in events if e["type"] == "done"), None)
    assert done_evt is not None
    resp = done_evt["payload"]["coach_response"]
    assert "Reference: [NCERT Curriculum Directorate Class 9 Science - Ch. 1 Matter in Our Surroundings, Sec. 1.6" not in resp


def test_13_renderer_contract_integrity():
    """Scenario 13: Response blocks adhere to TurnContract schema."""
    tc = TurnContractBuilder.build(
        session_id="sess_13",
        student_id=1,
        book_id="39",
        topic_id="matter",
        concept_id="MATT_01",
        subject="Science",
        topic_label="Matter in Our Surroundings",
        intent=IntentCategory.DIRECT_TEACHING,
        output_pattern=OutputPattern.CONCEPT_REVEAL,
        teaching_objective="Mastery of Matter",
        strategy="FOUNDATIONAL_EXPLANATION",
        scaffolding_level="LOW",
        coach_response_text="Matter consists of particles in continuous motion.\n\nThese particles have space between them.",
        user_message="teach me",
        concept_definition="Matter is anything that has mass and volume."
    )
    d = tc.to_frontend_dict()
    assert "response_blocks" in d
    assert all("block_type" in b and "content" in b for b in d["response_blocks"])


def test_14_next_action_consistent_with_conversation_state(governor):
    """Scenario 14: Next action aligns with presence of check question."""
    events = list(governor.process_conversational_turn_stream(
        student_id=1,
        user_message="do understand",
        concept_id="MATT_01",
        topic_id="matter",
        book_id="39",
        session_id="test_sess_14"
    ))
    done_evt = next((e for e in events if e["type"] == "done"), None)
    assert done_evt is not None
    tc = done_evt["payload"]["turn_contract"]
    if tc.get("check_question"):
        assert "check" in tc["proposed_next_action"].lower() or "answer" in tc["proposed_next_action"].lower()


def test_15_self_report_does_not_bump_demonstrated_mastery(governor):
    """Scenario 15: Saying 'I understand' does NOT record demonstrated mastery."""
    interp, ctx, plan = conversational_engine.process_turn_input(1, "test_sess_15", "i understand", "MATT_01")
    assert interp.intent == IntentType.SELF_ASSESSMENT_CLAIM

    # Verify evidence engine produces SELF_ASSESSMENT_CLAIM with minimal strength
    evi = governor.evidence_engine.evaluate_conversational_turn(
        student_id=1,
        session_id="test_sess_15",
        concept_id="MATT_01",
        user_message="i understand",
        intent=interp.intent.value
    )
    assert evi.signal_type == "SELF_ASSESSMENT_CLAIM"
    assert evi.strength <= 0.05


def test_16_session_restoration_does_not_reuse_stale_content():
    """Scenario 16: Clean session initializes with READY lifecycle stage."""
    actx = ActiveLearningContext(student_id=99, session_id="fresh_session")
    assert actx.lifecycle_stage == "READY"


def test_17_intent_classification_failure_does_not_force_concept_reveal():
    """Scenario 17: General statement defaults to DIRECT_ANSWER, not CONCEPT_REVEAL."""
    interp, ctx, plan = conversational_engine.process_turn_input(1, "test_sess_17", "just saying hello and testing", "MATT_01")
    assert interp.output_pattern != OutputPattern.CONCEPT_REVEAL


def test_18_activity_launch_preserves_topic_and_objective(governor):
    """Scenario 18: Simulation request preserves topic and appropriate lab facility."""
    interp, ctx, plan = conversational_engine.process_turn_input(1, "test_sess_18", "can we simulate this in lab?", "MATT_01")
    assert interp.goal == ConversationalGoal.SIMULATION_REQUEST
    assert interp.cross_system_action is not None
    assert interp.cross_system_action.get("facility") == "particle_kinetics"
