"""
OneBuk / IAECLS — Governor & Adaptive Cycle Coordinator (Phase 0.5 / Slice 1)
=============================================================================
Central orchestration engine coordinating the complete adaptive learning loop:
  Student Action
  -> Raw Observation
  -> Immutable Evidence
  -> Student Brain State Update
  -> Knowledge Graph Prerequisite Context
  -> Diagnosis
  -> Governor Decision
  -> Pedagogical Intervention
  -> Learner Outcome / Re-attempt

Every cycle produces a comprehensive, machine-readable Decision Trace JSON.
"""

import os
import json
import uuid
import sqlite3
from typing import Dict, Any, Optional, List
from datetime import datetime
from pathlib import Path

from backend.core.evidence_engine import EvidenceEngine, LearningEvidence
from backend.core.student_brain import StudentBrain
from backend.core.knowledge_graph import KnowledgeGraph
from backend.core.diagnostic_engine import DiagnosticEngine, DiagnosticResult
from backend.core.pedagogy_engine import PedagogyEngine, PedagogicalDirective
from backend.core.circuit_solver import MNACircuitSolver

DB_PATH = Path(__file__).resolve().parent.parent.parent / "DATABASE" / "onebuk.db"


class Governor:
    """
    Central decision coordinator for OneBuk / IAECLS.
    Orchestrates specialized deterministic modules across the adaptive cycle.
    Produces auditable, machine-readable decision traces.
    """

    def __init__(
        self,
        db_path: Optional[Path] = None,
        evidence_engine: Optional[EvidenceEngine] = None,
        student_brain: Optional[StudentBrain] = None,
        knowledge_graph: Optional[KnowledgeGraph] = None,
        diagnostic_engine: Optional[DiagnosticEngine] = None,
        pedagogy_engine: Optional[PedagogyEngine] = None,
        circuit_solver: Optional[MNACircuitSolver] = None
    ):
        self.db_path = db_path or DB_PATH
        self.brain = student_brain or StudentBrain(self.db_path)
        self.kg = knowledge_graph or KnowledgeGraph(self.db_path)
        self.evidence_engine = evidence_engine or EvidenceEngine(self.db_path)
        self.diagnostic = diagnostic_engine or DiagnosticEngine(self.kg, self.brain)
        self.pedagogy = pedagogy_engine or PedagogyEngine(self.kg)
        self.solver = circuit_solver or MNACircuitSolver()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA synchronous = NORMAL;")
        conn.execute("PRAGMA busy_timeout = 5000;")
        return conn

    def _format_state_summary(self, state: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "p_learned": state["p_learned"],
            "memory_stability": state["memory_stability"],
            "mastery_score": state["mastery_score"],
            "definition_mastery": state.get("definition_mastery", 0.0),
            "conceptual_mastery": state.get("conceptual_mastery", 0.0),
            "numerical_mastery": state.get("numerical_mastery", 0.0),
            "application_mastery": state.get("application_mastery", 0.0),
            "experimental_mastery": state.get("experimental_mastery", 0.0),
            "confidence_interval": state.get("confidence_interval", 0.30),
            "mistake_streak": state.get("mistake_streak", 0),
            "status": state["status"],
            "micro_skills": state.get("micro_skills", {})
        }

    def process_mcq_action(
        self,
        student_id: int,
        session_id: str,
        concept_id: str,
        question_id: str,
        selected_answer_text: str,
        is_correct: bool,
        response_time_seconds: float,
        hints_requested: int = 0
    ) -> Dict[str, Any]:
        """
        Executes one full adaptive cycle for an MCQ interaction.
        """
        cycle_id = f"cyc_{uuid.uuid4().hex[:12]}"
        now = datetime.now().isoformat()

        # 1. State Before
        state_before = self.brain.get_concept_state(student_id, concept_id)
        state_before["micro_skills"] = self.brain.get_micro_skills(student_id, concept_id)

        # 2. Raw Observation
        raw_observation = {
            "interaction_type": "MCQ",
            "question_id": question_id,
            "concept_id": concept_id,
            "selected_answer": selected_answer_text,
            "is_correct": is_correct,
            "response_time_seconds": response_time_seconds,
            "hints_requested": hints_requested,
            "timestamp": now
        }

        # 3. Evidence Extraction
        evidence = self.evidence_engine.evaluate_mcq(
            student_id=student_id,
            session_id=session_id,
            concept_id=concept_id,
            question_id=question_id,
            selected_answer_text=selected_answer_text,
            is_correct=is_correct,
            response_time_seconds=response_time_seconds,
            hints_requested=hints_requested
        )

        # 4. Student Brain State Update
        state_after = self.brain.apply_evidence(evidence)

        # 5. Knowledge Graph Context
        prerequisites = self.kg.get_prerequisites(concept_id)
        prereq_states = {p: self.brain.get_concept_state(student_id, p).get("mastery_score", 0.0) for p in prerequisites}
        kg_context = {
            "concept_id": concept_id,
            "prerequisites": prerequisites,
            "prerequisite_masteries": prereq_states,
            "successors": self.kg.get_successors(concept_id)
        }

        # 6. Diagnosis
        diagnosis = self.diagnostic.diagnose(evidence, state_after, student_id)

        # 7. Pedagogical Decision
        directive = self.pedagogy.arbitrate(diagnosis, state_after)

        # 8. Governor Rationale
        governor_rationale = [
            f"Observed signal '{evidence.signal_type}' with calibrated confidence {evidence.confidence:.2f}.",
            f"Mastery transitioned from {state_before['mastery_score']:.1f}% to {state_after['mastery_score']:.1f}%.",
            f"Diagnostic outcome: {diagnosis.diagnosis_type} (root cause: '{diagnosis.root_cause_concept}').",
            f"Selected pedagogical strategy: '{directive.strategy}' targeting '{directive.target_concept}'."
        ]

        decision_id = f"dec_{uuid.uuid4().hex[:12]}"
        decision_record = {
            "decision_id": decision_id,
            "cycle_id": cycle_id,
            "student_id": student_id,
            "session_id": session_id,
            "decision_type": directive.action_type,
            "target_concept_id": directive.target_concept,
            "strategy": directive.strategy,
            "rationale": governor_rationale,
            "confidence": diagnosis.confidence,
            "timestamp": now
        }

        # 9. Complete Machine-Readable Decision Trace
        decision_trace = {
            "cycle_id": cycle_id,
            "decision_id": decision_id,
            "timestamp": now,
            "student_id": student_id,
            "session_id": session_id,
            "concept_id": concept_id,
            "observation": raw_observation,
            "evidence": evidence.to_dict(),
            "state_before": self._format_state_summary(state_before),
            "state_after": self._format_state_summary(state_after),
            "knowledge_graph_context": kg_context,
            "diagnosis": diagnosis.to_dict(),
            "governor_rationale": governor_rationale,
            "intervention": directive.to_dict(),
            "learner_outcome": "PENDING_RE_TEST"
        }

        # Persist Decision & Trace to Database
        self._persist_decision(decision_record, decision_trace)

        return decision_trace

    def process_simulation_action(
        self,
        student_id: int,
        session_id: str,
        concept_id: str,
        task_id: str,
        circuit_components: List[Dict[str, Any]],
        target_current: float
    ) -> Dict[str, Any]:
        """
        Executes one full adaptive cycle for a Circuit Simulation interaction.
        """
        cycle_id = f"cyc_{uuid.uuid4().hex[:12]}"
        now = datetime.now().isoformat()

        # 1. State Before
        state_before = self.brain.get_concept_state(student_id, concept_id)
        state_before["micro_skills"] = self.brain.get_micro_skills(student_id, concept_id)

        # 2. Physics Execution via General MNA Solver
        solver_res = self.solver.solve(circuit_components, target_current=target_current)
        is_success = solver_res.get("is_target_met", False)

        raw_observation = {
            "interaction_type": "SIMULATION",
            "task_id": task_id,
            "concept_id": concept_id,
            "components_count": len(circuit_components),
            "solver_output": solver_res,
            "timestamp": now
        }

        # 3. Evidence Extraction
        evidence = self.evidence_engine.evaluate_simulation(
            student_id=student_id,
            session_id=session_id,
            concept_id=concept_id,
            task_id=task_id,
            is_success=is_success,
            solver_output=solver_res,
            components_summary=f"{len(circuit_components)} components"
        )

        # 4. Student Brain State Update
        state_after = self.brain.apply_evidence(evidence)

        # 5. Knowledge Graph Context
        prerequisites = self.kg.get_prerequisites(concept_id)
        prereq_states = {p: self.brain.get_concept_state(student_id, p).get("mastery_score", 0.0) for p in prerequisites}
        kg_context = {
            "concept_id": concept_id,
            "prerequisites": prerequisites,
            "prerequisite_masteries": prereq_states,
            "successors": self.kg.get_successors(concept_id)
        }

        # 6. Diagnosis
        diagnosis = self.diagnostic.diagnose(evidence, state_after, student_id)

        # 7. Pedagogical Directive
        directive = self.pedagogy.arbitrate(diagnosis, state_after)

        # 8. Governor Rationale
        governor_rationale = [
            f"MNA Solver evaluated circuit: Total I = {solver_res['total_current']}A, Req = {solver_res['equivalent_resistance']} Ohm.",
            f"KCL verification: {solver_res['kcl_verified']}. Target met: {is_success}.",
            f"Emitted evidence '{evidence.signal_type}' with confidence {evidence.confidence:.2f}.",
            f"Mastery updated from {state_before['mastery_score']:.1f}% to {state_after['mastery_score']:.1f}%.",
            f"Pedagogical strategy chosen: '{directive.strategy}'."
        ]

        decision_id = f"dec_{uuid.uuid4().hex[:12]}"
        decision_record = {
            "decision_id": decision_id,
            "cycle_id": cycle_id,
            "student_id": student_id,
            "session_id": session_id,
            "decision_type": directive.action_type,
            "target_concept_id": directive.target_concept,
            "strategy": directive.strategy,
            "rationale": governor_rationale,
            "confidence": diagnosis.confidence,
            "timestamp": now
        }

        decision_trace = {
            "cycle_id": cycle_id,
            "decision_id": decision_id,
            "timestamp": now,
            "student_id": student_id,
            "session_id": session_id,
            "concept_id": concept_id,
            "observation": raw_observation,
            "evidence": evidence.to_dict(),
            "state_before": self._format_state_summary(state_before),
            "state_after": self._format_state_summary(state_after),
            "knowledge_graph_context": kg_context,
            "diagnosis": diagnosis.to_dict(),
            "governor_rationale": governor_rationale,
            "intervention": directive.to_dict(),
            "learner_outcome": "EMPIRICAL_SUCCESS" if is_success else "EMPIRICAL_FAILURE"
        }

        self._persist_decision(decision_record, decision_trace)
        return decision_trace

    def _persist_decision(self, decision_record: Dict[str, Any], trace: Dict[str, Any]):
        """Saves Governor decision and full machine-readable trace JSON to SQLite."""
        if not self.db_path.exists():
            return
        try:
            conn = self._get_connection()
            conn.execute("""
                INSERT INTO governor_decisions
                (decision_id, student_id, session_id, concept_id, decision_type, target_concept_id, rationale_json, confidence, executed_action, cycle_trace_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                decision_record["decision_id"],
                decision_record["student_id"],
                decision_record["session_id"],
                trace["concept_id"],
                decision_record["decision_type"],
                decision_record["target_concept_id"],
                json.dumps(decision_record["rationale"]),
                decision_record["confidence"],
                decision_record["strategy"],
                json.dumps(trace)
            ))
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"⚠️ Warning persisting decision: {e}")

    def process_hardware_event(
        self,
        student_id: int,
        session_id: str,
        concept_id: str,
        is_connected: bool,
        pin_source: int = 17,
        pin_detector: int = 27
    ) -> Dict[str, Any]:
        """
        Processes a real-world physical GPIO continuity event from the Raspberry Pi 4.
        Updates experimental and application mastery and produces full machine-readable trace.
        """
        cycle_id = f"cyc_{uuid.uuid4().hex[:12]}"
        now = datetime.now().isoformat()

        # 1. State Before
        state_before = self.brain.get_concept_state(student_id, concept_id)
        state_before["micro_skills"] = self.brain.get_micro_skills(student_id, concept_id)

        # 2. Raw Observation
        raw_observation = {
            "interaction_type": "HARDWARE_GPIO",
            "concept_id": concept_id,
            "pin_source": pin_source,
            "pin_detector": pin_detector,
            "is_connected": is_connected,
            "timestamp": now
        }

        # 3. Evidence Extraction
        evidence = self.evidence_engine.evaluate_hardware_event(
            student_id=student_id,
            session_id=session_id,
            concept_id=concept_id,
            is_connected=is_connected,
            pin_source=pin_source,
            pin_detector=pin_detector
        )

        # 4. Student Brain Update
        state_after = self.brain.apply_evidence(evidence)

        # 5. Knowledge Graph Context
        prerequisites = self.kg.get_prerequisites(concept_id)
        prereq_states = {p: self.brain.get_concept_state(student_id, p).get("mastery_score", 0.0) for p in prerequisites}
        kg_context = {
            "concept_id": concept_id,
            "prerequisites": prerequisites,
            "prerequisite_masteries": prereq_states,
            "successors": self.kg.get_successors(concept_id)
        }

        # 6. Diagnosis
        diagnosis = self.diagnostic.diagnose(evidence, state_after, student_id)

        # 7. Pedagogical Directive
        directive = self.pedagogy.arbitrate(diagnosis, state_after)

        # 8. Rationale
        status_text = "CLOSED (continuity verified)" if is_connected else "OPEN (loop broken)"
        governor_rationale = [
            f"Observed hardware breadboard circuit via GPIO Pin {pin_source} -> Pin {pin_detector}.",
            f"Physical state: {status_text}.",
            f"Emitted evidence '{evidence.signal_type}' with confidence {evidence.confidence:.2f}.",
            f"Experimental mastery transitioned to {state_after['experimental_mastery']:.1f}%.",
            f"Pedagogical directive: '{directive.strategy}'."
        ]

        decision_id = f"dec_{uuid.uuid4().hex[:12]}"
        decision_record = {
            "decision_id": decision_id,
            "cycle_id": cycle_id,
            "student_id": student_id,
            "session_id": session_id,
            "decision_type": directive.action_type,
            "target_concept_id": directive.target_concept,
            "strategy": directive.strategy,
            "rationale": governor_rationale,
            "confidence": diagnosis.confidence,
            "timestamp": now
        }

        decision_trace = {
            "cycle_id": cycle_id,
            "decision_id": decision_id,
            "timestamp": now,
            "student_id": student_id,
            "session_id": session_id,
            "concept_id": concept_id,
            "observation": raw_observation,
            "evidence": evidence.to_dict(),
            "state_before": self._format_state_summary(state_before),
            "state_after": self._format_state_summary(state_after),
            "knowledge_graph_context": kg_context,
            "diagnosis": diagnosis.to_dict(),
            "governor_rationale": governor_rationale,
            "intervention": directive.to_dict(),
            "learner_outcome": "PHYSICAL_CONTINUITY_SUCCESS" if is_connected else "PHYSICAL_LOOP_INCOMPLETE"
        }

        self._persist_decision(decision_record, decision_trace)
        return decision_trace
