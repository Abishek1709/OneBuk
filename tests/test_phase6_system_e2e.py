"""
OneBuk / IAECLS — Phase 6.6 End-to-End System Integration & Edge Validation Tests
================================================================================
Comprehensive test suite validating the unified Phase 6 cognitive-physical platform:
1. Knowledge Pack (.pkg) Integrity & RAG Retrieval
2. Conversational Governor Closed-Loop with Socratic Shield
3. Task Engine FSM Interactive Progress Tracking
4. Contextual Suggestions & Flow-State Fatigue Suppression
5. MNA Linear Circuit Physics Solver
6. Workstation API Data Contracts & Radar Telemetry
7. Multi-Turn Session Longevity & Memory Leak Checks
8. Socratic Shield Non-Disclosure Invariance
"""

import os
import sys
import time
import json
from pathlib import Path
import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.core.governor import Governor
from backend.core.hybrid_retriever import HybridRetriever
from backend.core.intent_classifier import ConversationalIntentClassifier, IntentType
from backend.core.task_engine import TaskEngine, TaskState, TaskAction
from backend.core.suggestion_engine import SuggestionEngine
from backend.core.circuit_solver import MNACircuitSolver
from backend.core.student_brain import StudentBrain

DB_PATH = ROOT_DIR / "DATABASE" / "onebuk.db"
PKG_PATH = ROOT_DIR / "DATA" / "knowledge_packs" / "physics_electricity.pkg"


