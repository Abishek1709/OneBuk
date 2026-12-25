"""
Unit and Integration Tests for Unified Intent Understanding Engine (Requirement 3.1)
====================================================================================
Tests:
- All 21 canonical intent categories
- Combined & ambiguous intentions
- Multi-domain concept recognition (Physics, Chemistry, Math, History, Biology)
- Misconception detection
- Topic switch and Book switch target extraction
- Legacy enum compatibility
"""

import pytest
from backend.core.intent_classifier import (
    ConversationalIntentClassifier, IntentType, IntentResult
)


@pytest.fixture
def classifier():
    return ConversationalIntentClassifier()


def test_greeting_intent(classifier):
    for phrase in ["Hi Pip", "Hello Pip!", "Good morning", "Hey there!"]:
        res = classifier.classify(phrase)
        assert res.canonical_intent == IntentType.GREETING
        assert res.intent in [IntentType.GREETING, IntentType.OFF_TOPIC]


def test_curriculum_overview_intent(classifier):
    for phrase in [
        "What should I learn in this chapter?",
        "Can you show me the chapter roadmap?",
        "What is the curriculum for electricity?",
        "What are the learning objectives of this chapter?"
    ]:
        res = classifier.classify(phrase)
        assert res.canonical_intent == IntentType.CURRICULUM_OVERVIEW


def test_concept_explanation_intent(classifier):
    res = classifier.classify("Explain magnetic field to me")
    assert res.canonical_intent == IntentType.CONCEPT_EXPLANATION

    res2 = classifier.classify("How does electric current flow through a conductor?")
    assert res2.canonical_intent == IntentType.CONCEPT_EXPLANATION
    assert res2.detected_concept_id == "EC_02"


def test_deep_explanation_intent(classifier):
    for phrase in [
        "Explain it from the fundamentals please",
        "Can you do a deep dive into Ohm's law from first principles?",
        "I need a comprehensive and rigorous breakdown of this concept"
    ]:
        res = classifier.classify(phrase)
        assert res.canonical_intent == IntentType.DEEP_EXPLANATION


def test_concept_clarification_intent(classifier):
    res = classifier.classify("What does magnetic flux mean?")
    assert res.canonical_intent == IntentType.CONCEPT_CLARIFICATION

    res2 = classifier.classify("What is the difference between series and parallel circuits?")
    assert res2.canonical_intent == IntentType.CONCEPT_CLARIFICATION


def test_confusion_intent(classifier):
    res = classifier.classify("I don't understand this at all, it's very confusing")
    assert res.canonical_intent == IntentType.CONFUSION


def test_misconception_intent(classifier):
    res = classifier.classify("I think current gets consumed after passing through a resistor")
    assert res.canonical_intent == IntentType.MISCONCEPTION
    assert res.detected_concept_id == "EC_02"
    assert "MISC_ELEC_CURRENT_CONSUMPTION" in res.detected_keywords


def test_example_request_intent(classifier):
    for phrase in [
        "Give me a real-world example of resistance",
        "Can you give me a daily life analogy for voltage?"
    ]:
        res = classifier.classify(phrase)
        assert res.canonical_intent == IntentType.EXAMPLE_REQUEST


def test_numerical_problem_intent(classifier):
    res = classifier.classify("Solve this numerical problem: if V=12V and R=4 ohms, find current")
    assert res.canonical_intent == IntentType.NUMERICAL_PROBLEM
    assert res.detected_concept_id in ["EC_02", "EC_05"]


def test_problem_guidance_intent(classifier):
    res = classifier.classify("Help me solve this without giving the answer, guide me step by step")
    assert res.canonical_intent == IntentType.PROBLEM_GUIDANCE


def test_practice_request_intent(classifier):
    res = classifier.classify("Give me some practice questions on series circuits")
    assert res.canonical_intent == IntentType.PRACTICE_REQUEST
    assert res.detected_concept_id == "EC_06"


def test_test_request_intent(classifier):
    for phrase in ["Test me on this topic", "Quiz me on Ohm's law", "Assess my understanding"]:
        res = classifier.classify(phrase)
        assert res.canonical_intent == IntentType.TEST_REQUEST


def test_activity_request_intent(classifier):
    res = classifier.classify("Let me try an experiment with switches and bulbs")
    assert res.canonical_intent == IntentType.ACTIVITY_REQUEST


def test_simulation_request_intent(classifier):
    res = classifier.classify("Show me a simulation of a parallel circuit")
    assert res.canonical_intent == IntentType.SIMULATION_REQUEST
    assert res.detected_concept_id == "EC_07"


def test_revision_request_intent(classifier):
    res = classifier.classify("Revise what I learned yesterday about electric charge")
    assert res.canonical_intent == IntentType.REVISION_REQUEST
    assert res.detected_concept_id == "EC_01"


def test_progress_request_intent(classifier):
    res = classifier.classify("What have I understood so far? Show me my brain map progress")
    assert res.canonical_intent == IntentType.PROGRESS_REQUEST


def test_topic_switch_intent(classifier):
    res = classifier.classify("Let's learn Magnetism instead")
    assert res.canonical_intent == IntentType.TOPIC_SWITCH
    assert "magnetism" in (res.switch_target or "").lower()


def test_book_switch_intent(classifier):
    res = classifier.classify("Open my Mathematics book please")
    assert res.canonical_intent == IntentType.BOOK_SWITCH
    assert "mathematics" in (res.switch_target or "").lower()


def test_context_continuation_intent(classifier):
    res = classifier.classify("Continue from where we stopped, what is the next concept?")
    assert res.canonical_intent == IntentType.CONTEXT_CONTINUATION


def test_feedback_intent(classifier):
    res = classifier.classify("This explanation is confusing, you're repeating yourself")
    assert res.canonical_intent == IntentType.FEEDBACK


def test_general_question_intent(classifier):
    res = classifier.classify("Who won the cricket match yesterday?")
    assert res.canonical_intent == IntentType.GENERAL_QUESTION


def test_combined_intention(classifier):
    res = classifier.classify("I understand the theory, but I cannot solve numerical problems.")
    assert res.is_combined is True
    assert res.canonical_intent == IntentType.PROBLEM_GUIDANCE
    assert res.secondary_intent == IntentType.NUMERICAL_PROBLEM


def test_multidomain_concepts(classifier):
    # Mathematics
    res_math = classifier.classify("What is the midpoint theorem in a quadrilateral?")
    assert res_math.detected_concept_id in ["QUAD_01", "QUAD_05"]

    # Chemistry
    res_chem = classifier.classify("Explain latent heat of fusion during state change of matter")
    assert res_chem.detected_concept_id in ["MATT_01", "MATT_04"]

    # History
    res_hist = classifier.classify("Why did the third estate storm the Bastille in the French Revolution?")
    assert res_hist.detected_concept_id in ["FR_01", "FR_02"]
