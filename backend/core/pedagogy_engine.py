"""
OneBuk / IAECLS — Pedagogy Engine (Phase 0.5 / Slice 1)
=======================================================
Deterministic Socratic strategy selector adapted from Gen 1 MLKgraph.
Determines the exact educational intervention required based on
diagnostic outcome, student state, and cognitive load:
- RETEACH_PREREQUISITE (Jump-Back)
- SOCRATIC_COUNTEREXAMPLE (Misconception challenge)
- VERIFY_CALCULATION (Slip correction)
- DEMAND_DEEP_EXPLANATION (Rote learning remedy)
- COGNITIVE_LOAD_REDUCTION (Overload scaffolding)
- RETRIEVAL_PRACTICE (Spaced memory review)
- UNLOCK_NEXT_CONCEPT (Topological progression)
"""

from typing import Dict, Any, Optional
from dataclasses import dataclass, asdict
from backend.core.diagnostic_engine import DiagnosticResult
from backend.core.knowledge_graph import KnowledgeGraph


@dataclass
class PedagogicalDirective:
    strategy: str
    action_type: str         # 'JUMP_BACK', 'QUESTION', 'SIMULATION', 'PROMPT', 'ADVANCE'
    target_concept: str
    allow_direct_answer: bool
    scaffolding_level: str   # 'MINIMAL', 'MODERATE', 'HEAVY'
    instruction_for_coach: str
    target_task_type: str    # 'MCQ', 'SIMULATION', 'SOCRATIC_EXPLANATION'

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class PedagogyEngine:
    """
    Arbitrates pedagogical decisions based on diagnostic evidence.
    Enforces the Socratic Shield (never give answers directly).
    """

    def __init__(self, knowledge_graph: KnowledgeGraph):
        self.kg = knowledge_graph

    def arbitrate(
        self,
        diagnosis: DiagnosticResult,
        student_state: Dict[str, Any]
    ) -> PedagogicalDirective:
        """
        Determines the pedagogical intervention.
        """
        dtype = diagnosis.diagnosis_type
        current_concept = diagnosis.concept_id

        # 1. Prerequisite Jump-Back
        if dtype == "PREREQUISITE_GAP":
            target_prereq = diagnosis.root_cause_concept
            return PedagogicalDirective(
                strategy="RETEACH_PREREQUISITE",
                action_type="JUMP_BACK",
                target_concept=target_prereq,
                allow_direct_answer=False,
                scaffolding_level="HEAVY",
                instruction_for_coach=f"Temporarily halt '{current_concept}'. The student lacks foundational understanding of '{target_prereq}'. Re-explain this prerequisite before attempting current concept.",
                target_task_type="SOCRATIC_EXPLANATION"
            )

        # 2. Systematic Misconception -> Counterexample
        if dtype == "SYSTEMATIC_MISCONCEPTION":
            return PedagogicalDirective(
                strategy="SOCRATIC_COUNTEREXAMPLE",
                action_type="PROMPT",
                target_concept=current_concept,
                allow_direct_answer=False,
                scaffolding_level="MODERATE",
                instruction_for_coach="Present a physical counterexample or contradiction that disproves the student's stated belief. Guide them to see the flaw without telling them the answer.",
                target_task_type="SOCRATIC_EXPLANATION"
            )

        # 3. Calculation Slip -> Gentle Verification Prompt
        if dtype == "SLIP":
            return PedagogicalDirective(
                strategy="VERIFY_CALCULATION",
                action_type="PROMPT",
                target_concept=current_concept,
                allow_direct_answer=False,
                scaffolding_level="MINIMAL",
                instruction_for_coach="The student's conceptual physics is sound, but they made an arithmetic or sign slip. Ask them to double-check their calculations.",
                target_task_type="MCQ"
            )

        # 4. Rote Learning -> Explanation Request
        if dtype == "ROTE_LEARNING_RISK":
            return PedagogicalDirective(
                strategy="DEMAND_DEEP_EXPLANATION",
                action_type="PROMPT",
                target_concept=current_concept,
                allow_direct_answer=False,
                scaffolding_level="MODERATE",
                instruction_for_coach="Student memorized the formula/definition. Challenge them to explain the physical intuition or reason why the phenomenon occurs.",
                target_task_type="SOCRATIC_EXPLANATION"
            )

        # 5. Cognitive Overload -> Scaffolding / Worked Step
        if dtype == "COGNITIVE_OVERLOAD":
            return PedagogicalDirective(
                strategy="COGNITIVE_LOAD_REDUCTION",
                action_type="PROMPT",
                target_concept=current_concept,
                allow_direct_answer=False,
                scaffolding_level="HEAVY",
                instruction_for_coach="Student is overwhelmed. Break down the problem into smaller, single-step questions with intermediate guidance.",
                target_task_type="MCQ"
            )

        # 6. Retention Decay -> Spaced Review Refresher
        if dtype == "RETENTION_DECAY":
            return PedagogicalDirective(
                strategy="RETRIEVAL_PRACTICE",
                action_type="QUESTION",
                target_concept=current_concept,
                allow_direct_answer=False,
                scaffolding_level="MINIMAL",
                instruction_for_coach="Provide a quick retrieval refresher question to reactivate decaying memory stability.",
                target_task_type="MCQ"
            )

        # 7. Guessing Suspected -> Reasoning Verification
        if dtype == "GUESS_SUSPECTED":
            return PedagogicalDirective(
                strategy="VERIFY_THINKING_PATH",
                action_type="PROMPT",
                target_concept=current_concept,
                allow_direct_answer=False,
                scaffolding_level="MINIMAL",
                instruction_for_coach="The student answered quickly. Ask them to justify their reasoning in one brief sentence.",
                target_task_type="SOCRATIC_EXPLANATION"
            )

        # 8. Concept Mastered -> Topological Advance
        if dtype == "CONCEPT_MASTERED":
            successors = self.kg.get_successors(current_concept)
            next_target = successors[0] if successors else current_concept
            return PedagogicalDirective(
                strategy="UNLOCK_NEXT_CONCEPT",
                action_type="ADVANCE",
                target_concept=next_target,
                allow_direct_answer=False,
                scaffolding_level="MINIMAL",
                instruction_for_coach=f"Student has mastered '{current_concept}'. Congratulate them on genuine understanding and introduce the unlocked topic: '{next_target}'.",
                target_task_type="MCQ"
            )

        # 9. Default In-Progress Practice
        return PedagogicalDirective(
            strategy="STANDARD_SCAFFOLDING",
            action_type="QUESTION",
            target_concept=current_concept,
            allow_direct_answer=False,
            scaffolding_level="MODERATE",
            instruction_for_coach="Continue guided inquiry on current learning objective.",
            target_task_type="MCQ"
        )

    def create_warmup_directive(
        self,
        concept_id: str,
        concept_name: str = "",
        reason: str = "SPACED_RETRIEVAL_WARMUP"
    ) -> PedagogicalDirective:
        """
        Creates a specialized low-stakes retrieval warmup directive.
        Used at session start when decayed prior concepts are detected.
        """
        target = concept_name or concept_id
        return PedagogicalDirective(
            strategy="SPACED_RETRIEVAL_WARMUP",
            action_type="WARMUP",
            target_concept=concept_id,
            allow_direct_answer=False,
            scaffolding_level="MINIMAL",
            instruction_for_coach=f"Conduct a 30-second low-stakes retrieval warmup on foundational concept '{target}' to reactivate memory stability before new material.",
            target_task_type="MCQ"
        )

