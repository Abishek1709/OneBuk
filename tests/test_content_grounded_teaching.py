"""
OneBuk / IAECLS — Test Content-Grounded Teaching and Conversation Progression
=============================================================================
Validates:
1. Retrieval relevance for activities, diffusion, and textbook problem solving.
2. Accurate page citations and source provenance.
3. Concept progression ("next" advances concept exactly once).
4. "Okay" does not trigger repetitive loops.
5. "Explain again" preserves current concept.
6. Genuine textbook activities with complete 7-part structure.
7. Persistent tutoring state tracking across multiple turns.
"""

import pytest
from pathlib import Path

from backend.core.curriculum_service import curriculum_service
from backend.core.book_retriever import BookDatabaseRetriever
from backend.core.conversational_intelligence import conversational_engine, ConversationalGoal
from backend.core.governor import Governor
from backend.core.coach_service import CoachService, PedagogicalDirective


@pytest.fixture
def retriever():
    return BookDatabaseRetriever(book_id="39", topic_id="matter")


@pytest.fixture
def governor():
    return Governor()


def test_01_retrieval_activity(retriever):
    """Verifies 'explain an activity' retrieves genuine textbook Activity 1.1."""
    chunks = retriever.retrieve("explain an activity", active_concept_id="MATT_01")
    assert len(chunks) > 0
    act_chunk = chunks[0]
    assert "Activity 1.1" in act_chunk.title or "Activity 1.1" in act_chunk.text
    assert act_chunk.page == 1
    assert "100 mL" in act_chunk.text or "beaker" in act_chunk.text
    assert "salt or sugar" in act_chunk.text
    assert "Activity 1.1" in act_chunk.citation


def test_02_retrieval_diffusion(retriever):
    """Verifies 'what is diffusion?' retrieves Section 1.2.2 with kinetic energy and temperature."""
    chunks = retriever.retrieve("what is diffusion?", active_concept_id="MATT_04")
    assert len(chunks) > 0
    chunk = chunks[0]
    assert "diffusion" in chunk.text.lower()
    assert chunk.page == 2
    assert "kinetic energy" in chunk.text.lower() or "temperature" in chunk.text.lower()
    assert "p. 2" in chunk.citation


def test_03_retrieval_question_solving(retriever):
    """Verifies 'solve question 3' resolves Question 3 from active section context."""
    chunks = retriever.retrieve("solve question 3", active_concept_id="MATT_03")
    assert len(chunks) > 0
    q_chunk = chunks[0]
    assert "Question 3" in q_chunk.title or "Question 3" in q_chunk.text
    assert "diver" in q_chunk.text.lower()
    assert "spaces between them" in q_chunk.text.lower()
    assert q_chunk.page == 3


def test_04_concept_progression_next(governor):
    """Verifies 'next' advances concept from MATT_01 to MATT_02 and updates state."""
    session_id = "sess_prog_test_1"
    student_id = 99

    # Initialize state at MATT_01
    curriculum_service.update_tutoring_state(student_id, session_id, {
        "current_concept_id": "MATT_01",
        "teaching_stage": "EXPLAIN",
        "completed_concepts": []
    })

    # Execute 'next' turn
    events = list(governor.process_conversational_turn_stream(
        student_id=student_id,
        user_message="next",
        session_id=session_id,
        concept_id="MATT_01",
        topic_id="matter",
        book_id="39"
    ))

    stage1 = next(e["payload"] for e in events if e["type"] == "stage1_grounding")
    assert stage1["conversational_goal"] == "NEXT"
    assert stage1["teaching_move"] == "FOUNDATIONAL_EXPLANATION"
    assert stage1["concept_id"] == "MATT_02"

    # Verify tutoring state persisted MATT_02
    state = curriculum_service.get_tutoring_state(student_id, session_id)
    assert state["current_concept_id"] == "MATT_02"
    assert "MATT_01" in state["completed_concepts"]


def test_05_concept_repeat_not_advancing(governor):
    """Verifies 'explain again' preserves the current concept without advancing."""
    session_id = "sess_prog_test_2"
    student_id = 99

    curriculum_service.update_tutoring_state(student_id, session_id, {
        "current_concept_id": "MATT_02",
        "teaching_stage": "EXPLAIN",
        "completed_concepts": ["MATT_01"]
    })

    events = list(governor.process_conversational_turn_stream(
        student_id=student_id,
        user_message="explain again please",
        session_id=session_id,
        concept_id="MATT_02",
        topic_id="matter",
        book_id="39"
    ))

    stage1 = next(e["payload"] for e in events if e["type"] == "stage1_grounding")
    assert stage1["conversational_goal"] == "REPEAT"
    assert stage1["concept_id"] == "MATT_02"

    # Concept must NOT advance
    state = curriculum_service.get_tutoring_state(student_id, session_id)
    assert state["current_concept_id"] == "MATT_02"


def test_06_affirmation_okay_no_loop(governor):
    """Verifies 'okay' yields CHECK_UNDERSTANDING and does not trigger repetitive loops."""
    session_id = "sess_prog_test_3"
    student_id = 99

    events = list(governor.process_conversational_turn_stream(
        student_id=student_id,
        user_message="okay",
        session_id=session_id,
        concept_id="MATT_01",
        topic_id="matter",
        book_id="39"
    ))

    stage1 = next(e["payload"] for e in events if e["type"] == "stage1_grounding")
    assert stage1["conversational_goal"] == "AFFIRMATION_OKAY"
    assert stage1["teaching_move"] == "CHECK_UNDERSTANDING"


def test_07_structured_activity_fidelity():
    """Verifies that all 14 curriculum activities have complete 7-part structure and authentic materials."""
    acts = [curriculum_service.get_activity(f"1.{i}") for i in range(1, 15)]
    for i, act in enumerate(acts, start=1):
        assert act is not None, f"Activity 1.{i} missing"
        assert len(act.steps) >= 2
        assert len(act.materials) >= 1
        assert len(act.observations) > 10
        assert len(act.scientific_explanation) > 10
        assert len(act.conclusion) > 10
        assert len(act.understanding_check) > 10
        formatted = act.format_structured_explanation()
        assert "Title & Purpose" in formatted
        assert "Materials Needed" in formatted
        assert "Steps to Perform" in formatted
        assert "What to Observe" in formatted
        assert "Scientific Explanation" in formatted
        assert "Conclusion" in formatted
        assert "Understanding Check" in formatted


def test_08_tutoring_state_persistence():
    """Verifies that tutoring state persists across turns and can transition through stages."""
    session_id = "sess_state_test_1"
    student_id = 88

    curriculum_service.update_tutoring_state(student_id, session_id, {
        "current_concept_id": "MATT_01",
        "teaching_stage": "INTRODUCE",
        "completed_concepts": []
    })

    s1 = curriculum_service.get_tutoring_state(student_id, session_id)
    assert s1["current_concept_id"] == "MATT_01"
    assert s1["teaching_stage"] == "INTRODUCE"

    curriculum_service.update_tutoring_state(student_id, session_id, {
        "current_concept_id": "MATT_02",
        "teaching_stage": "EXPLAIN",
        "completed_concepts": ["MATT_01"]
    })

    s2 = curriculum_service.get_tutoring_state(student_id, session_id)
    assert s2["current_concept_id"] == "MATT_02"
    assert s2["teaching_stage"] == "EXPLAIN"
    assert "MATT_01" in s2["completed_concepts"]
