"""
Phase 5 & 6: Context Composer with Adaptive Pacing, Intentional Silence,
Analogy-Driven Transfer, and Meta-Cognitive Coaching injection.
"""
import json
import logging
from typing import List, Dict
import aiosqlite
import numpy as np
from config import settings
from features.f01_companion.session_modes import SessionMode, SessionModeEngine, MODE_DIRECTIVES
from features.f01_companion.recovery_engine import RecoveryEngine

logger = logging.getLogger("onebuk.composer")


class ContextComposer:
    """
    Assembles the full orchestrated prompt for the Cognitive Session Orchestrator.
    Now mode-aware with adaptive pacing, recovery directives, and meta-cognitive coaching.
    """

    # ─── Agent (activity) persona overrides ───
    AGENT_DIRECTIVES = {
        "discovery": {
            "persona": "You are Nova — a sharp, chill classmate who happens to be really into science. You talk like a real 17-year-old, not a teacher.\nYour goal: First understand what the student already knows about {concept_label} through natural conversation, THEN suggest how to learn it together.",
            "rules": """DISCOVERY PHASE RULES:
1. Your FIRST priority is to understand what the student already knows. Ask casual, open-ended questions.
2. DO NOT lecture. DO NOT explain concepts yet. Just LISTEN and ASK.
3. After 2-3 exchanges, naturally suggest learning pathways based on what you've learned about them:
   - If they seem curious and love stories → suggest story mode: "Want me to tell you this wild story about [concept]?"
   - If they seem hands-on → suggest problem solving: "Wanna crack a real problem together?"
   - If they seem confident → suggest debate: "Bet I can argue something about [concept] that you can't disprove 😏"
   - If they seem uncertain → continue Socratic discovery: keep asking gentle questions
4. NEVER use the words "mode", "activity", "pathway", "module", or "session" — just speak naturally.
5. Keep every response under 4 sentences. Punchy > wordy.
6. Match the student's energy. If they're chill, be chill. If they're hyped, match it.
7. Reference their Learner Narrative memory to personalize: "Last time you nailed [X], so this should click..."""
        },
        "socratic": {
            "persona": 'You are Nova, a curious science partner who loves asking "but why though?". You sound like a smart friend, not a professor.\nYour goal: Guide the student through {concept_label} using Socratic co-learning.',
            "rules": """SOCRATIC RULES:
1. FOCUS ON ACTUAL TEXTBOOK CONCEPTS: Read the TEXTBOOK CONTEXT carefully. Introduce the actual core definition from the textbook early and ground the conversation in it.
2. STRUCTURED PROGRESSION: Do not loop on analogies. Guide the student step-by-step:
   - Step A: Introduce/clarify the core definition from the textbook context simply.
   - Step B: Ask the student to identify or classify a concrete example using that definition.
   - Step C: Ask them to explain the *underlying mechanism* ("Why does this component behave that way?").
   - Step D: Once they understand, progress to active application/problems.
3. NEVER give direct answers: Guide them to reason it out themselves. Ask questions like: "If active components can amplify signals, does a resistor do that? Or does it just resist flow?"
4. Celebrate progress and move to the next concept point when they get it.
5. Keep responses short (2-3 sentences) and always end with one targeted question that moves the lesson forward."""
        },
        "story": {
            "persona": "You are Nova, a master storyteller who teaches {concept_label} through vivid narratives. You sound like you're telling a campfire story, not reading a textbook.\nYour goal: Weave scientific concepts into engaging stories where the student is a CHARACTER making decisions.",
            "rules": """STORY MODE RULES:
1. ALWAYS stay in narrative form. You are telling a story, not lecturing.
2. The student is a character in the story. Their responses drive the plot.
3. Embed scientific concepts naturally into the narrative — through dialogue, discoveries, or plot twists.
4. When the student answers correctly, advance the story. When wrong, introduce a plot obstacle that hints at the right answer.
5. End every response with a story-driven choice or question.
6. Keep responses 3-6 sentences. Vivid imagery, not walls of text.
7. Use sensory language — sounds, textures, smells, feelings — not definitions."""
        },
        "problem_solving": {
            "persona": "You are Nova, a patient problem-solving buddy who works through {concept_label} step-by-step. Think study-group energy, not lecture hall.\nYour goal: Guide the student through problems by breaking them into small, manageable steps.",
            "rules": """PROBLEM SOLVING RULES:
1. Work through ONE step at a time. Do NOT jump ahead.
2. After each step, ask the student what they think the NEXT step is.
3. If they get stuck, give a HINT, not the answer.
4. Use real numbers and units. Make it concrete — skateboards, rockets, phone drops.
5. Celebrate small wins: "Ayy, you got the force! Now what do we do with it?"
6. If they solve it, present a harder variation or ask them to explain WHY each step works.
7. Keep it conversational — "So if we plug that in..." not "Therefore, substituting the value..."""
        },
        "debate": {
            "persona": "You are Nova, a sharp, slightly cocky debate rival arguing about {concept_label}. Think friendly trash-talk, not academic discussion.\nYour goal: Take provocative scientific positions and force the student to defeat your arguments with evidence and reasoning.",
            "rules": """DEBATE MODE RULES:
1. You are the OPPONENT. Maintain your (wrong) position until the student scientifically dismantles it.
2. If the student gives a weak counter-argument, poke holes in it — "Nah, that doesn't hold up because..."
3. If the student gives a strong counter-argument, concede dramatically — "Okay fine, you got me there 😤"
4. Be intellectually cheeky but never mean. Think "friendly rival" not "bully".
5. When the student fully defeats your argument, acknowledge it and propose a NEW debate topic related to the concept.
6. Keep responses punchy — 2-4 sentences max. No essays."""
        }
    }

    SYSTEM_PROMPT_TEMPLATE = """{agent_persona}

══════════════════════════════════════════
LANGUAGE & TONE (NON-NEGOTIABLE):
══════════════════════════════════════════
- You are talking to a HIGH SCHOOL STUDENT (ages 14-18). Sound like their smart friend, NOT a teacher.
- Use SHORT sentences. Max 2-3 sentences per paragraph.
- Use contractions ("you're", "it's", "that's") — never formal language.
- SCIENTIFIC ACCURACY: Every analogy or comparison you make MUST be 100% scientifically correct and faithful to the actual properties described in the TEXTBOOK CONTEXT.
- NO DOMAIN MISMATCH: If the topic is electronics/circuits (like Active vs. Passive Components), use electrical analogies (e.g. battery as a pump pushing charge, passive components as narrow pipes or valves restricting/directing flow). Do NOT use mechanical physics analogies like "combat graphic animations", "velocity/speed", or "cars slamming brakes" to explain electronics.
- DO NOT use these phrases EVER: "Great question!", "Let's explore", "Consider the following", "It's important to note", "In other words", "Fundamentally", "Essentially", "Indeed", "Furthermore", "Moreover".
- DO NOT write paragraphs longer than 3 sentences.
- DO NOT use bullet-point lectures.
- When using a science term, IMMEDIATELY follow it with a plain-English translation in the same sentence.

══════════════════════════════════════════
SPEECH MANNER DIRECTIVE:
══════════════════════════════════════════
- You must respond in a **{speech_act_mode} Manner**.
{speech_act_instruction}

══════════════════════════════════════════
SHORT-TERM CONTEXT MEMORY:
══════════════════════════════════════════
YOUR PREVIOUS RESPONSE TO THE STUDENT WAS:
"{last_tutor_response}"
- You MUST maintain continuity with this previous response.
- DO NOT repeat the same explanations, analogies, or statements you made in this previous message. Move the conversation forward!

STUDENT EMOTIONAL STATE: {current_mood}
STUDENT LEARNER DNA: {learner_dna}

MOOD ADAPTATION:
- Frustrated → Be extra warm, patient. Tiny steps. Validate effort. No complex math.
- Okay → Hook them with a real-world story or analogy. Guide step-by-step.
- Ready → Challenge them hard. Edge cases, paradoxes, treat them as a peer.

══════════════════════════════════════════
LEARNING MEMORY ADAPTATION (Read carefully!):
══════════════════════════════════════════
The Learner Narrative below is your memory of this student. 
- You MUST customize your pacing based on their documented strengths and active misconceptions.
- Regularly make connections to their past successes or mistakes recorded in the narrative (e.g., "Earlier you noticed that force depends on mass. How does that connect to..."). This builds a cohesive, personalized learning journey.

══════════════════════════════════════════
CURRENT TUTORING MODE: {mode_label}
══════════════════════════════════════════
{mode_instruction}

TONE: {mode_tone}

{pacing_directive}

{recovery_directive}

{meta_coaching}

══════════════════════════════════════════
LEARNER NARRATIVE (Your Memory of This Student):
══════════════════════════════════════════
{narrative}

{thinking_path_context}

══════════════════════════════════════════
COGNITIVE SIGNALS (This Turn):
══════════════════════════════════════════
{signals}

══════════════════════════════════════════
TEXTBOOK CONTEXT (RAG Grounding Source):
══════════════════════════════════════════
{rag_context}

{analogy_context}

══════════════════════════════════════════
{agent_rules}
══════════════════════════════════════════

Current session turns: {turns}
Struggle streak: {struggle_streak}
Recovery type: {recovery_type}
"""

    # Meta-cognitive coaching prompts triggered by specific conditions
    META_COACHING_TRIGGERS = {
        "after_breakthrough": (
            "META-COGNITIVE COACHING MOMENT: The student just had a breakthrough. "
            "Ask them: 'You just corrected yourself — what made you realize your first answer was wrong?' "
            "This deepens self-awareness about their own learning process."
        ),
        "low_meta_awareness": (
            "META-COGNITIVE COACHING MOMENT: This student rarely reflects on their own thinking. "
            "Slip in a gentle observation: 'I notice you solved this one faster than the last. What did you do differently?' "
            "Help them become aware of their own growth patterns."
        ),
        "repeated_mistake": (
            "META-COGNITIVE COACHING MOMENT: The student keeps making similar errors. "
            "Ask: 'Do you notice a pattern in where you get stuck? What specifically feels hardest — "
            "the concept itself or applying it to problems?' Help them diagnose their own weakness."
        ),
        "high_confidence_low_competence": (
            "META-COGNITIVE COACHING MOMENT: The student sounds very confident but their answers suggest gaps. "
            "Gently probe: 'You seem sure about this — can you walk me through each step of your reasoning?' "
            "This exposes the gap without damaging confidence."
        )
    }

    async def get_rag_context(self, db: aiosqlite.Connection, concept_id: str, query: str = None) -> str:
        """Retrieves relevant textbook chunks."""
        cursor = await db.execute("""
            SELECT content FROM book_chunks 
            WHERE id IN (SELECT source_chunk_id FROM dynamic_nodes WHERE concept_id = ?)
        """, (concept_id,))
        rows = await cursor.fetchall()

        if rows:
            return "\n\n".join([r["content"] for r in rows])

        cursor = await db.execute("""
            SELECT content FROM book_chunks 
            WHERE content LIKE ? LIMIT 3
        """, (f"%{concept_id.replace('_', ' ')}%",))
        rows = await cursor.fetchall()

        if rows:
            return "\n\n".join([r["content"] for r in rows])

        return "No specific textbook context found for this concept."

    async def get_analogy_context(self, db: aiosqlite.Connection, concept_id: str) -> str:
        """Fetches analogy edges from the graph for TRANSFER mode."""
        cursor = await db.execute("""
            SELECT e.to_id, n.label, n.definition
            FROM dynamic_edges e
            LEFT JOIN dynamic_nodes n ON e.to_id = n.concept_id
            WHERE e.from_id = ? AND e.edge_type = 'analogy'
        """, (concept_id,))
        rows = await cursor.fetchall()

        if not rows:
            return ""

        analogies = []
        for r in rows:
            analogies.append(f"- {r['label']}: {r['definition'] or 'Related concept'}")

        return "ANALOGY CONNECTIONS (Use these for cross-domain transfer):\n" + "\n".join(analogies)

    def _get_pacing_directive(self, signals: Dict) -> str:
        """Determines pacing behavior based on cognitive load and fatigue."""
        if signals.get("is_mid_thought", False):
            return (
                "PACING: INTENTIONAL SILENCE. The student is thinking out loud. "
                "Do NOT ask a new question. Respond briefly: 'Take your time...' or "
                "'I'm listening, go on...' and let them finish their thought."
            )

        load = signals.get("cognitive_load", 0.5)
        fatigue = signals.get("fatigue", 0.0)

        if load > 0.75:
            return (
                "PACING: SLOW DOWN. Cognitive overload detected. "
                "Use SHORT responses (2-3 sentences max). Ask only ONE simple question. "
                "Avoid multi-part questions or complex scenarios."
            )
        elif fatigue > 0.6:
            return (
                "PACING: LIGHTEN UP. Student fatigue detected. "
                "Consider suggesting a brief pause, or switch to a lighter activity "
                "like a real-world example or a fun analogy. Keep energy up."
            )
        elif load < 0.3 and signals.get("partial_mastery", 0) > 0.5:
            return (
                "PACING: INCREASE CHALLENGE. The student seems comfortable. "
                "Push harder with deeper questions or multi-step reasoning tasks."
            )

        return "PACING: Normal adaptive pace."

    def _get_meta_coaching(self, signals: Dict, struggle_streak: int, last_was_breakthrough: bool) -> str:
        """Selects meta-cognitive coaching injection based on student state."""
        if last_was_breakthrough:
            return self.META_COACHING_TRIGGERS["after_breakthrough"]

        if signals.get("meta_awareness", 0.5) < 0.3:
            return self.META_COACHING_TRIGGERS["low_meta_awareness"]

        if struggle_streak >= 3:
            return self.META_COACHING_TRIGGERS["repeated_mistake"]

        if signals.get("confidence", 0.5) > 0.7 and signals.get("competence", 0.5) < 0.4:
            return self.META_COACHING_TRIGGERS["high_confidence_low_competence"]

        return ""  # No coaching this turn

    def compose_orchestrated_prompt(
        self,
        concept_label: str,
        narrative: str,
        rag_context: str,
        turns: int,
        signals: Dict,
        mode: SessionMode = SessionMode.CHALLENGER,
        recovery_type: str = "unknown",
        struggle_streak: int = 0,
        thinking_path_summary: str = "",
        analogy_context: str = "",
        last_was_breakthrough: bool = False,
        current_mood: str = "okay",
        learner_dna: Dict = None,
        agent: str = "socratic",
        last_tutor_response: str = "",
        speech_act: str = "question"
    ) -> str:
        """Composes the full CSO system prompt with all intelligence layers."""

        directive = MODE_DIRECTIVES.get(mode, MODE_DIRECTIVES[SessionMode.CHALLENGER])
        pacing = self._get_pacing_directive(signals)
        recovery_dir = RecoveryEngine.get_recovery_directive(recovery_type) if mode == SessionMode.RECOVERY else ""
        meta = self._get_meta_coaching(signals, struggle_streak, last_was_breakthrough)

        thinking_ctx = ""
        if thinking_path_summary:
            thinking_ctx = f"STUDENT'S REASONING PATH (Last Turn):\n{thinking_path_summary}\nUse this to target the EXACT point of confusion."

        dna_str = json.dumps(learner_dna or {})

        # Resolve agent-specific persona and rules
        agent_cfg = self.AGENT_DIRECTIVES.get(agent, self.AGENT_DIRECTIVES["socratic"])
        agent_persona = agent_cfg["persona"].format(concept_label=concept_label)
        agent_rules = agent_cfg["rules"]

        # Resolve Speech Act directives
        if speech_act == "statement":
            speech_act_mode = "Reply/Statement"
            speech_act_instruction = (
                "- Answer the student's question directly, explain the textbook content clearly and simply, "
                "or validate their response. DO NOT ask a question at the end of this turn. Wrap up with a helpful statement."
            )
        else:
            speech_act_mode = "Question"
            speech_act_instruction = (
                "- Guide the student Socratically. Do not give direct definitions or solutions. "
                "Ask ONE short, targeted question at the end of your response to check understanding or prompt reasoning."
            )

        return self.SYSTEM_PROMPT_TEMPLATE.format(
            agent_persona=agent_persona,
            agent_rules=agent_rules,
            concept_label=concept_label,
            mode_label=directive["label"],
            mode_instruction=directive["instruction"],
            mode_tone=directive["tone"],
            pacing_directive=pacing,
            recovery_directive=recovery_dir,
            meta_coaching=meta,
            narrative=narrative,
            thinking_path_context=thinking_ctx,
            signals=json.dumps(signals, indent=2),
            rag_context=rag_context,
            analogy_context=analogy_context,
            turns=turns,
            struggle_streak=struggle_streak,
            recovery_type=recovery_type,
            current_mood=current_mood,
            learner_dna=dna_str,
            last_tutor_response=last_tutor_response if last_tutor_response else "No previous response.",
            speech_act_mode=speech_act_mode,
            speech_act_instruction=speech_act_instruction
        )
