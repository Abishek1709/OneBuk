"""
Unit & Integration Tests for OneBuk Conversational Intelligence Engine
======================================================================
Validates:
  1. Anaphoric Reference Resolution ('it', 'this', 'that', 'that formula').
  2. Deep Intent & Goal Interpretation (definitions, causal why, analogies, examples).
  3. Conversation Repair ('That's not what I asked', 'I still don't understand', 'Repeating yourself').
  4. Adaptive Representation Switching (preventing mechanical repetition).
  5. Retrieval Planning & Context-Aware Query Expansion.
  6. Cross-System OS Action Dispatching (Simulation Lab, Arena, Brain Map).
  7. 15-Point Response Validator Invariants.
  8. Closed-Loop Governor integration and authoritative trace emission.
"""

import pytest
from datetime import datetime
from backend.core.conversational_intelligence import (
    conversational_engine,
    ConversationalGoal,
    RepresentationMode,
    ReferenceResolver,
    ConversationalInterpreter,
    RetrievalPlanner,
    RepresentationSwitcher,
    ResponseValidator,
    ConversationContext
)
from backend.core.governor import Governor
from backend.core.coach_service import CoachService


def test_reference_resolver_pronouns():
    """Verify that 'it', 'this', and 'that' bind to active conceptual entities."""
    resolver = ReferenceResolver()
    ctx = ConversationContext(session_id="test_sess_01", student_id=1, active_concept_id="OPT_02")
    ctx.entity_registry["light"] = "light_ray"
    ctx.current_focus_entity = "light_ray"

    # 1. "Why does it bend?" -> binds "it" to light ray at boundary
    resolved, concept, _ = resolver.resolve("Why does it bend?", ctx)
    assert "it" in resolved
    assert "light" in resolved["it"]
    assert concept == "OPT_02"

    # 2. "Is this related to Snell's law?" -> binds "this" to refraction
    resolved2, concept2, _ = resolver.resolve("Is this related to Snell's law?", ctx)
    assert "this" in resolved2 or concept2 == "OPT_02"

    # 3. Electricity domain reference
    ctx_elec = ConversationContext(session_id="test_sess_02", student_id=1, active_concept_id="EC_04")
    ctx_elec.entity_registry["resistance"] = "resistor"
    ctx_elec.current_focus_entity = "resistor"
    resolved3, concept3, _ = resolver.resolve("What happens if we double it?", ctx_elec)
    assert "it" in resolved3
    assert "resistance" in resolved3["it"] or concept3 == "EC_04"


def test_conversational_interpreter_goals():
    """Verify classification of conversational goals across diverse student inquiry modes."""
    interpreter = ConversationalInterpreter()
    ctx = ConversationContext(session_id="test_sess_03", student_id=1, active_concept_id="OPT_02")

    # A. Definition
    t1 = interpreter.interpret("What is refraction?", ctx)
    assert t1.goal == ConversationalGoal.DEFINITION
    assert t1.question_type == "definition"
    assert t1.response_mode == RepresentationMode.TECHNICAL_DEFINITION

    # B. Causal Why
    t2 = interpreter.interpret("Why does the light bend?", ctx)
    assert t2.goal == ConversationalGoal.CAUSAL_EXPLANATION
    assert t2.question_type == "why"

    # C. Concrete Example
    t3 = interpreter.interpret("Can you give me a real world example of this?", ctx)
    assert t3.goal == ConversationalGoal.CONCRETE_EXAMPLE
    assert t3.question_type == "example"
    assert t3.response_mode == RepresentationMode.CONCRETE_EXAMPLE

    # D. Analogy Request
    t4 = interpreter.interpret("Give me an analogy to picture this better.", ctx)
    assert t4.goal == ConversationalGoal.ANALOGY_REQUEST
    assert t4.response_mode == RepresentationMode.PHYSICAL_ANALOGY

    # E. Formula inquiry
    t5 = interpreter.interpret("What is Snell's law equation?", ctx)
    assert t5.goal == ConversationalGoal.FORMULA_INQUIRY
    assert t5.response_mode == RepresentationMode.NUMERICAL_CALCULATION

    # F. Direct answer demand
    t6 = interpreter.interpret("Just tell me the direct answer without questions.", ctx)
    assert t6.goal == ConversationalGoal.DIRECT_ANSWER_DEMAND