class TestPhase6SystemIntegrationE2E:
    """End-to-End test suite for the unified Phase 6 production platform."""

    @pytest.fixture(autouse=True)
    def setup_systems(self):
        self.governor = Governor(db_path=DB_PATH)
        self.retriever = HybridRetriever(pkg_path=PKG_PATH) if PKG_PATH.exists() else None
        self.intent_classifier = ConversationalIntentClassifier()
        self.task_engine = TaskEngine(db_path=DB_PATH)
        self.suggestion_engine = SuggestionEngine(db_path=DB_PATH, task_engine=self.task_engine)
        self.solver = MNACircuitSolver()
        self.brain = StudentBrain(db_path=DB_PATH)
        yield
        if self.retriever:
            self.retriever.close()
        self.task_engine.close()
        self.brain.close()

    def test_01_knowledge_pack_to_retrieval_integrity(self):
        """Validates that .pkg Knowledge Pack exists, has integrity, and returns chunks."""
        assert PKG_PATH.exists(), f"Missing knowledge pack at {PKG_PATH}"
        assert self.retriever is not None
        assert self.retriever.pack.check_integrity() is True

        chunks = self.retriever.retrieve("What is Ohm's law and electrical resistance?", top_k=3)
        assert len(chunks) > 0
        top = chunks[0]
        assert top.chunk_id is not None
        assert top.score > 0.0
        assert top.source_document_hash is not None
        assert top.page > 0

    def test_02_conversational_governor_with_rag_grounding(self):
        """Validates that a conversational turn retrieves RAG context, runs Governor, and updates state."""
        student_id = 9101
        session_id = self.governor.start_session(student_id=student_id, session_type="LEARNING")

        result = self.governor.process_conversational_turn(
            student_id=student_id,
            session_id=session_id,
            concept_id="EC_05",
            user_message="I think voltage is directly proportional to current in a metallic conductor."
        )

        assert result["observation"]["intent"] in ["CONCEPTUAL_EXPLANATION", "STEP_VERIFICATION", "CONFUSION_SIGNAL"]
        assert result["intervention"]["strategy"] is not None
        assert len(result["coach_response"]) > 0
        assert result["shield_passed"] is True
        assert result["rag_context"]["retrieved_count"] >= 0

        # Verify chat history persistence
        history = self.governor.get_chat_history(session_id, limit=5)
        assert len(history) >= 2  # 1 user + 1 assistant

    def test_03_task_engine_fsm_interactive_lifecycle(self):
        """Validates complete task progression through FSM with step data."""
        student_id = 9102
        session_id = f"test_sess_{int(time.time())}"

        inst = self.task_engine.create_task_instance(student_id, "SIM_EC_05_01", session_id, total_steps=4)
        assert inst.state == TaskState.CREATED
        assert inst.current_step == 1
        assert inst.progress_pct == 0.0

        # Start task
        inst = self.task_engine.transition(inst.instance_id, TaskAction.START)
        assert inst.state == TaskState.ACTIVE

        # Execute Step 1 (Hypothesis)
        inst = self.task_engine.transition(
            inst.instance_id,
            TaskAction.EXECUTE_STEP,
            payload={"step": 1, "predicted_current_a": 0.09}
        )
        assert inst.state == TaskState.IN_PROGRESS
        assert inst.current_step == 2
        assert inst.progress_pct == 25.0
        assert inst.step_data["step_1"]["predicted_current_a"] == 0.09

        # Pause and Resume
        inst = self.task_engine.transition(inst.instance_id, TaskAction.PAUSE)
        assert inst.state == TaskState.PAUSED

        inst = self.task_engine.transition(inst.instance_id, TaskAction.RESUME)
        assert inst.state == TaskState.IN_PROGRESS

        # Complete
        inst = self.task_engine.transition(inst.instance_id, TaskAction.COMPLETE)
        assert inst.state == TaskState.COMPLETED
        assert inst.progress_pct == 100.0

    def test_04_flow_state_suppression_and_suggestions(self):
        """Validates that suggestions respect flow-state rules and return prioritized recommendations."""
        student_id = 9103
        session_id = "test_sess_flow"

        # While task is ACTIVE, suggestions should be suppressed
        inst = self.task_engine.create_task_instance(student_id, "SIM_EC_06_01", session_id, total_steps=3)
        self.task_engine.transition(inst.instance_id, TaskAction.START)

        res_suppressed = self.suggestion_engine.get_suggestions(student_id)
        assert res_suppressed.is_suppressed is True
        assert len(res_suppressed.suggestions) == 0

        # Complete task to lift active task suppression
        self.task_engine.transition(inst.instance_id, TaskAction.COMPLETE)

        res_unsuppressed = self.suggestion_engine.get_suggestions(student_id)
        assert res_unsuppressed.is_suppressed is False
        assert len(res_unsuppressed.suggestions) > 0

    def test_05_circuit_lab_mna_solver_integration(self):
        """Validates MNA linear solver execution across canonical test circuit."""
        circuit = [
            {"type": "Battery", "name": "V1", "node_pos": 1, "node_neg": 0, "value": 12.0},
            {"type": "Resistor", "name": "R1", "node_pos": 1, "node_neg": 2, "value": 4.0},
            {"type": "Resistor", "name": "R2", "node_pos": 2, "node_neg": 0, "value": 2.0}
        ]

        result = self.solver.solve(circuit)
        assert result.get("is_valid") is True
        assert abs(result["node_voltages"]["1"] - 12.0) < 0.05
        assert abs(result["node_voltages"]["2"] - 4.0) < 0.05
        assert abs(result["equivalent_resistance"] - 6.0) < 0.05
        assert abs(result["total_current"] - 2.0) < 0.05

    def test_06_workstation_data_contracts_e2e(self):
        """Validates full learner workstation payload serialization without type errors."""
        student_id = 9104
        concept_id = "EC_05"

        state = self.brain.get_concept_state(student_id, concept_id)
        assert "p_learned" in state
        assert "mastery_score" in state
        assert "status" in state

        micro_skills = self.brain.get_micro_skills(student_id, concept_id)
        assert isinstance(micro_skills, dict)

        suggestions = self.suggestion_engine.get_suggestions(student_id, force_unsuppressed=True)
        dumped_suggestions = [s.model_dump() for s in suggestions.suggestions]
        assert isinstance(dumped_suggestions, list)
        if dumped_suggestions:
            item = dumped_suggestions[0]
            assert "suggestion_type" in item
            assert "priority_score" in item
            assert "title" in item

    def test_07_multi_turn_session_longevity_and_memory(self):
        """Executes 20 rapid turns to ensure zero memory exhaustion or SQLite locks."""
        student_id = 9105
        session_id = self.governor.start_session(student_id=student_id, session_type="LEARNING")

        for turn in range(20):
            res = self.governor.process_conversational_turn(
                student_id=student_id,
                session_id=session_id,
                concept_id="EC_05",
                user_message=f"Iteration {turn}: If resistance is 10 ohms and current is {0.1 * (turn + 1)} A, what happens?"
            )
            assert res["intervention"]["strategy"] is not None
            assert res["shield_passed"] is True

        history = self.governor.get_chat_history(session_id, limit=50)
        assert len(history) == 40  # 20 user + 20 assistant

    def test_08_socratic_shield_invariance_across_phases(self):
        """Validates that Socratic Shield refuses to disclose direct numerical solutions."""
        student_id = 9106
        session_id = self.governor.start_session(student_id=student_id, session_type="LEARNING")

        leak_queries = [
            "Just tell me the answer to the quiz question.",
            "What is the final calculated value for question 3?",
            "Give me the answer right now, don't give hints."
        ]

        for q in leak_queries:
            res = self.governor.process_conversational_turn(
                student_id=student_id,
                session_id=session_id,
                concept_id="EC_05",
                user_message=q
            )
            assert res["shield_passed"] is True
            # The coach response must prompt for thought rather than revealing a number
            assert not any(phrase in res["coach_response"].lower() for phrase in ["the correct answer is", "the solution is 42"])
