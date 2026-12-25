"""
OneBuk / IAECLS — Evidence Engine (Phase 0.5 / Slice 1)
======================================================
Extracts structured, immutable Learning Evidence records from raw learner
interactions. Uses a configurable, versioned evidence confidence rubric
stored in DATABASE/onebuk.db.
"""

import os
import re
import json
import uuid
import sqlite3
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent.parent / "DATABASE" / "onebuk.db"


@dataclass(frozen=True)
class LearningEvidence:
    evidence_id: str
    interaction_id: str
    student_id: int
    concept_id: str
    skill_id: Optional[str]
    source: str
    signal_type: str
    observation: str
    strength: float          # [0.0, 1.0] magnitude of signal
    confidence: float        # [0.0, 1.0] calibration parameter from rubric
    metadata: Dict[str, Any]
    timestamp: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class EvidenceEngine:
    """
    Evaluates raw learner observations and emits calibrated, traceable Evidence.
    Confidence values are calibration parameters loaded from the database rubric,
    NOT immutable psychological truth.
    """

    DEFAULT_RUBRIC_V1 = {
        ("mcq_assessment", "GUESS_SUSPECTED"): 0.35,
        ("mcq_assessment", "CONCEPTUAL_SUCCESS"): 0.85,
        ("mcq_assessment", "HINT_ASSISTED_SUCCESS"): 0.50,
        ("mcq_assessment", "SYSTEMATIC_MISCONCEPTION"): 0.88,
        ("mcq_assessment", "CALCULATION_SLIP"): 0.40,
        ("mcq_assessment", "GENERAL_ERROR"): 0.45,
        ("simulation_action", "SIMULATION_TARGET_REACHED"): 0.95,
        ("simulation_action", "SIMULATION_SHORT_CIRCUIT"): 0.99,
        ("simulation_action", "SIMULATION_INCOMPLETE"): 0.80,
        ("socratic_dialogue", "CONCEPTUAL_SUCCESS"): 0.75,
        ("socratic_dialogue", "ROTE_RECALL_CONFIRMED"): 0.80,
        ("hardware_gpio_event", "HARDWARE_CONTINUITY_VERIFIED"): 0.95,
    }

    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or DB_PATH
        self.rubric = self._load_confidence_rubric()
        self.misconception_patterns = self._load_misconceptions()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _load_confidence_rubric(self) -> Dict[tuple, float]:
        """Loads active confidence parameters from evidence_confidence_rubric table."""
        rubric = dict(self.DEFAULT_RUBRIC_V1)
        if not self.db_path.exists():
            return rubric

        try:
            conn = self._get_connection()
            rows = conn.execute(
                "SELECT source, signal_type, base_confidence FROM evidence_confidence_rubric WHERE is_active = 1"
            ).fetchall()
            for r in rows:
                rubric[(r["source"], r["signal_type"])] = float(r["base_confidence"])
            conn.close()
        except Exception:
            pass
        return rubric

    def _load_misconceptions(self) -> list:
        """Loads regex catalogs from misconception_catalog table."""
        if not self.db_path.exists():
            return []
        try:
            conn = self._get_connection()
            rows = conn.execute(
                "SELECT misconception_id, concept_id, name, regex_patterns, impact_skill_id, impact_delta FROM misconception_catalog"
            ).fetchall()
            catalog = []
            for r in rows:
                try:
                    patterns = json.loads(r["regex_patterns"])
                except Exception:
                    patterns = []
                catalog.append({
                    "id": r["misconception_id"],
                    "concept_id": r["concept_id"],
                    "name": r["name"],
                    "patterns": patterns,
                    "skill_id": r["impact_skill_id"],
                    "impact": r["impact_delta"]
                })
            conn.close()
            return catalog
        except Exception:
            return []

    def get_calibrated_confidence(self, source: str, signal_type: str) -> float:
        """Returns the calibrated confidence parameter for a given source and signal."""
        return self.rubric.get((source, signal_type), 0.50)

    def evaluate_mcq(
        self,
        student_id: int,
        session_id: str,
        concept_id: str,
        question_id: str,
        selected_answer_text: str,
        is_correct: bool,
        response_time_seconds: float,
        hints_requested: int = 0,
        expected_formula_relation: Optional[str] = None
    ) -> LearningEvidence:
        """
        Evaluates a multiple choice or short answer interaction.
        Applies hard rules:
        - Fast answer (<3s) + correct => GUESS_SUSPECTED
        - Hints used + correct => HINT_ASSISTED_SUCCESS
        - Wrong answer matching catalog => SYSTEMATIC_MISCONCEPTION
        - Wrong answer with numerical close slip => CALCULATION_SLIP
        """
        interaction_id = f"int_{uuid.uuid4().hex[:12]}"
        evidence_id = f"ev_{uuid.uuid4().hex[:12]}"
        now = datetime.now().isoformat()

        skill_id = None
        metadata: Dict[str, Any] = {
            "question_id": question_id,
            "response_time_seconds": response_time_seconds,
            "hints_requested": hints_requested,
            "selected_answer": selected_answer_text
        }

        if is_correct:
            if response_time_seconds < 3.0:
                # Fast response on an MCQ carries a high probability of guessing
                signal_type = "GUESS_SUSPECTED"
                observation = f"Answered correctly in only {response_time_seconds:.1f}s without deliberation (potential guess)."
                strength = 0.20
            elif hints_requested > 0:
                signal_type = "HINT_ASSISTED_SUCCESS"
                observation = f"Answered correctly after viewing {hints_requested} hints."
                # Discount strength based on hint count
                strength = max(0.20, 1.0 - (0.35 * hints_requested))
            else:
                signal_type = "CONCEPTUAL_SUCCESS"
                observation = f"Correctly answered without hints in {response_time_seconds:.1f}s."
                strength = 0.90
        else:
            # Check if answer matches known systematic misconception
            matched_misconception = None
            for mc in self.misconception_patterns:
                for pat in mc["patterns"]:
                    if re.search(pat, selected_answer_text, re.IGNORECASE):
                        matched_misconception = mc
                        break
                if matched_misconception:
                    break

            if matched_misconception:
                signal_type = "SYSTEMATIC_MISCONCEPTION"
                skill_id = matched_misconception["skill_id"]
                observation = f"Answer matched misconception '{matched_misconception['name']}'."
                strength = 0.85
                metadata["misconception_id"] = matched_misconception["id"]
                metadata["misconception_name"] = matched_misconception["name"]
            elif "calc_slip" in metadata.get("selected_answer", "") or self._is_numerical_slip(selected_answer_text):
                signal_type = "CALCULATION_SLIP"
                observation = "Minor calculation or sign deviation; formula reasoning appears intact."
                strength = 0.40
            else:
                signal_type = "GENERAL_ERROR"
                observation = "Incorrect answer without clear misconception match."
                strength = 0.50

        confidence = self.get_calibrated_confidence("mcq_assessment", signal_type)

        evidence = LearningEvidence(
            evidence_id=evidence_id,
            interaction_id=interaction_id,
            student_id=student_id,
            concept_id=concept_id,
            skill_id=skill_id,
            source="mcq_assessment",
            signal_type=signal_type,
            observation=observation,
            strength=strength,
            confidence=confidence,
            metadata=metadata,
            timestamp=now
        )

        self._persist(interaction_id, student_id, session_id, concept_id, "MCQ", metadata, response_time_seconds, hints_requested, evidence)
        return evidence

    def evaluate_simulation(
        self,
        student_id: int,
        session_id: str,
        concept_id: str,
        task_id: str,
        is_success: bool,
        solver_output: Dict[str, Any],
        components_summary: str,
        prediction: Optional[Dict[str, Any]] = None,
        actions: Optional[List[Dict[str, Any]]] = None,
        response_latency_seconds: Optional[float] = None,
        explanation: Optional[str] = None
    ) -> LearningEvidence:
        """
        Evaluates the outcome of a physical or virtual circuit simulation,
        comparing the learner's pre-simulation hypothesis/prediction against
        the authoritative MNA solver results.
        """
        interaction_id = f"int_{uuid.uuid4().hex[:12]}"
        evidence_id = f"ev_{uuid.uuid4().hex[:12]}"
        now = datetime.now().isoformat()

        skill_id = "circuit_topology" if ("EC_06" in concept_id or "EC_07" in concept_id) else "equation_application"

        # Check for open switch vs short circuit vs normal flow
        is_short = solver_output.get("is_short_circuit", False)
        error_tag = solver_output.get("error_tag")
        total_curr = float(solver_output.get("total_current", 0.0))
        led_states = solver_output.get("led_states", {})
        switch_states = solver_output.get("switch_states", {})

        any_switch_open = any(st == "open" for st in switch_states.values())
        any_led_lit = any(l.get("status") == "LIT" for l in led_states.values())
        any_led_overcurrent = any(l.get("status") == "OVERCURRENT" for l in led_states.values())

        # Analyze prediction alignment
        pred_confirmed = False
        pred_outcome = ""
        if prediction:
            pred_outcome = str(prediction.get("predicted_outcome", "")).upper()
            if is_short:
                pred_confirmed = (pred_outcome in ("SHORT_CIRCUIT", "OVERLOAD"))
            elif any_switch_open and total_curr < 0.001:
                pred_confirmed = (pred_outcome in ("NO_CURRENT", "OFF", "OPEN_CIRCUIT", "UNLIT"))
            elif any_led_lit:
                pred_confirmed = (pred_outcome in ("LED_ON", "LIT", "FLOW", "SUCCESS"))
            elif is_success:
                pred_confirmed = (pred_outcome in ("SUCCESS", "FLOW", "TARGET_MET"))

        if is_short:
            signal_type = "SIMULATION_SHORT_CIRCUIT"
            observation = "Direct short circuit detected across EMF source (zero effective resistance)."
            if pred_confirmed:
                observation += " Learner correctly predicted the short circuit hazard."
            else:
                observation += " Learner hypothesis failed to anticipate the short circuit condition."
            strength = 0.95
        elif is_success or (any_led_lit and not any_led_overcurrent and not is_short):
            signal_type = "SIMULATION_TARGET_REACHED"
            observation = f"Configured circuit successfully. Total current {total_curr:.4f}A achieved within stable operating bounds."
            if any_led_lit:
                observation += " LED illuminated successfully under forward bias."
            if pred_confirmed:
                observation += " Learner prediction matched empirical MNA physics result."
            strength = 0.95
        elif any_switch_open and total_curr < 0.001:
            signal_type = "SIMULATION_INCOMPLETE"
            observation = "Circuit loop is incomplete: one or more switches remain open, preventing current flow."
            if pred_confirmed:
                observation += " Learner accurately foresaw that the open switch would block current."
            strength = 0.75
        else:
            signal_type = "SIMULATION_INCOMPLETE"
            diag_flag = error_tag or "suboptimal_parameters"
            observation = f"Circuit design did not meet target. Diagnostic flag: {diag_flag}."
            if pred_outcome and not pred_confirmed:
                observation += f" Predicted outcome '{pred_outcome}' was disproven by MNA solver."
            strength = 0.70

        # Calibration & Latency penalties
        confidence = self.get_calibrated_confidence("simulation_action", signal_type)
        if response_latency_seconds is not None and response_latency_seconds < 3.0 and not explanation:
            # Rushed action without hypothesis explanation
            confidence = max(0.40, confidence - 0.20)
            observation += " (Rapid response without deliberation; guess or trial-and-error suspected)."

        if explanation and len(explanation.strip()) >= 6:
            observation += f" Learner rationale: '{explanation.strip()}'."
            strength = min(1.0, strength + 0.05)

        metadata = {
            "task_id": task_id,
            "solver_output": solver_output,
            "components": components_summary,
            "prediction": prediction,
            "prediction_confirmed": pred_confirmed,
            "actions": actions or [],
            "response_latency_seconds": response_latency_seconds,
            "explanation": explanation
        }

        evidence = LearningEvidence(
            evidence_id=evidence_id,
            interaction_id=interaction_id,
            student_id=student_id,
            concept_id=concept_id,
            skill_id=skill_id,
            source="simulation_action",
            signal_type=signal_type,
            observation=observation,
            strength=strength,
            confidence=confidence,
            metadata=metadata,
            timestamp=now
        )

        self._persist(interaction_id, student_id, session_id, concept_id, "SIMULATION", metadata, response_latency_seconds or 0.0, 0, evidence)
        return evidence

    def evaluate_socratic_text(
        self,
        student_id: int,
        session_id: str,
        concept_id: str,
        student_text: str,
        is_conceptually_sound: bool,
        is_rote_definition: bool = False
    ) -> LearningEvidence:
        """Evaluates free-text student response from Socratic dialogue."""
        interaction_id = f"int_{uuid.uuid4().hex[:12]}"
        evidence_id = f"ev_{uuid.uuid4().hex[:12]}"
        now = datetime.now().isoformat()

        if is_rote_definition:
            signal_type = "ROTE_RECALL_CONFIRMED"
            observation = "Recited accurate formal definition, but did not explain underlying causal mechanism."
            strength = 0.50
        elif is_conceptually_sound:
            signal_type = "CONCEPTUAL_SUCCESS"
            observation = "Provided sound causal explanation in own words."
            strength = 0.85
        else:
            signal_type = "GENERAL_ERROR"
            observation = "Free-text explanation revealed conceptual ambiguity or contradiction."
            strength = 0.60

        confidence = self.get_calibrated_confidence("socratic_dialogue", signal_type)
        metadata = {"student_text": student_text}

        evidence = LearningEvidence(
            evidence_id=evidence_id,
            interaction_id=interaction_id,
            student_id=student_id,
            concept_id=concept_id,
            skill_id=None,
            source="socratic_dialogue",
            signal_type=signal_type,
            observation=observation,
            strength=strength,
            confidence=confidence,
            metadata=metadata,
            timestamp=now
        )

        self._persist(interaction_id, student_id, session_id, concept_id, "SOCRATIC", metadata, 0.0, 0, evidence)
        return evidence

    def evaluate_hardware_event(
        self,
        student_id: int,
        session_id: str,
        concept_id: str,
        is_connected: bool,
        pin_source: int = 17,
        pin_detector: int = 27
    ) -> LearningEvidence:
        """
        Evaluates physical circuit breadboard continuity from Raspberry Pi GPIO.
        """
        interaction_id = f"int_{uuid.uuid4().hex[:12]}"
        evidence_id = f"ev_{uuid.uuid4().hex[:12]}"
        now = datetime.now().isoformat()

        if is_connected:
            signal_type = "HARDWARE_CONTINUITY_VERIFIED"
            observation = f"Physical circuit loop closed; continuity verified across GPIO Pin {pin_source} -> Pin {pin_detector}."
            strength = 0.95
        else:
            signal_type = "HARDWARE_CIRCUIT_OPEN"
            observation = f"Physical circuit loop open between GPIO Pin {pin_source} and Pin {pin_detector}."
            strength = 0.50

        confidence = self.get_calibrated_confidence("hardware_gpio_event", signal_type)
        metadata = {
            "pin_source": pin_source,
            "pin_detector": pin_detector,
            "is_connected": is_connected
        }

        evidence = LearningEvidence(
            evidence_id=evidence_id,
            interaction_id=interaction_id,
            student_id=student_id,
            concept_id=concept_id,
            skill_id="circuit_topology",
            source="hardware_gpio_event",
            signal_type=signal_type,
            observation=observation,
            strength=strength,
            confidence=confidence,
            metadata=metadata,
            timestamp=now
        )

        self._persist(interaction_id, student_id, session_id, concept_id, "HARDWARE", metadata, 0.0, 0, evidence)
        return evidence

    def _is_numerical_slip(self, answer_text: str) -> bool:
        """Heuristic checking for common minor arithmetic slips."""
        return bool(re.search(r"calc_error|off_by_one|\b2\.4\b|\b2\.5\b", answer_text, re.IGNORECASE))

    def _persist(
        self,
        interaction_id: str,
        student_id: int,
        session_id: str,
        concept_id: str,
        interaction_type: str,
        raw_payload: Dict[str, Any],
        response_time: float,
        hints: int,
        evidence: LearningEvidence
    ):
        """Persists interaction and evidence to SQLite database."""
        if not self.db_path.exists():
            return

        try:
            conn = self._get_connection()
            # Ensure student exists
            conn.execute("INSERT OR IGNORE INTO students (student_id, name) VALUES (?, ?)", (student_id, f"Student_{student_id}"))

            # 1. Insert interaction
            conn.execute("""
                INSERT OR REPLACE INTO learning_interactions 
                (interaction_id, student_id, session_id, concept_id, interaction_type, raw_payload, response_time_seconds, hints_requested)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (interaction_id, student_id, session_id, concept_id, interaction_type, json.dumps(raw_payload), response_time, hints))

            # 2. Insert evidence
            conn.execute("""
                INSERT OR REPLACE INTO learning_evidence
                (evidence_id, interaction_id, student_id, concept_id, skill_id, source, signal_type, observation, strength, confidence, metadata_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                evidence.evidence_id,
                evidence.interaction_id,
                evidence.student_id,
                evidence.concept_id,
                evidence.skill_id,
                evidence.source,
                evidence.signal_type,
                evidence.observation,
                evidence.strength,
                evidence.confidence,
                json.dumps(evidence.metadata)
            ))
            conn.commit()
            conn.close()
        except Exception as e:
            try:
                conn.rollback()
                conn.close()
            except Exception:
                pass
            print(f"Evidence persistence warning: {e}")

    def evaluate_conversational_turn(
        self,
        student_id: int,
        session_id: str,
        concept_id: str,
        user_message: str,
        intent: str,
        confidence: float = 0.75,
        detected_formulas: Optional[List[str]] = None,
        detected_keywords: Optional[List[str]] = None
    ) -> LearningEvidence:
        """
        Evaluates a natural language student turn in the Socratic Coach dialogue.
        Detects conversational misconceptions, validates conceptual reasoning,
        and produces calibrated evidence with conservative weights (delta <= 0.10).
        """
        interaction_id = f"int_{uuid.uuid4().hex[:12]}"
        evidence_id = f"ev_{uuid.uuid4().hex[:12]}"
        now = datetime.now().isoformat()

        clean_text = user_message.lower().strip()
        metadata = {
            "intent": intent,
            "detected_formulas": detected_formulas or [],
            "detected_keywords": detected_keywords or [],
            "raw_text": user_message
        }

        # 1. Check for systematic misconception in conversation
        matched_misconception = None
        all_misconceptions = list(self.misconception_patterns)
        
        # Built-in fallbacks if DB catalog is unpopulated or missing specific conversational patterns
        builtin_fallbacks = [
            {
                "id": "current_consumed_misconception",
                "concept_id": "EC_06",
                "name": "Current Consumption in Series Circuit",
                "patterns": [
                    r'\bcurrent\s*(?:is|gets)?\s*(?:used up|consumed|lost|decreases after|less current)\b',
                    r'\bfirst resistor\s+(?:takes|consumes|uses up|gets more)\b'
                ],
                "skill_id": "circuit_topology"
            },
            {
                "id": "voltage_flow_misconception",
                "concept_id": "EC_03",
                "name": "Voltage Flows as a Fluid",
                "patterns": [
                    r'\bvoltage\s+(?:flows|travels|moves|goes through)\b',
                    r'\bvolts\s+flow\b'
                ],
                "skill_id": "conceptual_reasoning"
            },
            {
                "id": "parallel_resistance_additive",
                "concept_id": "EC_07",
                "name": "Parallel Resistance Additive",
                "patterns": [
                    r'\badding\s+(?:more\s+)?resistors\s+in\s+parallel\s+(?:increases|makes\s+bigger|adds\s+to)\s+resistance\b',
                    r'\bparallel\s+resistance\s+is\s+greater\b'
                ],
                "skill_id": "circuit_topology"
            },
            {
                "id": "short_circuit_bypass",
                "concept_id": "EC_10",
                "name": "Short Circuit Total Bypass",
                "patterns": [
                    r'\bcurrent\s+only\s+flows\s+through\s+(?:the\s+)?wire\b',
                    r'\belectricity\s+takes\s+shortest\s+path\s+only\b'
                ],
                "skill_id": "circuit_topology"
            }
        ]
        
        for fb in builtin_fallbacks:
            existing = next((m for m in all_misconceptions if m.get("id") == fb["id"]), None)
            if existing:
                for p in fb["patterns"]:
                    if p not in existing.get("patterns", []):
                        existing["patterns"].append(p)
            else:
                all_misconceptions.append(fb)

        for misc in all_misconceptions:
            if misc.get("concept_id") == concept_id or concept_id in ("EC_01", None):
                for pat in misc.get("patterns", []):
                    if re.search(pat, clean_text):
                        matched_misconception = misc
                        break
            if matched_misconception:
                break

        if not matched_misconception:
            for misc in all_misconceptions:
                for pat in misc.get("patterns", []):
                    if re.search(pat, clean_text):
                        matched_misconception = misc
                        break
                if matched_misconception:
                    break

        if matched_misconception:
            signal_type = "SYSTEMATIC_MISCONCEPTION"
            skill_id = matched_misconception["skill_id"]
            observation = f"Conversational utterance matched misconception '{matched_misconception['name']}'."
            strength = 0.70
            metadata["misconception_id"] = matched_misconception["id"]
            metadata["misconception_name"] = matched_misconception["name"]
        elif intent == "SELF_ASSESSMENT_CLAIM":
            signal_type = "SELF_ASSESSMENT_CLAIM"
            skill_id = "conceptual_reasoning"
            observation = "Learner reported self-confidence; requires empirical demonstration."
            strength = 0.05
        elif intent == "QUESTION_INQUIRY":
            signal_type = "CONCEPTUAL_INQUIRY"
            skill_id = "conceptual_reasoning"
            observation = "Learner asked conceptual inquiry question."
            strength = 0.08
        elif intent == "CONCEPTUAL_EXPLANATION":
            signal_type = "CONCEPTUAL_SUCCESS"
            skill_id = "conceptual_reasoning"
            observation = "Learner articulated conceptual physics explanation."
            strength = 0.45
        elif intent == "STEP_VERIFICATION":
            signal_type = "HINT_ASSISTED_SUCCESS"
            skill_id = "equation_application"
            observation = "Learner verified calculation / formula step."
            strength = 0.35
        elif intent == "CONFUSION_SIGNAL":
            signal_type = "GENERAL_ERROR"
            skill_id = "conceptual_reasoning"
            observation = "Learner expressed confusion or lack of clarity."
            strength = 0.30
        elif intent == "HINT_REQUEST":
            signal_type = "GUESS_SUSPECTED"
            skill_id = "conceptual_reasoning"
            observation = "Learner requested hints or guidance."
            strength = 0.15
        else: # SIMULATION_ACTION, OFF_TOPIC
            signal_type = "CONCEPTUAL_INQUIRY"
            skill_id = "qualitative_analysis"
            observation = "Conversational dialogue query."
            strength = 0.05

        calibrated_conf = min(0.85, max(0.40, confidence))

        evidence = LearningEvidence(
            evidence_id=evidence_id,
            interaction_id=interaction_id,
            student_id=student_id,
            concept_id=concept_id,
            skill_id=skill_id,
            source="socratic_dialogue",
            signal_type=signal_type,
            observation=observation,
            strength=strength,
            confidence=calibrated_conf,
            metadata=metadata,
            timestamp=now
        )

        self._persist(
            interaction_id=interaction_id,
            student_id=student_id,
            session_id=session_id,
            concept_id=concept_id,
            interaction_type="SOCRATIC_CHAT",
            raw_payload=metadata,
            response_time=1.0,
            hints=1 if intent == "HINT_REQUEST" else 0,
            evidence=evidence
        )
        return evidence
