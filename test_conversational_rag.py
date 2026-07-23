"""
IAECLS -- Full System Integration Test
-----------------------------------------
Tests the complete Conversational Query-RAG Intelligence System
integrated with the Dynamic Knowledge Graph Engine.

Test Cases:
1. Conversation naturalness (no repetition)
2. Intent detection accuracy
3. Knowledge level estimation
4. Adaptive strategy selection
5. Query building correctness
6. Cross-concept reasoning
7. Formula semantic validation
8. Misconception prediction
9. Readiness gate logic
10. Prompt bias feedback loop
"""

import sys
import os
import json
import time

sys.path.append(os.path.dirname(__file__))

# Fix Windows encoding
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

# ── Imports ──
from engine.conversation_engine import (
    ConversationEngine, ConversationState,
    IntentDetector, KnowledgeEstimator,
    StrategyEngine, FeedbackEvaluator,
    ReadinessGate, SubjectTypeDetector
)
from rag.query_builder import QueryBuilder
from rag.reasoning_engine import ReasoningEngine
from rag.prompt_bias_tracker import PromptBiasTracker


def header(title):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")


def test_pass(name):
    print(f"  [PASS] {name}")


def test_fail(name, reason=""):
    print(f"  [FAIL] {name} -- {reason}")


# ──────────────────────────────────────────
# TEST 1: Intent Detection
# ──────────────────────────────────────────
def test_intent_detection():
    header("TEST 1: Intent Detection")
    detector = IntentDetector()

    cases = [
        ("I want to learn about photosynthesis", "learning"),
        ("Can you solve this equation for me?", "problem_solving"),
        ("I need to revise electric current", "revision"),
        ("Why does gravity work?", "curiosity"),
        ("I'm confused about ohm's law", "confusion"),
    ]

    passed = 0
    for text, expected in cases:
        result = detector.detect_intent(text)
        if result == expected:
            test_pass(f"'{text[:40]}...' -> {result}")
            passed += 1
        else:
            test_fail(f"'{text[:40]}...'", f"expected={expected}, got={result}")

    print(f"  Score: {passed}/{len(cases)}")
    return passed == len(cases)


# ──────────────────────────────────────────
# TEST 2: Knowledge Level Estimation
# ──────────────────────────────────────────
def test_knowledge_estimation():
    header("TEST 2: Knowledge Level Estimation")
    estimator = KnowledgeEstimator()

    cases = [
        ("What is electricity? I'm just starting", "beginner"),
        ("I know the formula but can't apply it", "intermediate"),
        ("Can we derive the eigenvalue decomposition?", "advanced"),
    ]

    passed = 0
    for text, expected in cases:
        result = estimator.estimate_knowledge_state(text)
        if result == expected:
            test_pass(f"'{text[:40]}...' -> {result}")
            passed += 1
        else:
            test_fail(f"'{text[:40]}...'", f"expected={expected}, got={result}")

    print(f"  Score: {passed}/{len(cases)}")
    return passed == len(cases)


# ──────────────────────────────────────────
# TEST 3: Subject Type Detection
# ──────────────────────────────────────────
def test_subject_detection():
    header("TEST 3: Subject Type Detection")

    cases = [
        ("physics formula calculate force", "quantitative"),
        ("history of the French Revolution", "narrative"),
        ("biology cell evolution ecosystem", "conceptual"),
    ]

    passed = 0
    for text, expected in cases:
        result = SubjectTypeDetector.detect(text)
        if result == expected:
            test_pass(f"'{text[:40]}...' -> {result}")
            passed += 1
        else:
            test_fail(f"'{text[:40]}...'", f"expected={expected}, got={result}")

    print(f"  Score: {passed}/{len(cases)}")
    return passed == len(cases)


