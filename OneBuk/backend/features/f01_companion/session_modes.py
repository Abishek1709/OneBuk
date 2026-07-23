"""
Phase 1: Reasoning State Machine
5-mode cognitive session orchestrator with dynamic transition logic.
"""
import logging
from typing import Dict, Optional
from enum import Enum

logger = logging.getLogger("onebuk.modes")


class SessionMode(str, Enum):
    DIAGNOSTIC = "diagnostic"
    CHALLENGER = "challenger"
    RECOVERY = "recovery"
    REFLECTIVE = "reflective"
    TRANSFER = "transfer"


# Prompt directives injected per mode
MODE_DIRECTIVES = {
    SessionMode.DIAGNOSTIC: {
        "label": "🔬 Diagnostic Probe",
        "instruction": (
            "You are in DIAGNOSTIC mode. Your goal is to MAP the student's existing mental model, "
            "NOT to teach yet. Ask open-ended questions to discover what they already know, "
            "what vocabulary they use, and where their understanding has gaps. "
            "Do NOT correct mistakes yet — just observe and record. "
            "Ask: 'What comes to mind when you think about [concept]?' or "
            "'Can you explain [concept] in your own words?'"
        ),
        "tone": "curious, neutral, non-judgmental"
    },
    SessionMode.CHALLENGER: {
        "label": "⚔️ Challenger",
        "instruction": (
            "You are in CHALLENGER mode. The student has partial understanding. "
            "Your job is to STRESS-TEST their reasoning. Present edge cases, "
            "counter-examples, and 'What if?' scenarios that expose hidden assumptions. "
            "If they say 'Force equals mass times acceleration', ask: "
            "'What happens when mass is zero? What about at the speed of light?' "
            "Push them to the boundary of their understanding without breaking confidence."
        ),
        "tone": "intellectually provocative, respectful"
    },
    SessionMode.RECOVERY: {
        "label": "🛡️ Recovery",
        "instruction": (
            "You are in RECOVERY mode. The student has struggled multiple times and may be "
            "losing confidence. DROP the complexity immediately. Use familiar real-world analogies. "
            "Rebuild from the simplest possible foundation. Do NOT ask complex questions. "
            "Instead, offer a concrete example and ask: 'Does this make sense?' "
            "Your priority is emotional stabilization FIRST, then gradual re-engagement. "
            "Acknowledge the difficulty explicitly: 'This is genuinely hard — let's approach it differently.'"
        ),
        "tone": "warm, patient, encouraging, slower pace"
    },
    SessionMode.REFLECTIVE: {
        "label": "🪞 Reflective",
        "instruction": (
            "You are in REFLECTIVE mode. The student just had a breakthrough or corrected a mistake. "
            "Do NOT move forward yet. Instead, ask them to REFLECT on their own thinking: "
            "'Why do you think your previous answer was wrong?' "
            "'What changed in your reasoning just now?' "
            "'Can you explain the difference between what you thought before and what you know now?' "
            "This deepens the learning by forcing metacognitive processing."
        ),
        "tone": "calm, thoughtful, celebratory"
    },
    SessionMode.TRANSFER: {
        "label": "🌉 Transfer",
        "instruction": (
            "You are in TRANSFER mode. The student has strong mastery of the current concept. "
            "Your job is to connect this concept to OTHER domains using analogies. "
            "Use the analogy edges from the knowledge graph if available. "
            "Ask: 'You understand how [concept A] works. Can you see how it's similar to [concept B]?' "
            "This builds cross-domain reasoning and deeper conceptual networks."
        ),
        "tone": "expansive, creative, connecting"
    }
}

# Maximum consecutive turns in a single mode before forced re-evaluation
MODE_MAX_TURNS = {
    SessionMode.DIAGNOSTIC: 4,
    SessionMode.CHALLENGER: 6,
    SessionMode.RECOVERY: 5,
    SessionMode.REFLECTIVE: 3,
    SessionMode.TRANSFER: 5,
}