def test_conversation_repair_detection():
    """Verify detection of repair signals: 'not what I asked', 'still confused', 'repeating yourself'."""
    interpreter = ConversationalInterpreter()
    ctx = ConversationContext(session_id="test_sess_04", student_id=1)

    # 1. Not what I asked
    t1 = interpreter.interpret("Wait, that's not what I asked at all!", ctx)
    assert t1.is_repair_signal is True
    assert t1.repair_type == "NOT_WHAT_I_ASKED"
    assert t1.goal == ConversationalGoal.REPAIR_NOT_WHAT_I_ASKED

    # 2. Still confused
    t2 = interpreter.interpret("I still don't understand how current stays constant.", ctx)
    assert t2.is_repair_signal is True
    assert t2.repair_type == "STILL_CONFUSED"
    assert t2.goal == ConversationalGoal.REPAIR_STILL_CONFUSED

    # 3. Repeating yourself
    t3 = interpreter.interpret("You're repeating yourself! You already told me that.", ctx)
    assert t3.is_repair_signal is True
    assert t3.repair_type == "REPEATING_YOURSELF"
    assert t3.goal == ConversationalGoal.REPAIR_REPEATING_YOURSELF


def test_adaptive_representation_switcher():
    """Verify that sequential confusion signals switch representation modes without repetition."""
    switcher = RepresentationSwitcher()
    ctx = ConversationContext(session_id="test_sess_05", student_id=1, active_concept_id="OPT_02")

    # Initially technical definition was attempted
    ctx.attempted_representations.append(RepresentationMode.TECHNICAL_DEFINITION.value)

    # First confusion: should switch to PHYSICAL_ANALOGY
    rep1 = switcher.next_representation("OPT_02", ctx)
    assert rep1 == RepresentationMode.PHYSICAL_ANALOGY
    ctx.attempted_representations.append(rep1.value)

    # Second confusion: should switch to CONCRETE_EXAMPLE
    rep2 = switcher.next_representation("OPT_02", ctx)
    assert rep2 == RepresentationMode.CONCRETE_EXAMPLE
    ctx.attempted_representations.append(rep2.value)

    # Verify content generated for analogy is non-empty
    analogy_content = switcher.get_content_for_mode(RepresentationMode.PHYSICAL_ANALOGY, "OPT_02")
    assert "lawnmower" in analogy_content or "sand" in analogy_content or "road" in analogy_content


def test_retrieval_planner_query_expansion():
    """Verify that retrieval planner rewrites queries using resolved entities and filters closure turns."""
    planner = RetrievalPlanner()
    interpreter = ConversationalInterpreter()
    ctx = ConversationContext(session_id="test_sess_06", student_id=1, active_concept_id="OPT_02")
    ctx.entity_registry["light"] = "light_ray"

    # Turn with pronoun: "Why does it bend?"
    interp = interpreter.interpret("Why does it bend?", ctx)
    plan = planner.plan(interp, ctx)

    assert plan["should_retrieve"] is True
    assert "bend" in plan["query"]
    assert "light" in plan["query"].lower()

    # Closure turn: "Thank you, that makes sense now"
    interp_close = interpreter.interpret("Thank you, that makes sense now!", ctx)
    plan_close = planner.plan(interp_close, ctx)
    assert plan_close["should_retrieve"] is False


def test_cross_system_action_gateway():
    """Verify that conversational requests for simulations and quizzes emit structured OS action payloads."""
    interpreter = ConversationalInterpreter()
    ctx = ConversationContext(session_id="test_sess_07", student_id=1, active_concept_id="OPT_02")

    # 1. Simulation Request
    t_sim = interpreter.interpret("Can you show me in the simulation?", ctx)
    assert t_sim.goal == ConversationalGoal.SIMULATION_REQUEST
    assert t_sim.cross_system_action is not None
    assert t_sim.cross_system_action["action"] == "LAUNCH_SIMULATION"
    assert t_sim.cross_system_action["facility"] == "ray_optics"

    # 2. Challenge / Quiz Request
    t_quiz = interpreter.interpret("Okay, now quiz me on this concept.", ctx)
    assert t_quiz.goal == ConversationalGoal.QUIZ_REQUEST
    assert t_quiz.cross_system_action is not None
    assert t_quiz.cross_system_action["action"] == "START_CHALLENGE"

    # 3. Brain Map Request
    t_map = interpreter.interpret("Can I see my brain map and progress?", ctx)
    assert t_map.cross_system_action is not None
    assert t_map.cross_system_action["action"] == "OPEN_BRAIN_MAP"


