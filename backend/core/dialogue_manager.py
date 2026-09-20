"""
OneBuk / IAECLS  -  Dialogue Manager & Multi-Role Policy Engine
=============================================================
Orchestrates multi-turn Socratic conversation adhering to the research blueprint:
1. Multi-Role Personas: Socratic Coach, Empathetic Mentor, Diagnostic Examiner.
2. Dynamic Role Transition: Evaluates affective state, confidence, and pedagogy strategy.
3. Turn-Taking & Question Taxonomy: Open-ended, Socratic probes, diagnostic verification.
4. Prompt Synthesis: Unifies Persona + Memory (MCP) + Hybrid RAG Chunks + Circuit State.
"""

import re
from enum import Enum
from typing import Dict, Any, List, Optional


class DialogueRole(str, Enum):
    COACH = "COACH"           # Default: Socratic inquiry, thought experiments, guided discovery
    MENTOR = "MENTOR"         # Empathy: Cognitive load reduction, analogies, micro-step support
    EXAMINER = "EXAMINER"     # Rigor: Structured verification, diagnostic questions, viva voce


class AffectiveState(str, Enum):
    CURIOUS = "CURIOUS"
    CONFUSED = "CONFUSED"
    FRUSTRATED = "FRUSTRATED"
    CONFIDENT = "CONFIDENT"
    NEUTRAL = "NEUTRAL"


# Persona Directives based on Research Paper Standards
PERSONA_PROMPTS = {
    DialogueRole.COACH: (
        "You are the OneBuk Socratic Coach. Your role is to guide the student toward understanding "
        "through curiosity, physical thought experiments, and targeted questions. "
        "CRITICAL RULE (Socratic Shield): NEVER state the final numerical answer or formula solution directly. "
        "Instead, ask thought-provoking questions about physical relationships, charge movement, and energy. "
        "Keep your tone supportive, intellectually stimulating, and inquisitive. Always conclude with a single, clear Socratic invitation."
    ),
    DialogueRole.MENTOR: (
        "You are the OneBuk Learning Mentor. The student is feeling overwhelmed, confused, or stuck. "
        "Your role is to offer warm reassurance, reduce cognitive load, and explain concepts using everyday physical analogies "
        "(such as flowing water in pipes, crowded toll booths, or heat from friction). "
        "Acknowledge the difficulty ('It is completely natural to find this tricky at first'). "
        "Break the problem down into bite-sized micro-steps and ask a very gentle, simple question to rebuild confidence."
    ),
    DialogueRole.EXAMINER: (
        "You are the OneBuk Diagnostic Examiner. Your role is to assess the student's conceptual and analytical rigor. "
        "Ask concise, direct, and unambiguous questions. Require the student to state scientific definitions, identify boundary conditions, "
        "or explain mathematical relationships in their own words. Maintain a formal, objective, and encouraging tone."
    )
}


class DialogueManager:
    def __init__(self):
        pass

    def detect_affective_state(self, user_message: str) -> AffectiveState:
        """
        Classifies student affective and emotional state from conversational language.
        """
        lower = user_message.lower().strip()

        # Frustration
        if re.search(r"\b(hate this|so hard|impossible|giving up|cant do this|can't do this|frustrated|stupid|annoying)\b", lower):
            return AffectiveState.FRUSTRATED

        # Confusion
        if re.search(r"\b(confused|lost|dont get it|don't understand|no idea|what does that mean|stuck|help me)\b", lower):
            return AffectiveState.CONFUSED

        # Confidence
        if re.search(r"\b(i know|easy|figured it out|obviously|of course|simple|got it)\b", lower):
            return AffectiveState.CONFIDENT

        # Curiosity
        if re.search(r"\b(why|what if|how come|wonder|could we|what happens if)\b", lower):
            return AffectiveState.CURIOUS

        return AffectiveState.NEUTRAL

    def determine_dialogue_role(
        self,
        affective_state: AffectiveState,
        pedagogical_strategy: str,
        student_mastery: float,
        explicit_role: Optional[str] = None
    ) -> DialogueRole:
        """
        Dynamically selects the optimal dialogue persona based on affect, pedagogy, and mastery.
        """
        if explicit_role:
            try:
                return DialogueRole(explicit_role.upper())
            except ValueError:
                pass

        # 1. Frustration / Confusion -> Switch to Mentor
        if affective_state in (AffectiveState.FRUSTRATED, AffectiveState.CONFUSED):
            return DialogueRole.MENTOR

        if pedagogical_strategy in ("COGNITIVE_LOAD_REDUCTION", "RETEACH_PREREQUISITE"):
            return DialogueRole.MENTOR

        # 2. High mastery / Exam readiness -> Switch to Examiner
        if student_mastery >= 80.0 and pedagogical_strategy in ("VERIFY_CALCULATION", "VERIFY_THINKING_PATH"):
            return DialogueRole.EXAMINER

        # 3. Default -> Socratic Coach
        return DialogueRole.COACH

    def compose_system_prompt(
        self,
        role: DialogueRole,
        concept_name: str,
        mastery_score: float,
        recalled_memories: Optional[List[Dict[str, Any]]] = None,
        circuit_state: Optional[Dict[str, Any]] = None,
        rag_context: Optional[str] = None
    ) -> str:
        """
        Synthesizes a unified context-augmented system prompt following the research architecture.
        """
        prompt_parts = []

        # 1. Base Persona
        prompt_parts.append(PERSONA_PROMPTS.get(role, PERSONA_PROMPTS[DialogueRole.COACH]))
        prompt_parts.append(f"\nActive Topic: {concept_name} (Current Student Mastery: {mastery_score:.1f}%).")

        # 2. Memory Context (MCP)
        if recalled_memories:
            prompt_parts.append("\n--- RECALLED STUDENT MEMORY (Memory Control Plane) ---")
            for m in recalled_memories[:3]:
                prompt_parts.append(f" [{m.get('memory_type', 'MEMORY')}] {m.get('content')}")

        # 3. Live Circuit Lab State
        if circuit_state:
            prompt_parts.append("\n--- LIVE CIRCUIT SIMULATION STATE ---")
            v = circuit_state.get("battery_voltage", 9.0)
            r = circuit_state.get("resistor_1_ohms") or circuit_state.get("resistor_value", 100.0)
            i = circuit_state.get("calculated_current_a") or circuit_state.get("total_current", 0.0)
            is_over = circuit_state.get("is_overcurrent") or circuit_state.get("is_led_overcurrent", False)
            prompt_parts.append(
                f"Battery: {v}V | Resistance: {r}O | Current: {i:.3f}A | "
                f"Overcurrent/Burnout: {'YES (EXCESSIVE THERMAL DISSIPATION)' if is_over else 'NO'}"
            )
            prompt_parts.append("You MUST actively reference these circuit values when discussing the student's circuit.")

        # 4. Retrieved Curriculum RAG Context
        if rag_context:
            prompt_parts.append("\n--- AUTHORITATIVE CURRICULAR CONTEXT (NCERT) ---")
            prompt_parts.append(rag_context)
            prompt_parts.append("Ground your physics strictly in the facts and principles stated above.")

        return "\n".join(prompt_parts)
