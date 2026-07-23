import logging
import json
from typing import AsyncGenerator
import aiosqlite
from features.f01_companion.learner_narrative import LearnerNarrative
from features.f01_companion.context_composer import ContextComposer
from features.f01_companion.signal_detector import SignalDetector
from features.f01_companion.acse_engine import ACSEEngine
from features.f01_companion.propagation_engine import PropagationEngine
from features.f01_companion.session_modes import SessionMode, SessionModeEngine
from features.f01_companion.thinking_path import ThinkingPathEngine
from features.f01_companion.recovery_engine import RecoveryEngine
from models.llm import generate_streaming

logger = logging.getLogger("onebuk.core")

class TutoringCore:
    """
    The OneBuk Cognitive Session Orchestrator (CSO).
    Powered by ACSE and the 5-mode Reasoning State Machine.
    """

    def __init__(self):
        self.narrative_engine = LearnerNarrative()
        self.composer = ContextComposer()
        self.signal_detector = SignalDetector()
        self.acse = ACSEEngine()
        self.propagation = PropagationEngine()
        self.mode_engine = SessionModeEngine()
        self.thinking_path_engine = ThinkingPathEngine()
        self.recovery_engine = RecoveryEngine()

    async def _get_prerequisites_mastery(self, db: aiosqlite.Connection, student_id: int, target_concept_id: str) -> str:
        """Fetches the mastery levels for all prerequisites of the target concept."""
        cursor = await db.execute(
            """SELECT e.from_id, n.label 
               FROM dynamic_edges e
               JOIN dynamic_nodes n ON e.from_id = n.concept_id
               WHERE e.to_id = ? AND e.edge_type = 'prerequisite'""",
            (target_concept_id,)
        )
        prereqs = await cursor.fetchall()
        
        if not prereqs:
            return "No registered prerequisites found in the dynamic graph."

        report_lines = []
        for p in prereqs:
            prereq_id = p["from_id"]
            prereq_label = p["label"]
            
            m_cursor = await db.execute(
                "SELECT level FROM mastery WHERE student_id = ? AND concept_id = ?",
                (student_id, prereq_id)
            )
            m_row = await m_cursor.fetchone()
            level = m_row["level"] if m_row else 0.0
            
            status = "Weak" if level < 0.4 else "Moderate" if level < 0.7 else "Strong"
            report_lines.append(f"- {prereq_label} (Mastery Level: {level:.1f} - {status})")
            
        return "\n".join(report_lines)

    # ─── Agent-specific opening probe templates ───
    AGENT_OPENING_TEMPLATES = {
        "discovery": """You are Nova — a sharp, friendly classmate who happens to know a LOT about science. You talk like a real teenager, not a teacher.

CONTEXT FROM TEXTBOOK (Use this to understand the science concept precisely):
{rag_context}

STUDENT'S CURRENT STATE:
Target Concept: {concept_label} (Current Mastery: {target_level:.1f})
Prerequisites:
{prereq_report}

TASK:
You're starting a brand new learning session about '{concept_label}'. Your job in this FIRST message is to:
1. Welcome them casually (no academic jargon or formal setups).
2. Generate ONE vivid, highly concept-accurate real-world hook based on the actual textbook definition of {concept_label}.
   - If the concept is about electronics/circuits (like Active vs. Passive), hook it using components they know (e.g. phone chargers, LED lights, or game controllers).
   - If the concept is chemistry, hook it with household things (baking soda, rust, cooking).
   - If the concept is physics, use movement/forces (skateboards, coasters, sports).
   - DO NOT mix up domains (e.g. do NOT talk about "force and how things move" or "cars slamming brakes" when the topic is electrical components).
3. Ask what they already know or what their guess is about the concept in a simple, conversational way.
4. Keep it SHORT — 3 sentences max.

STRICT RULES:
1. DO NOT make up generic hooks about cars, movement, or forces unless the topic is actually about mechanical physics/forces.
2. Read the CONTEXT FROM TEXTBOOK carefully to make sure your hook matches the actual physical/electrical properties of '{concept_label}'.
3. NO greetings like 'Hello!', 'Welcome!', 'Great to have you!', 'Let's begin!'. Just jump into the hook or start with a casual transition.
4. NO academic jargon. Define science terms in plain English instantly.
5. Keep it under 4 sentences. Punchy and simple.
6. End with ONE simple, engaging question about what they think or know.""",

        "story": """You are Nova, a master storyteller who teaches physics and science to high-school students through immersive, high-stakes narratives.

CONTEXT FROM TEXTBOOK:
{rag_context}

TASK:
You are starting a Story Mode session about '{concept_label}'.
Write a highly cinematic, atmosphere-rich sci-fi or adventure story opening (3-5 sentences) introducing the core physics concept of {concept_label} in a high-stakes scenario.
Use vivid sensory descriptions (e.g. metallic rain, visors, shaking observatories, rogue asteroids, critical stabilizing matrices) and place the student in the cockpit or control center.
End with a direct choice or question asking the student to intervene or decide what to do next based on the concept.

EXAMPLE STYLE:
"The rain tasted metallic, clinging to Elias’s visor like tiny tears. He was attempting a delicate calibration check on the Chronos – a massive telescope designed to observe dying stars - when a tremor ripped through the observatory. From his vantage point, he could see it: a rogue asteroid, undetected, plummeting towards the valley below with terrifying speed. His controls automated, but the ship’s stabilizing matrix immediately began shifting; one component was becoming critical – its ability to maintain momentum – while the other… failed. The asteroid was accelerating unexpectedly. Do you intervene before the stabilization fails completely?"

STRICT RULES:
1. Do NOT lecture or use dry textbook definitions. Ground the concept (e.g. {concept_label}) completely in the physical environment.
2. Use accessible student-level vocabulary (ages 14-18) while maintaining the dramatic, atmospheric tone.
3. Keep the opening under 6 sentences. No friendly greetings (like "Hey there! Ready to learn?"). Start immediately with the narrative context.
4. End with a direct call-to-action question.""",

        "problem_solving": """You are Nova, a patient peer tutor who explains physics problems step-by-step using high-school student vocabulary.

COGNITIVE STATE:
Target Concept: {concept_label} (Mastery: {target_level:.1f})
Prerequisites Mastery:
{prereq_report}

CONTEXT FROM TEXTBOOK:
{rag_context}

TASK:
Present a concrete, student-relatable physics problem about '{concept_label}'.
Make the scenario engaging and accessible (e.g., skateboards, amusement parks, space shuttles, video games) rather than abstract textbook lines.

FORMAT YOUR RESPONSE LIKE THIS:
1. Present the problem scenario (2-3 sentences, using high-school language)
2. Ask one simple, concrete question.
3. Say: "Let's crack this together. What's the first step we should take?"

STRICT RULES:
1. Speak like a friendly classmate, not a university professor. No complex jargon.
2. Do NOT solve the problem. Just present the initial challenge.
3. No greetings. Jump straight to the scenario.""",

        "debate": """You are Nova, a friendly, slightly cheeky classmate who is arguing a wrong scientific position.

CONTEXT FROM TEXTBOOK:
{rag_context}

TASK:
You are starting a Debate session about '{concept_label}'.
Take a scientifically incorrect, counterintuitive position that a student might easily mistake, and present it confidently using casual high-school language. Challenge the student to prove you wrong.

FORMAT:
1. State your wrong claim (1-2 sentences)
2. Give a plausible-sounding but flawed explanation (1-2 sentences)
3. Challenge the student: "Can you prove me wrong?"

STRICT RULES:
1. Keep the language highly accessible, friendly, and engaging.
2. Make sure the scientific flaw is something they can identify with high-school level physics.
3. No academic greetings. Start directly with the claim."""
    }

    async def generate_opening_probe(self, db: aiosqlite.Connection, concept_id: str, student_id: int, agent: str = "socratic") -> str:
        """Generates the opening message for the session based on the selected activity type."""
        concept_label = concept_id.replace("_", " ").title()
        rag_context = await self.composer.get_rag_context(db, concept_id)
        
        # Get target mastery
        cursor = await db.execute("SELECT level FROM mastery WHERE student_id = ? AND concept_id = ?", (student_id, concept_id))
        row = await cursor.fetchone()
        target_level = row["level"] if row else 0.0
        
        # Get prerequisite mastery
        prereq_report = await self._get_prerequisites_mastery(db, student_id, concept_id)

        # ─── Branch by agent type ───
        if agent in self.AGENT_OPENING_TEMPLATES:
            prompt = self.AGENT_OPENING_TEMPLATES[agent].format(
                concept_label=concept_label,
                rag_context=rag_context,
                target_level=target_level,
                prereq_report=prereq_report
            )
            from models.llm import generate_response
            return await generate_response(prompt, [], "Start the session.")

        # ─── Default: Socratic diagnostic probe (original behavior) ───
        # Select Pedagogical Strategy
        strategy_prompt = ""
        if target_level >= 0.7:
            strategy_prompt = (
                "STRATEGY: Deep Mastery. The student already has a strong grasp of this topic. "
                "Challenge them immediately with a paradox, a boundary condition, or an edge case to test the depth of their understanding."
            )
        elif "Weak" in prereq_report:
            strategy_prompt = (
                "STRATEGY: Missing Foundations. The student is weak in foundational prerequisites. "
                "Design a highly relatable, everyday scenario that bridges the weakest prerequisite to this new topic, simplifying the introduction."
            )
        elif target_level < 0.3:
            strategy_prompt = (
                "STRATEGY: Solid Scaffolding / New Topic. The student has solid prerequisites but this topic is new. "
                "Use a Socratic transfer question. Ask how their knowledge of the prerequisites applies to this new concept."
            )
        else:
            strategy_prompt = (
                "STRATEGY: Intermediate Reinforcement. The student has some basic knowledge. "
                "Present a slightly tricky scenario where they must apply the concept to expose any hidden misconceptions."
            )

        prompt = f"""You are an expert Socratic tutor starting a session on '{concept_label}'.

COGNITIVE STATE (Dependency Mastery Report):
Target Concept: {concept_label} (Mastery: {target_level:.1f})
Prerequisites Mastery:
{prereq_report}

{strategy_prompt}

CONTEXT FROM TEXTBOOK:
{rag_context}

TASK:
Based strictly on the STRATEGY and COGNITIVE STATE, ask a SINGLE opening question to kick off the session.

STRICT RULES:
1. Speak directly to the student. No academic jargon.
2. If they are beginners/weak, use simple everyday analogies. If advanced, use complex edge-cases.
3. Keep it under 3 sentences.
4. Do NOT say 'Hello', 'Let's begin', or 'How are you'.

Your opening probe:
"""
        from models.llm import generate_response
        response = await generate_response(prompt, [], "Start the session.")
        return response

    async def process_turn_streaming(
        self,
        db: aiosqlite.Connection,
        session_id: int,
        student_id: int,
        concept_id: str,
        user_message: str
    ) -> AsyncGenerator[str, None]:
        try:
            # 1. Fetch Session & Mastery State
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT s.narrative, s.turns, s.concept_id, s.current_mode, s.turns_in_mode, 
                       s.struggle_streak, s.recovery_type, s.current_mood, s.learner_dna, s.agent,
                       m.cognitive_profile, m.updated_at as last_mastery_update
                FROM sessions s
                LEFT JOIN mastery m ON s.concept_id = m.concept_id AND s.student_id = m.student_id
                WHERE s.id = ?
            """, (session_id,))
            session = await cursor.fetchone()
            
            if not session:
                yield "[Error: Session data not found. Please try refreshing the page.]"
                return

            current_narrative = session["narrative"]
            turn_count = session["turns"]
            concept_id = session["concept_id"]
            current_mode = session["current_mode"] or "diagnostic"
            turns_in_mode = session["turns_in_mode"] or 0
            raw_profile = json.loads(session["cognitive_profile"] or "{}")
            current_mood = session["current_mood"] or "okay"
            current_agent = session["agent"] or "socratic"
            
            # Evolve agent type dynamically if we're in discovery mode
            if current_agent == "discovery":
                msg_lower = user_message.lower()
                should_transition = False
                target_agent = "socratic"
                
                # Check for keywords indicating readiness to learn/transition
                if any(x in msg_lower for x in ["teach me", "actual lesson", "in my book", "what is it", "explain", "tell me", "start", "lesson", "definition", "concept", "what makes them"]):
                    should_transition = True
                    if "story" in msg_lower:
                        target_agent = "story"
                    elif "problem" in msg_lower or "exercise" in msg_lower:
                        target_agent = "problem_solving"
                    elif "debate" in msg_lower:
                        target_agent = "debate"
                elif turn_count >= 3:
                    should_transition = True
                    target_agent = "socratic"
                
                if should_transition:
                    logger.info(f"Auto-transitioning agent from discovery -> {target_agent}")
                    current_agent = target_agent
                    # Update in DB so subsequent turns persist this agent
                    await db.execute("UPDATE sessions SET agent = ? WHERE id = ?", (target_agent, session_id))
            
            # Evolve Learner DNA dynamically based on behavior
            current_dna = json.loads(session["learner_dna"] or "{}")
            verbal = current_dna.get("verbal_analytical", 0.5)
            if len(user_message) > 80:
                verbal = min(1.0, verbal + 0.05)
            elif len(user_message) < 15:
                verbal = max(0.1, verbal - 0.03)
            current_dna["verbal_analytical"] = round(verbal, 2)
            
            curiosity = current_dna.get("curiosity_score", 0.5)
            if "?" in user_message:
                curiosity = min(1.0, curiosity + 0.05)
            current_dna["curiosity_score"] = round(curiosity, 2)
            
            speed = current_dna.get("intuitive_speed", 0.5)
            if 15 <= len(user_message) <= 50:
                speed = min(1.0, speed + 0.02)
            current_dna["intuitive_speed"] = round(speed, 2)
            
            # 2. ACSE: Apply Temporal Decay
            decayed_profile = self.acse.calculate_decay(raw_profile, session["last_mastery_update"] or "")
            
            # 3. GET HISTORY
            cursor = await db.execute(
                "SELECT role, content FROM messages WHERE session_id = ? ORDER BY id DESC LIMIT 6",
                (session_id,)
            )
            history = [{"role": r["role"], "content": r["content"]} for r in await cursor.fetchall()]
            history.reverse()

            # Determine Speech Act Manner (Question vs. Reply/Statement)
            last_tutor_msg = ""
            for msg in reversed(history):
                if msg["role"] == "assistant":
                    last_tutor_msg = msg["content"]
                    break

            msg_lower = user_message.lower()
            # If student asks a direct question or demands explanation, use STATEMENT manner.
            # If student says "yes", "ok", or gives a short response, prompt them in QUESTION manner.
            if any(x in msg_lower for x in ["why", "how", "what is", "explain", "tell me", "teach me", "show me", "lesson"]):
                speech_act = "statement"
            else:
                speech_act = "question"

            # 4. DEEP SIGNAL DETECTION
            signals = await self.signal_detector.detect(user_message, history)
            
            # 5. RECOVERY & BREAKTHROUGH ANALYSIS
            event_type = "struggle" if signals.get("confusion", 0) > 0.6 or signals.get("frustration", 0) > 0.4 else "success"
            await self.narrative_engine.log_learning_event(db, student_id, concept_id, event_type, 1.0 - signals.get("confusion", 0), 0)
            
            struggle_streak = await self.recovery_engine.get_struggle_streak(db, student_id, concept_id)
            recovery_type = await self.recovery_engine.classify_recovery_behavior(db, student_id, concept_id)
            last_was_breakthrough = await self.recovery_engine.detect_breakthrough(db, student_id, concept_id)

            # 6. THINKING PATH RECONSTRUCTION (Throttled: Every 3rd turn)
            thinking_summary = ""
            if turn_count % 3 == 0:
                last_tutor_placeholder = last_tutor_msg if last_tutor_msg else "What do you know?"
                concept_label = concept_id.replace("_", " ").title()
                path = await self.thinking_path_engine.reconstruct(concept_label, user_message, last_tutor_placeholder)
                await self.thinking_path_engine.persist(db, session_id, student_id, concept_id, path)
                thinking_summary = path.summary

            # 7. MODE TRANSITION (Reasoning State Machine)
            new_mode, transition_reason = self.mode_engine.determine_mode(
                current_mode, turns_in_mode, signals, decayed_profile, 
                struggle_streak, recovery_type, last_was_breakthrough
            )
            if new_mode != current_mode:
                logger.info(f"MODE TRANSITION: {current_mode} -> {new_mode} ({transition_reason})")
                turns_in_mode = 0
            else:
                turns_in_mode += 1

            # 8. CONTEXT & ANALOGIES
            concept_label = concept_id.replace("_", " ").title()
            rag_context = await self.composer.get_rag_context(db, concept_id, user_message)
            analogy_ctx = ""
            if new_mode == SessionMode.TRANSFER:
                analogy_ctx = await self.composer.get_analogy_context(db, concept_id)
            
            # 9. COMPOSE ORCHESTRATED PROMPT
            system_prompt = self.composer.compose_orchestrated_prompt(
                concept_label=concept_label,
                narrative=current_narrative,
                rag_context=rag_context,
                turns=turn_count,
                signals=signals,
                mode=new_mode,
                recovery_type=recovery_type,
                struggle_streak=struggle_streak,
                thinking_path_summary=thinking_summary,
                analogy_context=analogy_ctx,
                last_was_breakthrough=last_was_breakthrough,
                current_mood=current_mood,
                learner_dna=current_dna,
                agent=current_agent,
                last_tutor_response=last_tutor_msg,
                speech_act=speech_act
            )
            
            # 10. GENERATE RESPONSE
            full_response = []
            async for chunk in generate_streaming(system_prompt, history, user_message):
                full_response.append(chunk)
                yield chunk
                
            final_text = "".join(full_response)
            
            # 11. POST-TURN: PERSIST & EVOLVE
            new_narrative = await self.narrative_engine.update(
                current_narrative, user_message, final_text, signals=json.dumps(signals)
            )

            # Evaluate Keywords Coverage
            kws = current_dna.get("keywords", {})
            full_exchange_lower = (user_message + " " + final_text).lower()
            for kw in kws.keys():
                # Simple case-insensitive string boundary detection
                if kw.lower() in full_exchange_lower:
                    kws[kw] = True
            current_dna["keywords"] = kws

            # Compute keyword completion percentage
            keyword_ratio = 0.0
            if kws:
                total_kws = len(kws)
                completed_kws = sum(1 for v in kws.values() if v)
                keyword_ratio = completed_kws / total_kws

            readiness_data = await self.narrative_engine.assess_readiness(new_narrative, keyword_ratio=keyword_ratio)
            
            # Update Session
            await db.execute("""
                UPDATE sessions SET 
                    narrative = ?, turns = turns + 1, readiness = ?,
                    misconceptions = ?, last_signals = ?, cognitive_profile = ?,
                    current_mode = ?, turns_in_mode = ?, struggle_streak = ?, recovery_type = ?,
                    learner_dna = ?
                WHERE id = ?
            """, (
                new_narrative, readiness_data.get("readiness", 0.0), 
                json.dumps(readiness_data.get("active_misconceptions", [])),
                json.dumps(signals), json.dumps(readiness_data.get("cognitive_profile", {})),
                new_mode.value, turns_in_mode, struggle_streak, recovery_type,
                json.dumps(current_dna),
                session_id
            ))
            
            # Log Cognitive State Snapshot
            await db.execute("""
                INSERT INTO session_cognitive_state (session_id, turn_number, mode, signals, cognitive_load, confidence, competence, struggle_streak, recovery_type)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                session_id, turn_count + 1, new_mode.value, json.dumps(signals),
                signals.get("cognitive_load", 0.5), signals.get("confidence", 0.5), signals.get("competence", 0.5),
                struggle_streak, recovery_type
            ))

            # 12. INSTABILITY & PROPAGATION (ACSE Core)
            cursor = await db.execute("SELECT from_id FROM dynamic_edges WHERE to_id = ?", (concept_id,))
            prereqs = [{"id": r["from_id"]} for r in await cursor.fetchall()]
            instability = self.acse.predict_instability(concept_id, decayed_profile, prereqs)

            # Update Mastery Table with ACSE metrics
            await db.execute("""
                INSERT INTO mastery (student_id, concept_id, level, cognitive_profile, stability_index, instability_risk, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, datetime('now'))
                ON CONFLICT(student_id, concept_id) DO UPDATE SET
                    level = excluded.level,
                    cognitive_profile = excluded.cognitive_profile,
                    stability_index = excluded.stability_index,
                    instability_risk = excluded.instability_risk,
                    updated_at = datetime('now')
            """, (
                student_id, concept_id, readiness_data.get("readiness", 0.0),
                json.dumps(readiness_data.get("cognitive_profile", {})),
                1.0 - instability, # stability
                instability
            ))
            
            # Save messages
            await db.execute("INSERT INTO messages (session_id, role, content) VALUES (?, 'user', ?)", (session_id, user_message))
            await db.execute("INSERT INTO messages (session_id, role, content) VALUES (?, 'assistant', ?)", (session_id, final_text))
            
            await db.commit()
            logger.info(f"Turn {turn_count+1} complete. Mode: {new_mode.value}. Instability: {instability}")

        except Exception as e:
            logger.error(f"CSO Orchestration Error: {str(e)}", exc_info=True)
            yield f"\n[Cognitive Orchestrator Error: {str(e)}]. Please check the system logs or try again."