def test_response_validator_invariants():
    """Verify the 15-point ResponseValidator flags empty answers, duplicates, and over-interrogation."""
    validator = ResponseValidator()
    ctx = ConversationContext(session_id="test_sess_08", student_id=1)
    interpreter = ConversationalInterpreter()

    # V01: Empty response
    interp = interpreter.interpret("What is refraction?", ctx)
    valid, fails = validator.validate("   ", interp, ctx, [])
    assert valid is False
    assert any("V01" in f for f in fails)

    # V07: Duplicate response check
    ctx.recent_turns.append({"assistant": "Refraction is the bending of light at a boundary."})
    valid_dup, fails_dup = validator.validate("Refraction is the bending of light at a boundary.", interp, ctx, [])
    assert valid_dup is False
    assert any("V07" in f for f in fails_dup)

    # V09: Over-interrogation on definition
    valid_interrog, fails_interrog = validator.validate("What do you think happens to light?", interp, ctx, [])
    assert valid_interrog is False
    assert any("V09" in f for f in fails_interrog)


def test_governor_closed_loop_conversational_turn_integration():
    """End-to-end integration test verifying governor processes conversational turns with multi-turn context."""
    gov = Governor()
    sess_id = f"sess_ci_test_{datetime.now().strftime('%H%M%S')}"

    # Turn 1: Definition inquiry
    trace1 = gov.process_conversational_turn(
        student_id=1,
        session_id=sess_id,
        user_message="What is refraction?",
        concept_id="OPT_02"
    )
    assert trace1 is not None
    assert "refraction" in trace1["coach_response"].lower() or "light" in trace1["coach_response"].lower()
    assert trace1["conversational_goal"] == "DEFINITION"

    # Turn 2: Follow-up with pronoun ('it')
    trace2 = gov.process_conversational_turn(
        student_id=1,
        session_id=sess_id,
        user_message="Why does it bend?",
        concept_id="OPT_02"
    )
    assert trace2 is not None
    assert trace2["resolved_references"].get("it") is not None
    assert "speed" in trace2["coach_response"].lower() or "wave" in trace2["coach_response"].lower() or "denser" in trace2["coach_response"].lower()

    # Turn 3: Request for simulation action
    trace3 = gov.process_conversational_turn(
        student_id=1,
        session_id=sess_id,
        user_message="Can you show me in the simulation?",
        concept_id="OPT_02"
    )
    assert trace3["cross_system_action"] is not None
    assert trace3["cross_system_action"]["action"] == "LAUNCH_SIMULATION"
    assert "ray_optics" in trace3["cross_system_action"]["facility"]

    # Turn 4: Conversation repair ('I still don't understand')
    trace4 = gov.process_conversational_turn(
        student_id=1,
        session_id=sess_id,
        user_message="I still don't understand.",
        concept_id="OPT_02"
    )
    assert trace4["conversational_goal"] == "REPAIR_STILL_CONFUSED"
    # Verify response switched representation to analogy
    assert "analogy" in trace4["coach_response"].lower() or "think" in trace4["coach_response"].lower() or "picture" in trace4["coach_response"].lower()


def test_calculation_discrepancy_and_section8_repairs():
    """Verify calculation discrepancy detection and Section 8 failure recovery modes."""
    interpreter = ConversationalInterpreter()
    ctx = ConversationContext(session_id="test_sess_disc", student_id=1, active_concept_id="EC_05")

    # 1. Calculation discrepancy: "I got 6A but answer says 3A"
    t_disc = interpreter.interpret("I got 6A but the answer says 3A", ctx)
    assert t_disc.goal == ConversationalGoal.CALCULATION_STEP_VERIFICATION
    assert t_disc.question_type == "discrepancy"
    assert t_disc.student_state_signal is not None
    assert "6a" in t_disc.student_state_signal.evidence.lower()
    assert "3a" in t_disc.student_state_signal.evidence.lower()

    # 2. Section 8: Already know that
    t_know = interpreter.interpret("I already know that, can we move on?", ctx)
    assert t_know.is_repair_signal is True
    assert t_know.repair_type == "ALREADY_KNOW"

    # 3. Section 8: Forget that
    t_forget = interpreter.interpret("Forget that, let's do something else", ctx)
    assert t_forget.is_repair_signal is True
    assert t_forget.repair_type == "FORGET_THAT"

    # 4. Section 8: Go back
    t_back = interpreter.interpret("Wait, please take me back to the previous topic", ctx)
    assert t_back.is_repair_signal is True
    assert t_back.repair_type == "GO_BACK"

    # 5. Section 8: Wrong formula
    t_formula = interpreter.interpret("Wait, I meant the other formula for parallel", ctx)
    assert t_formula.is_repair_signal is True
    assert t_formula.repair_type == "WRONG_FORMULA"


