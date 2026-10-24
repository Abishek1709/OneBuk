"""
OneBuk / IAECLS — Activity Specification Contract & Runtime Schema
===================================================================
Authoritative declarative contract for all interactive learning experiences
across the 23-app ecosystem and Village production pipeline.

Enforces the 5-Layer Activity Engine Architecture:
  Layer 01: Activity Specification (declarative contract)
  Layer 02: Activity Runtime (host execution environment)
  Layer 03: Domain Model (physics, chemistry, mathematics, and logic solvers)
  Layer 04: Evaluation & Evidence (objective evaluation that generates immutable evidence)
  Layer 05: Activity Lifecycle (state transitions from request to evidence recording)
"""

import uuid
from typing import Dict, List, Any, Optional, Literal, Tuple
from datetime import datetime, timezone
from pydantic import BaseModel, Field

from backend.core.evidence_engine import LearningEvidence


ActivityKind = Literal["simulation", "structured", "rich"]

ActivityLifecycleState = Literal[
    "REQUESTED",
    "PLANNING",
    "GENERATING",
    "VALIDATING",
    "READY",
    "RUNNING",
    "COMPLETED",
    "EVIDENCE_RECORDED",
    "FAILED",
    "CANCELLED",
    "PAUSED",
    "STALE"
]


class EvidenceContract(BaseModel):
    """
    Contract defining what objective learning evidence will be extracted
    from student interactions during the activity.
    """
    signal_type: str = "SIMULATION_EXPERIMENTATION"
    target_concepts: List[str] = Field(default_factory=list)
    success_signal: str = "EXPERIMENTAL_VERIFIED"
    misconception_signal: str = "MISCONCEPTION_TRIGGERED"
    base_confidence: float = 0.85
    mastery_gain_on_success: float = 0.08
    decay_on_failure: float = 0.04
    rubric: Dict[str, Any] = Field(default_factory=dict)

    def evaluate_action(
        self,
        student_id: int,
        session_id: str,
        concept_id: str,
        action_type: str,
        action_payload: Dict[str, Any]
    ) -> LearningEvidence:
        """
        Objectively translates student action telemetry into immutable LearningEvidence.
        """
        is_success = bool(action_payload.get("is_correct", False) or action_payload.get("success", False))
        signal = self.success_signal if is_success else self.misconception_signal
        strength = float(action_payload.get("strength", 0.8 if is_success else 0.4))
        obs = action_payload.get("observation", f"Action {action_type} evaluated with outcome {is_success}")

        return LearningEvidence(
            evidence_id=f"ev_act_{uuid.uuid4().hex[:12]}",
            interaction_id=f"int_act_{uuid.uuid4().hex[:12]}",
            student_id=student_id,
            concept_id=concept_id,
            skill_id=action_payload.get("skill_id", "experimental_reasoning"),
            source="simulation_engine",
            signal_type=signal,
            observation=obs,
            strength=strength,
            confidence=self.base_confidence,
            metadata=action_payload
        )


class ActivitySpecification(BaseModel):
    """
    The universal declarative specification for any learning experience.
    Executed by trusted runtimes, never as arbitrary unsafe code.
    """
    id: str = Field(default_factory=lambda: f"act_{uuid.uuid4().hex[:12]}")
    kind: ActivityKind = "simulation"
    topic_id: str
    concept_id: str
    book_id: str = "science"
    app: str = "simulation_lab" # target destination among the 23 apps
    title: str
    description: str = ""
    domain_rules: Dict[str, Any] = Field(default_factory=dict)
    initial_state: Dict[str, Any] = Field(default_factory=dict)
    allowed_actions: List[str] = Field(default_factory=list)
    completion_criteria: Dict[str, Any] = Field(default_factory=dict)
    evidence_contract: EvidenceContract = Field(default_factory=EvidenceContract)
    status: ActivityLifecycleState = "READY"
    version: int = 1
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_record_payload(self) -> Dict[str, Any]:
        """Serializes domain rules, initial state, and criteria into registry payload."""
        return {
            "kind": self.kind,
            "app": self.app,
            "domain_rules": self.domain_rules,
            "initial_state": self.initial_state,
            "allowed_actions": self.allowed_actions,
            "completion_criteria": self.completion_criteria
        }

    @classmethod
    def from_record(cls, record: Any) -> "ActivitySpecification":
        """Reconstitutes an ActivitySpecification from an ActivityRecord."""
        payload = getattr(record, "payload", {})
        ev_data = getattr(record, "evidence_contract", {})

        ev_contract = EvidenceContract(
            signal_type=ev_data.get("signal_type", "SIMULATION_EXPERIMENTATION"),
            target_concepts=getattr(record, "concept_ids", []),
            success_signal=ev_data.get("success_signal", "EXPERIMENTAL_VERIFIED"),
            misconception_signal=ev_data.get("misconception_signal", "MISCONCEPTION_TRIGGERED"),
            base_confidence=ev_data.get("base_confidence", 0.85),
            rubric=ev_data.get("rubric", {})
        )

        return cls(
            id=record.activity_id,
            kind=payload.get("kind", "simulation"),
            topic_id=record.topic_id,
            concept_id=record.concept_ids[0] if record.concept_ids else "EC_01",
            book_id=record.book_id,
            app=payload.get("app", "simulation_lab"),
            title=record.title,
            description=record.description,
            domain_rules=payload.get("domain_rules", {}),
            initial_state=payload.get("initial_state", {}),
            allowed_actions=payload.get("allowed_actions", []),
            completion_criteria=payload.get("completion_criteria", {}),
            evidence_contract=ev_contract,
            status=record.status,
            version=record.version
        )


class ActivityRuntimeRegistry:
    """
    Coordinates execution of declarative ActivitySpecifications across
    domain engines (MNA Circuit, Ray Optics, Lorentz Force, Chemical Kinetics).
    """

    AVAILABLE_APPS = [
        "core_learn", "pdf_brain", "mind_map", "flashcards", "village",
        "study_buddy", "parent_portal", "quiz_arena", "curriculum", "exam_prep",
        "simulation_lab", "homework", "analytics", "notebook", "doubt_clearing",
        "formula_vault", "career_path", "library", "daily_challenge", "peer_network",
        "audio_lab", "game_arcade", "teacher_tools"
    ]

    @classmethod
    def validate_spec(cls, spec: ActivitySpecification) -> Tuple[bool, List[str]]:
        errors = []
        if not spec.id:
            errors.append("Activity id must not be empty.")
        if not spec.topic_id:
            errors.append("topic_id is required.")
        if not spec.concept_id:
            errors.append("concept_id is required.")
        if spec.app not in cls.AVAILABLE_APPS:
            errors.append(f"Target app '{spec.app}' is not a valid OneBuk workstation app.")
        if spec.kind not in ["simulation", "structured", "rich"]:
            errors.append(f"Invalid activity kind '{spec.kind}'.")
        return len(errors) == 0, errors