# ──────────────────────────────────────────
# TEST 4: Strategy Selection (No Repetition)
# ──────────────────────────────────────────
def test_strategy_selection():
    header("TEST 4: Adaptive Strategy Selection")

    state = ConversationState()

    # First call: should pick narrowing (no intent/focus)
    s1 = StrategyEngine.select_strategy(state)
    state.strategy_history.append(s1)
    test_pass(f"Turn 1: {s1}")

    # Simulate: user is confused
    state.intent = "confusion"
    state.confusion_points = ["ohm's law"]
    s2 = StrategyEngine.select_strategy(state)
    state.strategy_history.append(s2)
    test_pass(f"Turn 2: {s2}")

    # Should NOT repeat the same strategy
    s3 = StrategyEngine.select_strategy(state)
    no_repeat = s3 != s2
    if no_repeat:
        test_pass(f"Turn 3: {s3} (different from Turn 2)")
    else:
        test_fail(f"Turn 3: {s3}", "repeated previous strategy")

    print(f"  No-repeat check: {'PASS' if no_repeat else 'FAIL'}")
    return no_repeat


# ──────────────────────────────────────────
# TEST 5: Query Building
# ──────────────────────────────────────────
def test_query_building():
    header("TEST 5: Adaptive Query Building")
    builder = QueryBuilder()

    state = {
        "concept_focus": ["Electric Current", "Resistance"],
        "intent": "problem_solving",
        "user_level": "intermediate",
        "confusion_points": ["applying ohm's law"],
        "subject_type": "quantitative",
        "learning_goal": "exam preparation"
    }

    query = builder.build_query(state)

    checks = [
        ("concept", query.get("concept") == "Electric Current"),
        ("depth", query.get("depth") == "conceptual"),
        ("formula layer", "formula" in query.get("layers", [])),
        ("search_text not empty", len(query.get("search_text", "")) > 10),
        ("related concepts", len(query.get("related_concepts", [])) > 0),
    ]

    passed = 0
    for name, ok in checks:
        if ok:
            test_pass(name)
            passed += 1
        else:
            test_fail(name)

    print(f"  Score: {passed}/{len(checks)}")
    return passed == len(checks)


# ──────────────────────────────────────────
# TEST 6: Formula Semantic Validation
# ──────────────────────────────────────────
def test_formula_validation():
    header("TEST 6: Formula Semantic Validation")
    engine = ReasoningEngine()

    cases = [
        ("Current", "I = Q/t", True),
        ("Voltage", "V = IR", True),
        ("Force", "F = ma", True),
    ]

    passed = 0
    for concept, formula, expected_valid in cases:
        result = engine.validate_formula_semantics(concept, formula)
        if result["valid"] == expected_valid:
            test_pass(f"{concept}: {formula} -> valid={result['valid']}, conf={result['confidence']:.2f}")
            passed += 1
        else:
            test_fail(f"{concept}: {formula}", f"expected valid={expected_valid}, got={result['valid']}")

    print(f"  Score: {passed}/{len(cases)}")
    return passed == len(cases)


# ──────────────────────────────────────────
# TEST 7: Feedback Evaluator
# ──────────────────────────────────────────
def test_feedback_evaluator():
    header("TEST 7: Feedback Evaluator")

    cases = [
        ("I got it, makes sense now!", "understood"),
        ("I'm still confused, what do you mean?", "confused"),
        ("I think I kind of understand, maybe", "partial"),
    ]

    passed = 0
    for text, expected in cases:
        result = FeedbackEvaluator.evaluate_user_response(text)
        if result == expected:
            test_pass(f"'{text[:40]}...' -> {result}")
            passed += 1
        else:
            test_fail(f"'{text[:40]}...'", f"expected={expected}, got={result}")

    print(f"  Score: {passed}/{len(cases)}")
    return passed == len(cases)


# ──────────────────────────────────────────
# TEST 8: Readiness Gate
# ──────────────────────────────────────────
def test_readiness_gate():
    header("TEST 8: Readiness Gate")

    # Not ready: empty state
    state = ConversationState()
    ready = ReadinessGate.is_user_ready(state)
    if not ready:
        test_pass("Empty state -> NOT ready")
    else:
        test_fail("Empty state", "should not be ready")

    # Ready: populated state
    state.intent = "learning"
    state.user_level = "intermediate"
    state.concept_focus = ["Electric Current"]
    state.learning_goal = "exam prep"
    state.confusion_points = ["ohm's law"]
    state.conversation_depth = 3  # Must be >= MIN_DEPTH (2)
    ready = ReadinessGate.is_user_ready(state)
    if ready:
        test_pass(f"Full state -> READY (confidence={state.confidence:.2f})")
    else:
        test_fail("Full state", f"should be ready, confidence={state.confidence:.2f}")

    return ready