def test_student_state_signals_and_15_response_modes():
    """Verify detection of student state signals and accurate 15-target ResponseMode mapping."""
    from backend.core.conversational_intelligence import ResponseMode, StudentStateSignalType
    interpreter = ConversationalInterpreter()
    ctx = ConversationContext(session_id="test_sess_signals", student_id=1, active_concept_id="EC_05")

    # A. Uncertainty Signal -> ResponseMode.HINT
    t_unc = interpreter.interpret("I don't know", ctx)
    assert t_unc.student_state_signal.type == StudentStateSignalType.UNCERTAINTY_SIGNAL
    assert t_unc.response_mode_v2 == ResponseMode.HINT

    # B. Curiosity Signal -> ResponseMode.SOCRATIC
    t_cur = interpreter.interpret("What if we triple the voltage across the bulb?", ctx)
    assert t_cur.student_state_signal.type == StudentStateSignalType.CURIOSITY_SIGNAL
    assert t_cur.response_mode_v2 == ResponseMode.SOCRATIC

    # C. Confidence Signal
    t_conf = interpreter.interpret("Got it, that makes sense now!", ctx)
    assert t_conf.student_state_signal.type == StudentStateSignalType.CONFIDENCE_SIGNAL

    # D. Direct Definition Demand -> ResponseMode.DIRECT_ANSWER
    t_def = interpreter.interpret("What is electric current?", ctx)
    assert t_def.response_mode_v2 == ResponseMode.DIRECT_ANSWER

    # E. Simulation Request -> ResponseMode.SIMULATION
    t_sim = interpreter.interpret("Show me the circuit lab", ctx)
    assert t_sim.response_mode_v2 == ResponseMode.SIMULATION


def test_12_rule_hard_validation_gate():
    """Verify that the 12-rule Hard Gate catches violations and passes valid pedagogical responses."""
    validator = ResponseValidator()
    ctx = ConversationContext(session_id="test_sess_gate", student_id=1, active_concept_id="EC_05")
    interp = ConversationalInterpreter().interpret("Why does current decrease when resistance increases?", ctx)

    # 1. Valid explanation passes all 12 rules
    valid_resp = "By Ohm's Law (I = V / R), current is inversely proportional to resistance; greater opposition impedes electron drift flow."
    passed, fails = validator.validate(valid_resp, interp, ctx, [])
    assert passed is True
    assert len(fails) == 0

    # 2. V01: Too short (< 10 chars)
    passed_short, fails_short = validator.validate("Ok.", interp, ctx, [])
    assert passed_short is False
    assert any("V01" in f for f in fails_short)

    # 3. V04: Fabricated mastery
    passed_mast, fails_mast = validator.validate("Your mastery is now 100%! You have completely mastered all concepts!", interp, ctx, [])
    assert passed_mast is False
    assert any("V04" in f for f in fails_mast)

    # 4. V11: Unsafe laboratory instruction
    passed_safe, fails_safe = validator.validate("Stick a wire into the wall outlet to see the sparks!", interp, ctx, [])
    assert passed_safe is False
    assert any("V11" in f for f in fails_safe)


def test_governor_streaming_granular_telemetry():
    """Verify that the Governor stream emits discrete Stage 3 telemetry timings."""
    gov = Governor()
    sess_id = f"sess_telem_{datetime.now().strftime('%H%M%S')}"

    events = list(gov.process_conversational_turn_stream(
        student_id=1,
        session_id=sess_id,
        user_message="Explain Ohm's Law formula simply.",
        concept_id="EC_05"
    ))

    done_events = [e for e in events if e.get("type") == "done"]
    assert len(done_events) == 1

    payload = done_events[0]["payload"]
    telemetry = payload.get("telemetry", {})

    assert "understanding_ms" in telemetry
    assert "retrieval_ms" in telemetry
    assert "evidence_ms" in telemetry
    assert "brain_ms" in telemetry
    assert "governor_ms" in telemetry
    assert "response_planning_ms" in telemetry
    assert "llm_ttft_ms" in telemetry
    assert "llm_generation_ms" in telemetry
    assert "total_response_ms" in telemetry
    assert telemetry["total_response_ms"] >= 0