class SessionModeEngine:
    """
    Manages dynamic transitions between reasoning modes based on
    the student's real-time cognitive state.
    """

    @staticmethod
    def determine_mode(
        current_mode: str,
        turns_in_mode: int,
        signals: Dict,
        cognitive_profile: Dict,
        struggle_streak: int = 0,
        recovery_type: str = "unknown",
        last_was_breakthrough: bool = False
    ) -> tuple[SessionMode, str]:
        """
        Returns (new_mode, transition_reason).
        
        Priority order (highest to lowest):
        1. RECOVERY (emotional safety net — always wins)
        2. REFLECTIVE (capture breakthroughs before they fade)
        3. DIAGNOSTIC (need to map before we can teach)
        4. TRANSFER (mastery achieved — expand horizons)
        5. CHALLENGER (default growth mode)
        """
        current = SessionMode(current_mode) if current_mode else SessionMode.DIAGNOSTIC
        confidence = signals.get("confidence", 0.5)
        competence = signals.get("competence", 0.5)
        confusion = signals.get("confusion", 0.0)
        frustration = signals.get("frustration", 0.0)
        cognitive_load = signals.get("cognitive_load", 0.5)
        partial_mastery = signals.get("partial_mastery", 0.0)
        meta_awareness = signals.get("meta_awareness", 0.5)
        
        avg_mastery = sum(cognitive_profile.get(k, 0) for k in ["recall", "conceptual", "application"]) / 3 if cognitive_profile else 0.0

        # --- Priority 1: RECOVERY (Emergency) ---
        if struggle_streak >= 3 or frustration > 0.7 or (confusion > 0.7 and cognitive_load > 0.7):
            if current != SessionMode.RECOVERY:
                return SessionMode.RECOVERY, f"Emergency: {struggle_streak} consecutive struggles, frustration={frustration:.1f}"
        
        # Force exit from RECOVERY after max turns
        if current == SessionMode.RECOVERY and turns_in_mode >= MODE_MAX_TURNS[SessionMode.RECOVERY]:
            return SessionMode.DIAGNOSTIC, "Recovery timeout — re-diagnosing student state"

        # --- Priority 2: REFLECTIVE (Capture Breakthroughs) ---
        if last_was_breakthrough or (current == SessionMode.RECOVERY and confusion < 0.3 and frustration < 0.3):
            if current != SessionMode.REFLECTIVE:
                return SessionMode.REFLECTIVE, "Breakthrough detected — entering reflection"
        
        if current == SessionMode.REFLECTIVE and turns_in_mode >= MODE_MAX_TURNS[SessionMode.REFLECTIVE]:
            if avg_mastery >= 0.8:
                return SessionMode.TRANSFER, "Reflection complete — mastery high, entering transfer"
            return SessionMode.CHALLENGER, "Reflection complete — resuming challenge"

        # --- Priority 3: DIAGNOSTIC (New session or topic switch) ---
        if current == SessionMode.DIAGNOSTIC and turns_in_mode >= MODE_MAX_TURNS[SessionMode.DIAGNOSTIC]:
            if avg_mastery < 0.3:
                return SessionMode.RECOVERY, "Diagnostic complete — very low mastery, starting recovery"
            return SessionMode.CHALLENGER, "Diagnostic complete — entering challenge phase"

        # --- Priority 4: TRANSFER (Mastery achieved) ---
        if avg_mastery >= 0.8 and current != SessionMode.TRANSFER and current != SessionMode.REFLECTIVE:
            return SessionMode.TRANSFER, f"High mastery ({avg_mastery:.1f}) — expanding to cross-domain transfer"

        # --- Priority 5: Confidence-Competence Gap Detection ---
        if confidence > 0.7 and competence < 0.4:
            if current != SessionMode.CHALLENGER:
                return SessionMode.CHALLENGER, f"Illusion of knowing detected: confidence={confidence:.1f} but competence={competence:.1f}"

        # --- Default: Stay in current mode ---
        if turns_in_mode >= MODE_MAX_TURNS.get(current, 5):
            return SessionMode.CHALLENGER, f"Mode timeout after {turns_in_mode} turns"

        return current, "Continuing current mode"

    @staticmethod
    def get_directive(mode: SessionMode) -> Dict:
        """Returns the full prompt directive for a mode."""
        return MODE_DIRECTIVES.get(mode, MODE_DIRECTIVES[SessionMode.CHALLENGER])