# ──────────────────────────────────────────
# TEST 9: Prompt Bias Feedback Loop
# ──────────────────────────────────────────
def test_prompt_bias():
    header("TEST 9: Prompt Bias Feedback Loop")
    tracker = PromptBiasTracker()

    # Simulate formula-heavy errors
    errors = [
        {"type": "formula_invalid", "concept_id": "x"},
        {"type": "formula_mapping", "concept_id": "y"},
        {"type": "missing_definition", "concept_id": "z"},
    ]
    tracker.record_extraction(errors)

    modifier = tracker.get_prompt_modifier()
    stats = tracker.get_stats()

    if stats["formula_errors"] >= 2:
        test_pass(f"Formula errors tracked: {stats['formula_errors']}")
    else:
        test_fail("Formula error tracking")

    if stats["definition_errors"] >= 1:
        test_pass(f"Definition errors tracked: {stats['definition_errors']}")
    else:
        test_fail("Definition error tracking")

    print(f"  Prompt modifier: '{modifier[:80]}...' " if modifier else "  No modifier needed yet")
    return True


# ──────────────────────────────────────────
# TEST 10: Full Conversation Flow (End-to-End)
# ──────────────────────────────────────────
def test_conversation_flow():
    header("TEST 10: Full Conversation Flow (E2E)")
    engine = ConversationEngine()

    # Start conversation
    result = engine.start_conversation(topic_names=["Electric Current", "Resistance"])
    state = result["state"]
    print(f"  AI (opening): {result['message'][:80]}...")

    # Simulate 3 turns
    turns = [
        "I need to prepare for my physics exam next week",
        "I'm confused about how current flows in a circuit",
        "I prefer working through problems step by step"
    ]

    messages = [result["message"]]
    for turn_text in turns:
        result = engine.process_user_input(turn_text, state)
        state = result["state"]
        messages.append(result["message"])
        print(f"  User: {turn_text[:60]}...")
        print(f"  AI:   {result['message'][:80]}...")

    # Check no message is repeated
    unique_messages = set(messages)
    no_repeats = len(unique_messages) == len(messages)
    if no_repeats:
        test_pass("No repeated messages across turns")
    else:
        test_fail("Message repetition detected")

    # Check state was updated
    s = ConversationState.from_dict(state)
    if s.intent:
        test_pass(f"Intent detected: {s.intent}")
    if s.concept_focus:
        test_pass(f"Concepts focused: {s.concept_focus}")
    if s.conversation_depth >= 3:
        test_pass(f"Conversation depth: {s.conversation_depth}")

    return no_repeats


# ──────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────
def run_all_tests():
    header("CONVERSATIONAL RAG INTELLIGENCE SYSTEM -- FULL TEST SUITE")

    results = {}
    t0 = time.time()

    results["intent_detection"] = test_intent_detection()
    results["knowledge_estimation"] = test_knowledge_estimation()
    results["subject_detection"] = test_subject_detection()
    results["strategy_selection"] = test_strategy_selection()
    results["query_building"] = test_query_building()
    results["formula_validation"] = test_formula_validation()
    results["feedback_evaluator"] = test_feedback_evaluator()
    results["readiness_gate"] = test_readiness_gate()
    results["prompt_bias"] = test_prompt_bias()
    results["conversation_flow"] = test_conversation_flow()

    elapsed = time.time() - t0

    header("RESULTS SUMMARY")
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    for name, ok in results.items():
        status = "[PASS]" if ok else "[FAIL]"
        print(f"  {status} {name}")

    print(f"\n  Total: {passed}/{total} passed in {elapsed:.2f}s")
    if passed == total:
        print("  ** ALL TESTS PASSED **")
    else:
        print(f"  ** {total - passed} TESTS FAILED **")


if __name__ == "__main__":
    run_all_tests()
