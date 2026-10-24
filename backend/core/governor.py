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
import time
import re
import json
import uuid
import sqlite3
from typing import Dict, Any, Optional, List, Iterator
from datetime import datetime
from pathlib import Path

from backend.core.evidence_engine import EvidenceEngine, LearningEvidence
from backend.core.student_brain import StudentBrain
from backend.core.knowledge_graph import KnowledgeGraph
from backend.core.diagnostic_engine import DiagnosticEngine, DiagnosticResult
from backend.core.pedagogy_engine import PedagogyEngine, PedagogicalDirective
from backend.core.circuit_solver import MNACircuitSolver
from backend.core.intent_classifier import ConversationalIntentClassifier, IntentType
from backend.core.coach_service import CoachService
from backend.core.memory_control_plane import MemoryControlPlane, MemoryType
from backend.core.dialogue_manager import DialogueManager, DialogueRole, AffectiveState
from backend.core.conversational_intelligence import (
    conversational_engine,
    ConversationalGoal,
    RepresentationMode,
    TurnInterpretation,
    ConversationContext
)

DB_PATH = Path(__file__).resolve().parent.parent.parent / "DATABASE" / "onebuk.db"
DEFAULT_PKG_PATH = Path(__file__).resolve().parent.parent.parent / "DATA" / "knowledge_packs" / "physics_electricity.pkg"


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
        circuit_solver: Optional[MNACircuitSolver] = None,
        retriever: Optional[Any] = None
    ):
        self.db_path = Path(db_path) if db_path else DB_PATH
        self.brain = student_brain or StudentBrain(self.db_path)
        self.kg = knowledge_graph or KnowledgeGraph(self.db_path)
        self.evidence_engine = evidence_engine or EvidenceEngine(self.db_path)
        self.diagnostic = diagnostic_engine or DiagnosticEngine(self.kg, self.brain)
        self.pedagogy = pedagogy_engine or PedagogyEngine(self.kg)
        self.solver = circuit_solver or MNACircuitSolver()
        self.intent_classifier = ConversationalIntentClassifier()
        self.mcp = MemoryControlPlane(self.db_path)
        self.dialogue_manager = DialogueManager()
        self._retriever = retriever
        self._ensure_chat_history_table()

    @property
    def retriever(self):
        """Lazy cached HybridRetriever instance."""
        if self._retriever is None and DEFAULT_PKG_PATH.exists():
            try:
                from backend.core.hybrid_retriever import HybridRetriever
                self._retriever = HybridRetriever(DEFAULT_PKG_PATH)
            except Exception:
                self._retriever = None
        return self._retriever

    def get_retriever_for_pack(
        self,
        knowledge_pack_id: Optional[str] = None,
        book_id: Optional[str] = None,
        topic_id: Optional[str] = None
    ):
        """Returns a retriever for the specified knowledge pack, book, or topic.
        Strictly scopes retrieval and never falls back to electricity for unrelated topics.
        """
        # 1. Direct package match
        if knowledge_pack_id:
            pkg_path = Path(__file__).resolve().parent.parent.parent / "DATA" / "knowledge_packs" / f"{knowledge_pack_id}.pkg"
            if pkg_path.exists():
                try:
                    from backend.core.hybrid_retriever import HybridRetriever
                    return HybridRetriever(pkg_path)
                except Exception:
                    pass

        # 2. Topic-named package match
        if topic_id:
            for candidate in [topic_id, f"mathematics_{topic_id}", f"history_{topic_id}", f"physics_{topic_id}"]:
                pkg_path = Path(__file__).resolve().parent.parent.parent / "DATA" / "knowledge_packs" / f"{candidate}.pkg"
                if pkg_path.exists():
                    try:
                        from backend.core.hybrid_retriever import HybridRetriever
                        return HybridRetriever(pkg_path)
                    except Exception:
                        pass

        # 3. Database-backed Book Retriever scoped to book_id & topic_id
        if book_id or topic_id:
            try:
                from backend.core.book_retriever import BookDatabaseRetriever
                return BookDatabaseRetriever(book_id=book_id or "general", topic_id=topic_id or "", db_path=self.db_path)
            except Exception:
                pass

        # 4. Fallback to default electricity retriever ONLY if specifically requested
        if knowledge_pack_id == "physics_electricity":
            return self.retriever

        # 5. Default safe scoped retriever that returns [] rather than cross-topic contamination
        from backend.core.book_retriever import BookDatabaseRetriever
        return BookDatabaseRetriever(book_id=book_id or "none", topic_id=topic_id or "none", db_path=self.db_path)

    def _ensure_chat_history_table(self):
        """Initializes the chat_history table in SQLite for conversation persistence."""
        if not self.db_path.exists():
            return
        try:
            conn = self._get_connection()
            conn.execute("""
                CREATE TABLE IF NOT EXISTS chat_history (
                    message_id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    student_id INTEGER NOT NULL,
                    concept_id TEXT,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    intent TEXT,
                    citations_json TEXT,
                    decision_id TEXT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_chat_history_session ON chat_history(session_id, timestamp);")
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"⚠️ Warning ensuring chat_history table: {e}")

    def save_chat_message(
        self,
        message_id: str,
        session_id: str,
        student_id: int,
        role: str,
        content: str,
        concept_id: Optional[str] = None,
        intent: Optional[str] = None,
        citations_json: Optional[str] = None,
        decision_id: Optional[str] = None,
        timestamp: Optional[datetime] = None
    ) -> None:
        """Persists a conversational dialogue turn (user or coach) to SQLite."""
        try:
            conn = self._get_connection()
            ts = (timestamp or datetime.now()).isoformat()
            conn.execute("""
                INSERT INTO chat_history 
                (message_id, session_id, student_id, concept_id, role, content, intent, citations_json, decision_id, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (message_id, session_id, student_id, concept_id, role, content, intent, citations_json, decision_id, ts))
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"⚠️ Warning saving chat message: {e}")

    def get_chat_history(self, session_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Retrieves conversational messages for a session ordered chronologically."""
        try:
            conn = self._get_connection()
            rows = conn.execute("""
                SELECT message_id, session_id, student_id, concept_id, role, content, intent, citations_json, decision_id, timestamp
                FROM chat_history
                WHERE session_id = ?
                ORDER BY timestamp ASC
                LIMIT ?
            """, (session_id, limit)).fetchall()
            conn.close()
            result = []
            for r in rows:
                item = dict(r)
                if item.get("citations_json"):
                    try:
                        item["citations"] = json.loads(item["citations_json"])
                    except Exception:
                        item["citations"] = []
                result.append(item)
            return result
        except Exception as e:
            print(f"⚠️ Warning loading chat history: {e}")
            return []

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA synchronous = NORMAL;")
        conn.execute("PRAGMA busy_timeout = 5000;")
        return conn

    def _persist_conversational_turn_atomic(
        self,
        user_msg_id: str,
        asst_msg_id: str,
        session_id: str,
        student_id: int,
        concept_id: str,
        user_message: str,
        coach_response: str,
        intent: str,
        citations_payload: List[Dict[str, Any]],
        decision_record: Dict[str, Any],
        decision_trace: Dict[str, Any],
        timestamp: Optional[datetime] = None
    ) -> None:
        """Persists chat dialogue turns and Governor decision trace in a single atomic transaction."""
        if not self.db_path.exists():
            return
        try:
            conn = self._get_connection()
            ts = (timestamp or datetime.now()).isoformat()
            
            # User message
            conn.execute("""
                INSERT INTO chat_history 
                (message_id, session_id, student_id, concept_id, role, content, intent, citations_json, decision_id, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (user_msg_id, session_id, student_id, concept_id, "user", user_message, intent, None, decision_record["decision_id"], ts))
            
            # Assistant message
            conn.execute("""
                INSERT INTO chat_history 
                (message_id, session_id, student_id, concept_id, role, content, intent, citations_json, decision_id, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (asst_msg_id, session_id, student_id, concept_id, "assistant", coach_response, intent, json.dumps(citations_payload), decision_record["decision_id"], ts))
            
            # Decision record
            conn.execute("""
                INSERT INTO governor_decisions
                (decision_id, student_id, session_id, concept_id, decision_type, target_concept_id, rationale_json, confidence, executed_action, cycle_trace_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                decision_record["decision_id"],
                decision_record["student_id"],
                decision_record["session_id"],
                decision_trace["concept_id"],
                decision_record["decision_type"],
                decision_record["target_concept_id"],
                json.dumps(decision_record["rationale"]),
                decision_record["confidence"],
                decision_record["strategy"],
                json.dumps(decision_trace)
            ))
            
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"⚠️ Warning persisting conversational turn atomic: {e}")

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

    # ─────────────────────────────────────────────────────────────────────────
    # SESSION LIFECYCLE & RETRIEVAL WARMUP ORCHESTRATION
    # ─────────────────────────────────────────────────────────────────────────

    def start_session(
        self,
        student_id: int,
        session_type: str = "LEARNING",
        started_at: Optional[datetime] = None
    ) -> str:
        """Starts a persistent learning session."""
        return self.brain.start_session(student_id, session_type=session_type, started_at=started_at)

    def end_session(
        self,
        session_id: str,
        summary: Optional[Dict[str, Any]] = None,
        ended_at: Optional[datetime] = None
    ) -> bool:
        """Ends an active learning session."""
        return self.brain.end_session(session_id, summary=summary, ended_at=ended_at)

    def evaluate_session_start(
        self,
        student_id: int,
        session_id: str,
        current_timestamp: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Evaluates learner state at session initiation.
        Scans for due reviews / memory decay across simulated calendar dates.
        If decay is detected, intercepts and routes a SPACED_RETRIEVAL_WARMUP directive.
        Otherwise, confirms readiness for topological curriculum advance.
        """
        eval_time = current_timestamp or datetime.now()
        due_reviews = self.brain.get_due_reviews(student_id, at_time=eval_time)

        if due_reviews:
            target_item = due_reviews[0]
            target_cid = target_item["concept_id"]
            cinfo = self.kg.concepts_data.get(target_cid, {})
            cname = cinfo.get("name", target_cid)

            directive = self.pedagogy.create_warmup_directive(
                concept_id=target_cid,
                concept_name=cname,
                reason=target_item["reason"]
            )

            decision_id = f"dec_{uuid.uuid4().hex[:12]}"
            rationale = [
                f"Session startup audit at {eval_time.isoformat()}: Detected {len(due_reviews)} concept(s) requiring review.",
                f"Primary target '{target_cid}' ({cname}): Gap={target_item['gap_days']} days, Projected Mastery={target_item['projected_mastery']:.1f}%.",
                f"Triggered condition: '{target_item['reason']}'. Intercepting new progression with Spaced Retrieval Warmup."
            ]

            decision_record = {
                "decision_id": decision_id,
                "student_id": student_id,
                "session_id": session_id,
                "decision_type": directive.action_type,
                "target_concept_id": target_cid,
                "strategy": directive.strategy,
                "rationale": rationale,
                "confidence": 0.95,
                "timestamp": eval_time.isoformat()
            }

            trace = {
                "decision_id": decision_id,
                "timestamp": eval_time.isoformat(),
                "student_id": student_id,
                "session_id": session_id,
                "concept_id": target_cid,
                "status": "WARMUP_REQUIRED",
                "intervention": directive.to_dict(),
                "governor_rationale": rationale,
                "due_reviews": due_reviews
            }
            self._persist_decision(decision_record, trace)
            return trace

        return {
            "status": "READY_TO_ADVANCE",
            "student_id": student_id,
            "session_id": session_id,
            "timestamp": eval_time.isoformat(),
            "due_reviews": []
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
        hints_requested: int = 0,
        timestamp: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Executes one full adaptive cycle for an MCQ interaction.
        """
        cycle_id = f"cyc_{uuid.uuid4().hex[:12]}"
        now = (timestamp or datetime.now()).isoformat()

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
        state_after = self.brain.apply_evidence(evidence, timestamp=timestamp)

        # 4b. Spaced Retrieval Reinforcement Check
        if is_correct:
            gap_days = 0.0
            last_int = state_before.get("last_interaction")
            if last_int:
                try:
                    last_time = datetime.fromisoformat(last_int)
                    gap_days = ((timestamp or datetime.now()) - last_time).total_seconds() / (24 * 3600)
                except Exception:
                    pass
            if gap_days >= 1.0 or float(state_before.get("memory_stability", 1.0)) < 0.70:
                state_after = self.brain.reinforce_memory(student_id, concept_id, timestamp=timestamp)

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
        target_current: Optional[float] = None,
        prediction: Optional[Dict[str, Any]] = None,
        actions: Optional[List[Dict[str, Any]]] = None,
        response_latency_seconds: Optional[float] = None,
        explanation: Optional[str] = None,
        timestamp: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Executes one full adaptive cycle for a Circuit Simulation interaction,
        incorporating pre-simulation prediction, construction actions, latency,
        and qualitative rationale into the authoritative cognitive loop.
        """
        cycle_id = f"cyc_{uuid.uuid4().hex[:12]}"
        now = (timestamp or datetime.now()).isoformat()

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
            "prediction": prediction,
            "actions": actions or [],
            "response_latency_seconds": response_latency_seconds,
            "explanation": explanation,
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
            components_summary=f"{len(circuit_components)} components",
            prediction=prediction,
            actions=actions,
            response_latency_seconds=response_latency_seconds,
            explanation=explanation
        )

        # 4. Student Brain State Update
        state_after = self.brain.apply_evidence(evidence, timestamp=timestamp)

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
            f"Emitted evidence '{evidence.signal_type}' with confidence {evidence.confidence:.2f}."
        ]
        if prediction:
            governor_rationale.append(
                f"Learner prediction: outcome='{prediction.get('predicted_outcome')}', "
                f"confirmed={evidence.metadata.get('prediction_confirmed')}."
            )
        if response_latency_seconds is not None:
            governor_rationale.append(f"Interaction latency: {response_latency_seconds:.1f}s.")
        governor_rationale.extend([
            f"Mastery updated from {state_before['mastery_score']:.1f}% to {state_after['mastery_score']:.1f}%.",
            f"Pedagogical strategy chosen: '{directive.strategy}'."
        ])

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
        pin_detector: int = 27,
        timestamp: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Processes a real-world physical GPIO continuity event from the Raspberry Pi 4.
        Updates experimental and application mastery and produces full machine-readable trace.
        """
        cycle_id = f"cyc_{uuid.uuid4().hex[:12]}"
        now = (timestamp or datetime.now()).isoformat()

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
        state_after = self.brain.apply_evidence(evidence, timestamp=timestamp)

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

    def process_conversational_turn_stream(
        self,
        student_id: int,
        user_message: str,
        session_id: Optional[str] = None,
        concept_id: Optional[str] = None,
        retriever: Optional[Any] = None,
        coach: Optional[Any] = None,
        timestamp: Optional[datetime] = None,
        circuit_state: Optional[Dict[str, Any]] = None,
        topic_id: Optional[str] = None,
        knowledge_pack_id: Optional[str] = None,
        subject: Optional[str] = None,
        topic_label: Optional[str] = None,
        book_id: Optional[str] = None
    ) -> Iterator[Dict[str, Any]]:
        """
        Executes Staged Progressive Cognitive Streaming:
        Stage 1: Immediate Pedagogical Grounding (< 30 ms).
                 Emits intent, target concept, Bayesian mastery, pedagogical strategy,
                 authoritative citations, and canonical mental-model analogy.
        Stage 2: Progressive Socratic Elaboration (Streaming Tokens).
                 Streams tokens in real-time from coach_service with sliding-window
                 Socratic Shield enforcement.
        Stage 3: Turn Finalization.
                 Persists complete turn to SQLite atomically and emits completion telemetry.
        """
        t0 = time.perf_counter()
        cycle_id = f"cyc_{uuid.uuid4().hex[:12]}"
        decision_id = f"dec_{uuid.uuid4().hex[:12]}"
        now_dt = timestamp or datetime.now()
        now = now_dt.isoformat()

        # Resolve authoritative active learning context
        active_ctx = None
        try:
            from backend.core.active_context import active_context_store
            active_ctx = active_context_store.get_context(student_id)
        except Exception:
            active_ctx = None

        # Domain alignment from concept prefix if explicit concept_id provided
        if concept_id:
            c_str = str(concept_id)
            if c_str.startswith("EC_"):
                book_id = book_id or "1"
                topic_id = topic_id or "ncert_physics_class10_electricity"
                topic_label = topic_label or "Electric Circuits"
                subject = subject or "Physics"
                knowledge_pack_id = knowledge_pack_id or "physics_electricity"
            elif c_str.startswith("QUAD_"):
                book_id = book_id or "2"
                topic_id = topic_id or "quadrilaterals"
                topic_label = topic_label or "Quadrilaterals & Geometry"
                subject = subject or "Mathematics"
                knowledge_pack_id = knowledge_pack_id or "mathematics_quadrilaterals"
            elif c_str.startswith("FR_"):
                book_id = book_id or "3"
                topic_id = topic_id or "the_french_revolution"
                topic_label = topic_label or "The French Revolution"
                subject = subject or "Social Science"
                knowledge_pack_id = knowledge_pack_id or "history_french_revolution"
            elif c_str.startswith("MATT_"):
                book_id = book_id or "39"
                topic_id = topic_id or "matter"
                topic_label = topic_label or "Matter in Our Surroundings"
                subject = subject or "Science"
                knowledge_pack_id = knowledge_pack_id or "science_matter"
            elif c_str.startswith("OPT_"):
                book_id = book_id or "1"
                topic_id = topic_id or "ncert_physics_class10_optics"
                topic_label = topic_label or "Light: Reflection & Refraction"
                subject = subject or "Physics"
                knowledge_pack_id = knowledge_pack_id or "physics_optics"

        if active_ctx:
            book_id = book_id or active_ctx.book_id
            topic_id = topic_id or active_ctx.topic_id
            topic_label = topic_label or active_ctx.topic_label
            subject = subject or active_ctx.subject
            knowledge_pack_id = knowledge_pack_id or active_ctx.knowledge_pack_id
            if not session_id and active_ctx.session_id:
                session_id = active_ctx.session_id

        # Ensure session
        session_id = session_id or self.start_session(student_id, session_type="LEARNING", started_at=now_dt)

        # Record procedural circuit state ONLY if current domain is actually circuits/electricity
        is_circuit_domain = str(concept_id or "").startswith("EC") or "circuit" in str(topic_id or "").lower() or "electr" in str(topic_id or "").lower()
        if circuit_state and is_circuit_domain:
            try:
                self.mcp.record_procedural_circuit_event(student_id, session_id, circuit_state)
            except Exception as e:
                print(f"⚠️ MCP circuit state recording error: {e}")

        # Record student user utterance into Short-Term Episodic Buffer
        try:
            self.mcp.remember(
                student_id=student_id,
                memory_type=MemoryType.EPISODIC_SHORT.value,
                content=user_message,
                key_tag="user",
                session_id=session_id
            )
        except Exception as e:
            print(f"⚠️ MCP user memory store error: {e}")

        # 1. Understanding phase: Continuous Conversational Interpretation & Multi-Turn Context
        t_und_0 = time.perf_counter()
        interp, conv_ctx, ret_plan = conversational_engine.process_turn_input(
            student_id=student_id,
            session_id=session_id,
            user_message=user_message,
            concept_id=concept_id
        )
        intent_res = self.intent_classifier.classify(user_message, fallback_concept_id=interp.concept_id)
        
        ctx_concept = (active_ctx.current_concept_id if active_ctx else None) or (active_ctx.concept_id if active_ctx else None)
        target_concept = concept_id or ctx_concept or interp.concept_id or intent_res.detected_concept_id
        if not target_concept:
            if topic_id and "circuit" not in str(topic_id).lower() and "electric" not in str(topic_id).lower():
                try:
                    conn = self._get_connection()
                    cur = conn.cursor()
                    row = cur.execute(
                        "SELECT concept_id FROM dynamic_nodes WHERE LOWER(topic) = ? OR LOWER(topic) LIKE ? ORDER BY id ASC LIMIT 1",
                        (topic_id.lower(), f"%{topic_id.lower()}%")
                    ).fetchone()
                    if row:
                        target_concept = row["concept_id"]
                    conn.close()
                except Exception:
                    pass
        if not target_concept:
            target_concept = "EC_01" if (not topic_id or "circuit" in str(topic_id).lower() or "electric" in str(topic_id).lower()) else "CONCEPT_01"
        # 1b. Concept Progression for NEXT
        if interp.goal == ConversationalGoal.NEXT:
            try:
                from backend.core.curriculum_service import curriculum_service
                next_c = curriculum_service.get_next_concept(target_concept, book_id=book_id or "39")
                if next_c:
                    old_concept = target_concept
                    target_concept = next_c.concept_id
                    interp.concept_id = next_c.concept_id
                    try:
                        from backend.core.active_context import active_context_store
                        active_context_store.update_concept(student_id, next_c.concept_id, next_c.title)
                    except Exception:
                        pass
                    try:
                        state = curriculum_service.get_tutoring_state(student_id, session_id)
                        completed = list(set(state.get("completed_concepts", []) + [old_concept]))
                        curriculum_service.update_tutoring_state(student_id, session_id, {
                            "current_concept_id": next_c.concept_id,
                            "teaching_stage": "INTRODUCE",
                            "completed_concepts": completed
                        })
                    except Exception:
                        pass
            except Exception as e:
                print(f"⚠️ Concept progression error: {e}")
        understanding_ms = (time.perf_counter() - t_und_0) * 1000

        # 2. State Before
        state_before = self.brain.get_concept_state(student_id, target_concept)
        state_before["micro_skills"] = self.brain.get_micro_skills(student_id, target_concept)

        # 3. Prerequisites & Gaps
        prerequisites = self.kg.get_prerequisites(target_concept)
        prereq_gaps = []
        for p in prerequisites:
            p_state = self.brain.get_concept_state(student_id, p)
            if p_state.get("mastery_score", 0.0) < 70.0:
                prereq_gaps.append(p)

        # 4. Retrieval phase: RAG Knowledge Retrieval (Retrieval Planner Governed)
        t_ret_0 = time.perf_counter()
        retrieved_chunks = []
        active_retriever = retriever or self.get_retriever_for_pack(
            knowledge_pack_id=knowledge_pack_id,
            book_id=book_id,
            topic_id=topic_id
        )

        if active_retriever and (ret_plan.get("should_retrieve", True) or interp.goal in [ConversationalGoal.NEXT, ConversationalGoal.EXPLAIN_ACTIVITY, ConversationalGoal.SOLVE_PROBLEM]):
            search_query = user_message
            if interp.goal == ConversationalGoal.NEXT:
                search_query = target_concept
            try:
                retrieved_chunks = active_retriever.retrieve(
                    query=search_query,
                    top_k=ret_plan.get("top_k", 2),
                    active_concept_id=target_concept,
                    prerequisite_gaps=prereq_gaps
                )
            except Exception as e:
                print(f"⚠️ Retrieval error in conversational turn: {e}")
        retrieval_ms = (time.perf_counter() - t_ret_0) * 1000

        # 5. Evidence Extraction phase
        t_evi_0 = time.perf_counter()
        evidence = self.evidence_engine.evaluate_conversational_turn(
            student_id=student_id,
            session_id=session_id,
            concept_id=target_concept,
            user_message=user_message,
            intent=intent_res.intent.value,
            confidence=intent_res.confidence,
            detected_formulas=intent_res.detected_formulas,
            detected_keywords=intent_res.detected_keywords
        )
        evidence_ms = (time.perf_counter() - t_evi_0) * 1000

        # 6. Student Brain Update phase
        t_brn_0 = time.perf_counter()
        state_after = self.brain.apply_evidence(evidence, timestamp=now_dt)
        brain_ms = (time.perf_counter() - t_brn_0) * 1000

        # 7. Diagnosis & Pedagogical Arbitration (Governor Decision phase)
        t_gov_0 = time.perf_counter()
        diagnosis = self.diagnostic.diagnose(evidence, state_after, student_id)
        directive = self.pedagogy.arbitrate(diagnosis, state_after)

        # Specialize directive based on Conversational Goal & Intent
        if "MISCONCEPTION" in getattr(evidence, "signal_type", ""):
            directive.strategy = "SOCRATIC_COUNTEREXAMPLE"
            directive.scaffolding_level = "HIGH"
        elif intent_res.intent == IntentType.HINT_REQUEST:
            directive.strategy = "COGNITIVE_LOAD_REDUCTION"
            directive.scaffolding_level = "HIGH"
        elif interp.goal in [ConversationalGoal.DEFINITION, ConversationalGoal.DIRECT_ANSWER_DEMAND, ConversationalGoal.DIRECT_TEACHING, ConversationalGoal.NEXT, ConversationalGoal.REPEAT, ConversationalGoal.EXPLAIN_CONCEPT]:
            directive.strategy = "FOUNDATIONAL_EXPLANATION"
            directive.scaffolding_level = "LOW"
        elif interp.goal == ConversationalGoal.AFFIRMATION_OKAY:
            directive.strategy = "CHECK_UNDERSTANDING"
            directive.scaffolding_level = "LOW"
        elif interp.goal == ConversationalGoal.EXPLAIN_ACTIVITY:
            directive.strategy = "EXPLAIN_ACTIVITY"
            directive.scaffolding_level = "LOW"
        elif interp.goal == ConversationalGoal.SOLVE_PROBLEM:
            directive.strategy = "SOLVE_PROBLEM"
            directive.scaffolding_level = "LOW"
        elif interp.goal == ConversationalGoal.SIMPLER_EXPLANATION:
            directive.strategy = "SIMPLER_EXPLANATION"
            directive.scaffolding_level = "MODERATE"
        elif interp.goal == ConversationalGoal.STUDENT_UNCERTAIN:
            directive.strategy = "FOUNDATIONAL_EXPLANATION"
            directive.scaffolding_level = "MODERATE"
        elif interp.goal in [ConversationalGoal.CURRICULUM_OVERVIEW, ConversationalGoal.SYLLABUS_ALIGNMENT]:
            directive.strategy = "CURRICULUM_OVERVIEW"
            directive.scaffolding_level = "LOW"
        elif interp.goal == ConversationalGoal.SIMULATION_REQUEST:
            directive.strategy = "SIMULATION_EXPERIMENT"
        elif interp.goal == ConversationalGoal.QUIZ_REQUEST:
            directive.strategy = "DIAGNOSTIC_CHALLENGE"
        elif interp.goal in [ConversationalGoal.ANALOGY_REQUEST, ConversationalGoal.CONCRETE_EXAMPLE]:
            directive.strategy = "FOUNDATIONAL_EXPLANATION"
        elif intent_res.intent == IntentType.CONFUSION_SIGNAL:
            directive.strategy = "RETEACH_PREREQUISITE"
            directive.scaffolding_level = "HIGH"
        elif intent_res.intent == IntentType.QUESTION_INQUIRY:
            directive.strategy = "FOUNDATIONAL_EXPLANATION"
            directive.scaffolding_level = "MODERATE"
        elif intent_res.intent == IntentType.SELF_ASSESSMENT_CLAIM:
            directive.strategy = "VERIFY_THINKING_PATH"
            directive.scaffolding_level = "LOW"
        elif intent_res.intent == IntentType.STEP_VERIFICATION:
            directive.strategy = "VERIFY_CALCULATION"
        elif intent_res.intent == IntentType.CONCEPTUAL_EXPLANATION:
            directive.strategy = "DEMAND_DEEP_EXPLANATION"
        governor_ms = (time.perf_counter() - t_gov_0) * 1000

        # 8. Response Planning phase
        t_plan_0 = time.perf_counter()
        affective_state = self.dialogue_manager.detect_affective_state(user_message)
        dialogue_role = self.dialogue_manager.determine_dialogue_role(
            affective_state=affective_state,
            pedagogical_strategy=directive.strategy,
            student_mastery=float(state_after.get("mastery_score", 0.0))
        )

        # Recall relevant memories from MCP scoped to active learning domain
        recalled_memories = []
        try:
            tag_filter = None
            if target_concept.startswith("EC") or "circuit" in str(topic_id or "").lower() or "electr" in str(topic_id or "").lower():
                tag_filter = ["circuit_simulation", "user", "assistant"]
            elif target_concept.startswith("MATT") or "matter" in str(topic_id or "").lower():
                tag_filter = ["particle_kinetics", "matter_simulation", "user", "assistant"]
            elif target_concept.startswith("OPT") or "optic" in str(topic_id or "").lower():
                tag_filter = ["ray_optics", "user", "assistant"]
            elif target_concept.startswith("MAG") or "magnet" in str(topic_id or "").lower():
                tag_filter = ["lorentz_field", "user", "assistant"]
            else:
                tag_filter = ["user", "assistant"]

            recalled_memories = self.mcp.recall(
                student_id=student_id,
                query=user_message,
                memory_types=[MemoryType.PROCEDURAL_LAB.value, MemoryType.EPISODIC_CONSOLIDATED.value],
                limit=3,
                concept_id=target_concept,
                tag_filter=tag_filter,
                require_query_match=True
            )
        except Exception as e:
            print(f"⚠️ MCP recall error: {e}")

        coach_svc = coach or CoachService()
        concept_info = self.kg.concepts_data.get(target_concept, {})
        concept_name = concept_info.get("name")
        if not concept_name or concept_name == target_concept:
            try:
                conn = self._get_connection()
                row = conn.execute("SELECT label FROM dynamic_nodes WHERE concept_id = ? LIMIT 1", (target_concept,)).fetchone()
                if row and row["label"]:
                    concept_name = row["label"]
                conn.close()
            except Exception:
                pass
        concept_name = concept_name or target_concept
        citations_payload = [c.to_citation_dict() for c in retrieved_chunks]
        citation_str = (
            retrieved_chunks[0].citation
            if retrieved_chunks and hasattr(retrieved_chunks[0], "citation") and retrieved_chunks[0].citation
            else None
        )

        # Retrieve canonical mental model anchor from Knowledge Graph
        mental_model_anchor = coach_svc.deterministic_provider.ANALOGIES.get(
            target_concept,
            coach_svc.deterministic_provider.ANALOGIES.get(
                concept_name, f"Let's examine the foundational principles of {concept_name} in {topic_label or subject or 'this topic'}."
            )
        )
        response_planning_ms = (time.perf_counter() - t_plan_0) * 1000

        t_deterministic_ms = (time.perf_counter() - t0) * 1000

        # Determine Authoritative Teaching Move
        teaching_move = "TARGETED_QUESTION"
        if interp.goal in [ConversationalGoal.DIRECT_TEACHING, ConversationalGoal.STUDENT_UNCERTAIN, ConversationalGoal.NEXT, ConversationalGoal.REPEAT, ConversationalGoal.EXPLAIN_CONCEPT]:
            teaching_move = "FOUNDATIONAL_EXPLANATION"
        elif interp.goal == ConversationalGoal.AFFIRMATION_OKAY:
            teaching_move = "CHECK_UNDERSTANDING"
        elif interp.goal == ConversationalGoal.EXPLAIN_ACTIVITY:
            teaching_move = "EXPLAIN_ACTIVITY"
        elif interp.goal == ConversationalGoal.SOLVE_PROBLEM:
            teaching_move = "SOLVE_PROBLEM"
        elif interp.goal == ConversationalGoal.SIMPLER_EXPLANATION:
            teaching_move = "SIMPLER_EXPLANATION"
        elif interp.goal in [ConversationalGoal.CURRICULUM_OVERVIEW, ConversationalGoal.SYLLABUS_ALIGNMENT]:
            teaching_move = "ROADMAP_OVERVIEW"
        elif interp.goal == ConversationalGoal.SIMULATION_REQUEST or (interp.cross_system_action and interp.cross_system_action.get("action_type") == "SUGGEST_ACTIVITY"):
            teaching_move = "SUGGEST_ACTIVITY"
        elif interp.goal == ConversationalGoal.ACTIVITY_DECLINED:
            teaching_move = "ACTIVITY_DECLINED"
        elif interp.goal == ConversationalGoal.UNSUPPORTED_CAPABILITY_REQUEST:
            teaching_move = "UNSUPPORTED_CAPABILITY"
        elif interp.goal in [ConversationalGoal.CAUSAL_EXPLANATION, ConversationalGoal.DERIVATION_REQUEST]:
            teaching_move = "CAUSAL_MECHANISM"
        elif interp.goal in [ConversationalGoal.DEFINITION, ConversationalGoal.DIRECT_ANSWER_DEMAND]:
            teaching_move = "DIRECT_ANSWER"
        elif "MISCONCEPTION" in getattr(evidence, "signal_type", ""):
            teaching_move = "MISCONCEPTION_CORRECTION"
        elif interp.goal in [ConversationalGoal.ANALOGY_REQUEST, ConversationalGoal.CONCRETE_EXAMPLE]:
            teaching_move = "ANALOGY"
        elif interp.goal in [ConversationalGoal.PRACTICE_REQUEST, ConversationalGoal.QUIZ_REQUEST]:
            teaching_move = "GUIDED_PRACTICE"
        elif interp.goal == ConversationalGoal.CLOSURE_OR_THANKS:
            teaching_move = "INDEPENDENT_CHOICE"

        # Update Active Context Store with teaching state
        try:
            from backend.core.active_context import active_context_store
            active_context_store.update_teaching_state(student_id, {
                "current_move": teaching_move,
                "strategy": directive.strategy,
                "scaffolding_level": directive.scaffolding_level,
                "concept_id": target_concept,
                "updated_at": now
            })
            if interp.cross_system_action and interp.cross_system_action.get("action_type") == "SUGGEST_ACTIVITY":
                active_context_store.set_suggested_activity(student_id, interp.cross_system_action)
            elif interp.goal == ConversationalGoal.ACTIVITY_DECLINED:
                active_context_store.update_activity_status(student_id, "DECLINED")
        except Exception as e:
            print(f"⚠️ ActiveContext update error: {e}")

        # Emit Stage 1 Pedagogical Grounding Event (< 30ms)
        stage1_payload = {
            "teaching_move": teaching_move,
            "decision_id": decision_id,
            "cycle_id": cycle_id,
            "concept_id": target_concept,
            "concept_name": concept_name,
            "intent": intent_res.intent.value,
            "dialogue_role": dialogue_role.value,
            "affective_state": affective_state.value,
            "recalled_memories": [m["content"] for m in recalled_memories],
            "pedagogical_strategy": directive.strategy,
            "scaffolding_level": directive.scaffolding_level,
            "mastery_score": state_after.get("mastery_score", 0.0),
            "mental_model_anchor": mental_model_anchor,
            "citation": citation_str,
            "citations": citations_payload,
            "cross_system_action": interp.cross_system_action,
            "resolved_references": interp.resolved_references,
            "representation_mode": interp.response_mode.value,
            "conversational_goal": interp.goal.value,
            "deterministic_ms": round(t_deterministic_ms, 2)
        }
        yield {
            "type": "stage1_grounding",
            "payload": stage1_payload
        }

        # Stage 2: Socratic Token Generation
        rag_context_str = None
        if active_retriever and retrieved_chunks:
            try:
                rag_context_str = active_retriever.format_rag_context_for_prompt(
                    retrieved_chunks, max_tokens=250, include_provenance=True
                )
            except Exception:
                rag_context_str = None

        t_llm_start = time.perf_counter()
        ttft_ms = 0.0
        token_count = 0
        token_chunks = []
        is_zero_llm = False

        # Check Zero-LLM Candidate (Gratitude or simple closure)
        clean_ans = user_message.strip().lower()
        if re.search(r"\b(thank you|thanks|that helped|makes sense now|got it now|goodbye|bye)\b", clean_ans):
            is_zero_llm = True

        if is_zero_llm:
            token_stream = iter(["You're very welcome! Keep exploring and asking great questions. Whenever you're ready, let's continue!"])
        else:
            token_stream = coach_svc.generate_stream(
                directive=directive,
                concept_name=concept_name,
                student_answer=user_message,
                rag_context=rag_context_str,
                retrieved_chunks=retrieved_chunks,
                circuit_state=circuit_state,
                recalled_memories=recalled_memories,
                dialogue_role=dialogue_role.value,
                interp=interp,
                conv_ctx=conv_ctx,
                subject=subject,
                topic_label=topic_label
            )

        for token in token_stream:
            if token_count == 0:
                ttft_ms = (time.perf_counter() - t_llm_start) * 1000
            token_count += 1
            token_chunks.append(token)
            yield {
                "type": "token",
                "payload": {"token": token}
            }

        coach_response_text = "".join(token_chunks)

        # Append authoritative citation if genuinely relevant to the conversation
        if citation_str and citation_str not in coach_response_text:
            query_lower = user_message.lower()
            resp_lower = coach_response_text.lower()
            cite_lower = citation_str.lower()

            # Check subject mismatch (e.g. physics citation on a math/geometry inquiry)
            math_terms = ["math", "maths", "geometry", "quadrilateral", "polygon", "triangle", "parallelogram", "rhombus", "square"]
            physics_terms = ["physics", "electricity", "circuit", "resistor", "ohm", "voltage", "current", "optics", "light", "mirror", "lens"]

            is_mismatch = False
            if any(term in query_lower for term in math_terms) and not any(term in query_lower for term in physics_terms):
                if any(p_term in cite_lower for p_term in ["physics", "science", "electricity", "circuit", "optics"]):
                    is_mismatch = True

            # If user message or response has zero relation to electricity/physics
            if not is_mismatch and "electricity" in cite_lower:
                if not any(k in query_lower or k in resp_lower for k in ["electric", "circuit", "current", "voltage", "charge", "resistor", "ohm", "power", "joule"]):
                    is_mismatch = True

            if not is_mismatch:
                cite_token = f"\n\n📖 Reference: {citation_str}"
                coach_response_text += cite_token
                yield {
                    "type": "token",
                    "payload": {"token": cite_token}
                }

        # Validate Socratic Shield
        shield_passed = coach_svc.validate_socratic_shield(coach_response_text, forbidden_answers=[])
        if not shield_passed:
            coach_response_text = coach_svc.enforce_socratic_shield(
                coach_response_text, directive, concept_name, forbidden_answers=[]
            )

        # Finalize turn through Conversational Intelligence Engine (Validation & Context Persistence)
        coach_response_text, is_valid, violations = conversational_engine.finalize_turn_output(
            ctx=conv_ctx,
            interp=interp,
            assistant_response=coach_response_text,
            retrieved_chunks=retrieved_chunks
        )

        # Store Assistant Response into MCP Short-Term Episodic Buffer
        try:
            self.mcp.remember(
                student_id=student_id,
                memory_type=MemoryType.EPISODIC_SHORT.value,
                content=coach_response_text,
                key_tag="assistant",
                session_id=session_id,
                metadata={"role": dialogue_role.value, "strategy": directive.strategy}
            )
        except Exception as e:
            print(f"⚠️ MCP assistant memory store error: {e}")

        # Assemble Decision Record & Machine-Readable Trace
        user_msg_id = f"msg_{uuid.uuid4().hex[:12]}"
        asst_msg_id = f"msg_{uuid.uuid4().hex[:12]}"

        governor_rationale = [
            f"Classified conversational intent as '{intent_res.intent.value}' (confidence {intent_res.confidence:.2f}).",
            f"Target concept: '{target_concept}'. Detected formulas: {intent_res.detected_formulas}.",
            f"Retrieved {len(retrieved_chunks)} authoritative curriculum passages via Hybrid RAG.",
            f"Emitted evidence signal '{evidence.signal_type}' with strength {evidence.strength:.2f}.",
            f"Pedagogical directive: '{directive.strategy}' (scaffolding: {directive.scaffolding_level}).",
            f"Socratic shield audit: {'PASSED' if shield_passed else 'FLAGGED'}."
        ]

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
            "concept_id": target_concept,
            "observation": {
                "interaction_type": "SOCRATIC_CHAT",
                "user_message": user_message,
                "intent": intent_res.intent.value,
                "detected_formulas": intent_res.detected_formulas,
                "detected_keywords": intent_res.detected_keywords
            },
            "evidence": evidence.to_dict(),
            "state_before": self._format_state_summary(state_before),
            "state_after": self._format_state_summary(state_after),
            "knowledge_graph_context": {
                "concept_id": target_concept,
                "prerequisites": prerequisites,
                "prerequisite_gaps": prereq_gaps,
                "successors": self.kg.get_successors(target_concept)
            },
            "rag_context": {
                "retrieved_count": len(retrieved_chunks),
                "citations": citations_payload
            },
            "citations": [c.citation for c in retrieved_chunks if hasattr(c, "citation") and c.citation],
            "diagnosis": diagnosis.to_dict(),
            "governor_rationale": governor_rationale,
            "intervention": directive.to_dict(),
            "coach_response": coach_response_text,
            "cross_system_action": interp.cross_system_action,
            "resolved_references": interp.resolved_references,
            "representation_mode": interp.response_mode.value,
            "conversational_goal": interp.goal.value,
            "shield_passed": shield_passed,
            "learner_outcome": "SOCRATIC_TURN_COMPLETED"
        }

        total_turn_ms = (time.perf_counter() - t0) * 1000
        llm_generation_ms = (time.perf_counter() - t_llm_start) * 1000
        total_response_ms = total_turn_ms
        gen_duration_s = max(0.001, (time.perf_counter() - t_llm_start))
        tps = token_count / gen_duration_s

        telemetry_payload = {
            "deterministic_ms": round(t_deterministic_ms, 2),
            "understanding_ms": round(understanding_ms, 2),
            "retrieval_ms": round(retrieval_ms, 2),
            "evidence_ms": round(evidence_ms, 2),
            "brain_ms": round(brain_ms, 2),
            "governor_ms": round(governor_ms, 2),
            "response_planning_ms": round(response_planning_ms, 2),
            "llm_ttft_ms": round(ttft_ms, 2),
            "llm_generation_ms": round(llm_generation_ms, 2),
            "total_response_ms": round(total_response_ms, 2),
            "total_turn_ms": round(total_turn_ms, 2),
            "ttft_ms": round(ttft_ms, 2),
            "token_count": token_count,
            "tokens_per_second": round(tps, 2),
            "llm_bypassed": is_zero_llm
        }
        decision_trace["telemetry"] = telemetry_payload

        # Atomic Persistence to SQLite in a Single Transaction
        self._persist_conversational_turn_atomic(
            user_msg_id=user_msg_id,
            asst_msg_id=asst_msg_id,
            session_id=session_id,
            student_id=student_id,
            concept_id=target_concept,
            user_message=user_message,
            coach_response=coach_response_text,
            intent=intent_res.intent.value,
            citations_payload=citations_payload,
            decision_record=decision_record,
            decision_trace=decision_trace,
            timestamp=now_dt
        )

        # Yield Stage 3 Done Event
        yield {
            "type": "done",
            "payload": {
                "status": "completed",
                "coach_response": coach_response_text,
                "decision_trace": decision_trace,
                "telemetry": telemetry_payload
            }
        }

    def process_conversational_turn(
        self,
        student_id: int,
        user_message: str,
        session_id: Optional[str] = None,
        concept_id: Optional[str] = None,
        retriever: Optional[Any] = None,
        coach: Optional[Any] = None,
        timestamp: Optional[datetime] = None,
        circuit_state: Optional[Dict[str, Any]] = None,
        topic_id: Optional[str] = None,
        knowledge_pack_id: Optional[str] = None,
        subject: Optional[str] = None,
        topic_label: Optional[str] = None,
        book_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Processes a conversational turn through the authoritative closed-loop Governor pipeline:
        1. Classify student conversational intent (IntentType, detected formulas, keywords).
        2. RAG Knowledge Retrieval against SQLite .pkg store with exact citations.
        3. Conversational Evidence Engine evaluation (detects misconceptions / validates conceptual models).
        4. Student Brain update (conservative calibrated delta <= 0.10).
        5. Diagnostic Engine & Pedagogy arbitration for tailored Socratic strategy.
        6. Dialogue synthesis via CoachService adhering to the Socratic Shield.
        7. Atomic decision trace logging to governor_decisions and chat_history persistence.
        """
        trace = None
        for event in self.process_conversational_turn_stream(
            student_id=student_id,
            user_message=user_message,
            session_id=session_id,
            concept_id=concept_id,
            retriever=retriever,
            coach=coach,
            timestamp=timestamp,
            circuit_state=circuit_state,
            topic_id=topic_id,
            knowledge_pack_id=knowledge_pack_id,
            subject=subject,
            topic_label=topic_label,
            book_id=book_id
        ):
            if event["type"] == "done":
                trace = event["payload"]["decision_trace"]
        return trace or {}
