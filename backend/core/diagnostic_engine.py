"""
OneBuk / IAECLS — Diagnostic Engine (Phase 0.5 / Slice 1)
=========================================================
Synthesizes Evidence, Student Brain State, and Knowledge Graph DAG context
to determine WHY a student succeeded, slipped, or failed.
Categorizes:
- CONCEPT_MASTERED (Fluency across cognitive dimensions)
- SLIP (Calculation, sign, or transient typo; conceptual physics sound)
- SYSTEMATIC_MISCONCEPTION (Matches known diagnostic misconceptions)
- PREREQUISITE_GAP (Failure caused by foundational gap in DAG ancestors)
- ROTE_LEARNING_RISK (High definition recall, low application / transfer)
- COGNITIVE_OVERLOAD (High latency, repeated mistakes, hint dependency)
- GUESS_SUSPECTED (Fast correct response without deliberation)
- RETENTION_DECAY (Memory stability decayed after temporal gap)
"""

from typing import Dict, Any, Optional
from dataclasses import dataclass, asdict
from backend.core.evidence_engine import LearningEvidence
from backend.core.knowledge_graph import KnowledgeGraph
from backend.core.student_brain import StudentBrain


@dataclass
class DiagnosticResult:
    diagnosis_type: str
    concept_id: str
    root_cause_concept: str
    confidence: float
    is_blocking: bool
    explanation: str
    details: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class DiagnosticEngine:
    """
    Evaluates learning evidence against student cognitive state and prerequisite graph.
    """

    def __init__(self, knowledge_graph: KnowledgeGraph, student_brain: StudentBrain):
        self.kg = knowledge_graph
        self.brain = student_brain

    def diagnose(
        self,
        evidence: LearningEvidence,
        state_after: Dict[str, Any],
        student_id: int
    ) -> DiagnosticResult:
        """
        Synthesizes the diagnostic outcome for the current interaction.
        """
        concept_id = evidence.concept_id
        signal = evidence.signal_type
        mastery = float(state_after.get("mastery_score", 0.0))
        mistake_streak = int(state_after.get("mistake_streak", 0))
        memory_stability = float(state_after.get("memory_stability", 0.5))
        def_mastery = float(state_after.get("definition_mastery", 0.0))
        app_mastery = float(state_after.get("application_mastery", 0.0))
        attempts = int(state_after.get("attempt_count", 1))

        # 1. Check for Genuine Concept Mastery
        if mastery >= 80.0 and mistake_streak == 0 and signal in ("CONCEPTUAL_SUCCESS", "SIMULATION_TARGET_REACHED"):
            return DiagnosticResult(
                diagnosis_type="CONCEPT_MASTERED",
                concept_id=concept_id,
                root_cause_concept=concept_id,
                confidence=0.92,
                is_blocking=False,
                explanation=f"Student has demonstrated robust mastery of '{concept_id}' with high retention and accuracy.",
                details={"mastery_score": mastery, "attempts": attempts}
            )

        # 2. Check for Guessing
        if signal == "GUESS_SUSPECTED":
            return DiagnosticResult(
                diagnosis_type="GUESS_SUSPECTED",
                concept_id=concept_id,
                root_cause_concept=concept_id,
                confidence=evidence.confidence,
                is_blocking=False,
                explanation="Student answered unusually quickly (<3s) without problem-solving steps.",
                details={"latency": evidence.metadata.get("response_time_seconds")}
            )

        # 3. Check for Systematic Misconception
        if signal in ("SYSTEMATIC_MISCONCEPTION", "SIMULATION_SHORT_CIRCUIT"):
            misc_id = evidence.metadata.get("misconception_id", "systematic_misconception")
            misc_name = evidence.metadata.get("misconception_name", "Systematic Misconception")
            return DiagnosticResult(
                diagnosis_type="SYSTEMATIC_MISCONCEPTION",
                concept_id=concept_id,
                root_cause_concept=concept_id,
                confidence=evidence.confidence,
                is_blocking=True,
                explanation=f"Identified systematic misconception: '{misc_name}'.",
                details={"misconception_id": misc_id, "skill_id": evidence.skill_id}
            )

        # 4. Check for Calculation Slip / Transient Error
        if signal == "CALCULATION_SLIP":
            return DiagnosticResult(
                diagnosis_type="SLIP",
                concept_id=concept_id,
                root_cause_concept=concept_id,
                confidence=0.75,
                is_blocking=False,
                explanation="Minor numerical calculation or unit deviation; underlying conceptual understanding remains sound.",
                details={}
            )

        # 5. Check for Rote Learning Risk (High Recall, Low Application)
        if signal == "ROTE_RECALL_CONFIRMED" or (def_mastery >= 70.0 and app_mastery < 35.0 and attempts >= 2):
            return DiagnosticResult(
                diagnosis_type="ROTE_LEARNING_RISK",
                concept_id=concept_id,
                root_cause_concept=concept_id,
                confidence=0.82,
                is_blocking=True,
                explanation="Student demonstrates formal verbal recall, but struggles with conceptual application and transfer.",
                details={"definition_mastery": def_mastery, "application_mastery": app_mastery}
            )

        # 6. Check for Memory Decay / Retention Loss
        if memory_stability < 0.40 and attempts > 1:
            return DiagnosticResult(
                diagnosis_type="RETENTION_DECAY",
                concept_id=concept_id,
                root_cause_concept=concept_id,
                confidence=0.85,
                is_blocking=True,
                explanation=f"Memory stability for '{concept_id}' has decayed to {memory_stability:.2f} due to time gap.",
                details={"memory_stability": memory_stability}
            )

        # 7. Check for Cognitive Overload
        latency = float(evidence.metadata.get("response_time_seconds", 0.0))
        hints = int(evidence.metadata.get("hints_requested", 0))
        if (latency > 35.0 and hints >= 2) or mistake_streak >= 3:
            return DiagnosticResult(
                diagnosis_type="COGNITIVE_OVERLOAD",
                concept_id=concept_id,
                root_cause_concept=concept_id,
                confidence=0.80,
                is_blocking=True,
                explanation="High latency, heavy hint usage, and repeated errors indicate cognitive overload.",
                details={"latency": latency, "hints": hints, "mistake_streak": mistake_streak}
            )

        # 8. Check for Prerequisite Gap (Automated Jump-Back Trigger)
        # Evaluated when student experiences repeated failure (mistake_streak >= 2)
        # or explicit prerequisite deficit signal
        if mistake_streak >= 2 or signal == "PREREQUISITE_DEFICIT":
            weak_prereq = self.kg.find_weakest_prerequisite(student_id, concept_id, self.brain)
            if weak_prereq and weak_prereq["mastery_score"] < 70.0:
                return DiagnosticResult(
                    diagnosis_type="PREREQUISITE_GAP",
                    concept_id=concept_id,
                    root_cause_concept=weak_prereq["concept_id"],
                    confidence=0.88,
                    is_blocking=True,
                    explanation=f"Failure in '{concept_id}' is driven by an unmastered prerequisite: '{weak_prereq['name']}' ({weak_prereq['concept_id']}) has only {weak_prereq['mastery_score']:.1f}% mastery.",
                    details=weak_prereq
                )

        # 9. Default In-Progress
        return DiagnosticResult(
            diagnosis_type="IN_PROGRESS",
            concept_id=concept_id,
            root_cause_concept=concept_id,
            confidence=0.60,
            is_blocking=False,
            explanation=f"Learning in progress for '{concept_id}'.",
            details={"mastery": mastery}
        )
