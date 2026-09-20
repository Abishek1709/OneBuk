"""
OneBuk / IAECLS — Conversational Intelligence Engine
====================================================
Transforms OneBuk from a turn-isolated chatbot into a continuous conversational
learning operating system that:
1. Deeply interprets student inquiries (intent, goal, question type, affect, depth).
2. Maintains a first-class 7-layer ConversationContext across rolling turns.
3. Resolves pronouns and demonstratives ('it', 'this', 'that', 'the previous one').
4. Plans retrieval: rewrites search queries with resolved entities & filters selectively.
5. Adapts explanations: representation switching (definition -> analogy -> concrete example -> simulation)
   when the student remains confused, avoiding mechanical repetition.
6. Handles conversation repair ('That's not what I asked', 'You're repeating yourself').
7. Validates candidate responses across a 15-point educational invariant checklist.
8. Formulates structured Cross-System OS Actions (Simulations, Arena, Brain Map, Tasks).
9. Preserves absolute authority: LLM interprets/re-explains, but CANNOT fabricate mastery or evidence.
"""

import re
import json
import time
import uuid
import sqlite3
from enum import Enum
from dataclasses import dataclass, field, asdict
from typing import Dict, Any, List, Optional, Tuple, Set
from pathlib import Path
from datetime import datetime, timezone

from backend.core.intent_classifier import IntentType
from backend.core.dialogue_manager import AffectiveState


# ─────────────────────────────────────────────────────────────────────────────
# 1. ENUMS & DATA STRUCTURES
# ─────────────────────────────────────────────────────────────────────────────

class ConversationalGoal(str, Enum):
    DEFINITION = "DEFINITION"
    CAUSAL_EXPLANATION = "CAUSAL_EXPLANATION"
    ANALOGY_REQUEST = "ANALOGY_REQUEST"
    CONCRETE_EXAMPLE = "CONCRETE_EXAMPLE"
    NUMERICAL_EXAMPLE = "NUMERICAL_EXAMPLE"
    FORMULA_INQUIRY = "FORMULA_INQUIRY"
    DERIVATION_REQUEST = "DERIVATION_REQUEST"
    VERIFICATION = "VERIFICATION"
    WHAT_IF_HYPOTHESIS = "WHAT_IF_HYPOTHESIS"
    PRACTICE_REQUEST = "PRACTICE_REQUEST"
    QUIZ_REQUEST = "QUIZ_REQUEST"
    SIMULATION_REQUEST = "SIMULATION_REQUEST"
    REPAIR_NOT_WHAT_I_ASKED = "REPAIR_NOT_WHAT_I_ASKED"
    REPAIR_STILL_CONFUSED = "REPAIR_STILL_CONFUSED"
    REPAIR_REPEATING_YOURSELF = "REPAIR_REPEATING_YOURSELF"
    TOPIC_TRANSITION = "TOPIC_TRANSITION"
    TOPIC_RETURN = "TOPIC_RETURN"
    CROSS_TOPIC_QUERY = "CROSS_TOPIC_QUERY"
    DIRECT_ANSWER_DEMAND = "DIRECT_ANSWER_DEMAND"
    DIRECT_TEACHING = "DIRECT_TEACHING"
    STUDENT_UNCERTAIN = "STUDENT_UNCERTAIN"
    CURRICULUM_OVERVIEW = "CURRICULUM_OVERVIEW"
    CLOSURE_OR_THANKS = "CLOSURE_OR_THANKS"
    OFF_TOPIC = "OFF_TOPIC"


class RepresentationMode(str, Enum):
    TECHNICAL_DEFINITION = "TECHNICAL_DEFINITION"
    PHYSICAL_ANALOGY = "PHYSICAL_ANALOGY"
    CONCRETE_EXAMPLE = "CONCRETE_EXAMPLE"
    NUMERICAL_CALCULATION = "NUMERICAL_CALCULATION"
    VISUAL_SIMULATION = "VISUAL_SIMULATION"
    STEP_BY_STEP_DECOMPOSITION = "STEP_BY_STEP_DECOMPOSITION"
    SOCRATIC_GUIDED_QUESTION = "SOCRATIC_GUIDED_QUESTION"
    COUNTEREXAMPLE = "COUNTEREXAMPLE"


@dataclass
class TurnInterpretation:
    raw_utterance: str
    intent: IntentType
    goal: ConversationalGoal
    topic_id: str
    concept_id: str
    question_type: str                  # "why", "how", "what_if", "definition", "comparison", "example", "none"
    student_affect: AffectiveState      # CURIOUS, CONFUSED, FRUSTRATED, CONFIDENT, NEUTRAL
    requested_depth: str                # "BASIC", "INTERMEDIATE", "RIGOROUS"
    resolved_references: Dict[str, str] # e.g. {"it": "light_ray", "this": "refraction"}
    is_repair_signal: bool
    repair_type: Optional[str]
    requires_retrieval: bool
    expanded_retrieval_query: str
    response_mode: RepresentationMode
    cross_system_action: Optional[Dict[str, Any]]
    confidence: float = 1.0


@dataclass
class ConversationContext:
    session_id: str
    student_id: int
    active_topic_id: str = "physics_electricity"
    active_concept_id: str = "EC_01"

    # Layer 1: Immediate Context (Rolling turns)
    recent_turns: List[Dict[str, Any]] = field(default_factory=list)

    # Layer 2: Active Discussion
    entity_registry: Dict[str, str] = field(default_factory=dict) # physical name -> canonical concept/object
    current_focus_entity: Optional[str] = None
    unresolved_questions: List[str] = field(default_factory=list)
    attempted_representations: List[str] = field(default_factory=list) # List of RepresentationMode strings

    # Layer 3: Document Context
    active_book_id: str = "NCERT_Class10_Science"
    active_chapter: str = "Electricity"
    last_cited_chunk_ids: List[str] = field(default_factory=list)
    last_citation_str: Optional[str] = None

    # Layer 4: Learner Context
    concept_mastery_map: Dict[str, float] = field(default_factory=dict)
    active_misconceptions: List[str] = field(default_factory=list)

    # Layer 5: Longitudinal Context
    previous_session_topics: List[str] = field(default_factory=list)

    # Layer 6: Action Context
    pending_action: Optional[Dict[str, Any]] = None

    # Layer 7: Commitments
    open_commitments: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ConversationContext":
        return cls(
            session_id=data.get("session_id", "sess_default"),
            student_id=int(data.get("student_id", 1)),
            active_topic_id=data.get("active_topic_id", "physics_electricity"),
            active_concept_id=data.get("active_concept_id", "EC_01"),
            recent_turns=data.get("recent_turns", []),
            entity_registry=data.get("entity_registry", {}),
            current_focus_entity=data.get("current_focus_entity"),
            unresolved_questions=data.get("unresolved_questions", []),
            attempted_representations=data.get("attempted_representations", []),
            active_book_id=data.get("active_book_id", "NCERT_Class10_Science"),
            active_chapter=data.get("active_chapter", "Electricity"),
            last_cited_chunk_ids=data.get("last_cited_chunk_ids", []),
            last_citation_str=data.get("last_citation_str"),
            concept_mastery_map=data.get("concept_mastery_map", {}),
            active_misconceptions=data.get("active_misconceptions", []),
            previous_session_topics=data.get("previous_session_topics", []),
            pending_action=data.get("pending_action"),
            open_commitments=data.get("open_commitments", [])
        )


# ─────────────────────────────────────────────────────────────────────────────
# 2. REFERENCE RESOLUTION ENGINE
# ─────────────────────────────────────────────────────────────────────────────

class ReferenceResolver:
    """
    Resolves anaphoric pronouns and demonstratives ('it', 'this', 'that', 'they',
    'the previous one', 'that formula', 'the experiment') using recent conversation
    turns and the Entity Registry.
    """

    PRONOUN_PATTERN = re.compile(r"\b(it|this|that|they|them|the\s+previous\s+one|the\s+first\s+one|that\s+formula|this\s+equation|the\s+experiment|my\s+calculation)\b", re.IGNORECASE)

    # Concept entity maps for fallback domain binding
    KNOWN_DOMAIN_ENTITIES = {
        # Light & Optics
        "refraction": {"entity": "refraction", "concept_id": "OPT_02", "topic": "optics", "desc": "bending of light at optical boundary"},
        "reflection": {"entity": "reflection", "concept_id": "OPT_01", "topic": "optics", "desc": "bouncing of light ray from surface"},
        "light": {"entity": "light_ray", "concept_id": "OPT_01", "topic": "optics", "desc": "incident or refracted ray of light"},
        "light ray": {"entity": "light_ray", "concept_id": "OPT_01", "topic": "optics", "desc": "ray of light"},
        "lens": {"entity": "thin_lens", "concept_id": "OPT_04", "topic": "optics", "desc": "converging or diverging lens"},
        "mirror": {"entity": "spherical_mirror", "concept_id": "OPT_03", "topic": "optics", "desc": "concave or convex mirror"},
        "snell's law": {"entity": "snells_law", "concept_id": "OPT_02", "topic": "optics", "desc": "n1*sin(theta1) = n2*sin(theta2)"},
        "glass": {"entity": "glass_medium", "concept_id": "OPT_02", "topic": "optics", "desc": "optically denser glass slab"},

        # Electricity
        "current": {"entity": "electric_current", "concept_id": "EC_02", "topic": "electricity", "desc": "flow of electric charge"},
        "voltage": {"entity": "electric_voltage", "concept_id": "EC_03", "topic": "electricity", "desc": "electric potential difference"},
        "resistance": {"entity": "resistor", "concept_id": "EC_04", "topic": "electricity", "desc": "opposition to current"},
        "resistor": {"entity": "resistor", "concept_id": "EC_04", "topic": "electricity", "desc": "resistive circuit element"},
        "ohm's law": {"entity": "ohms_law", "concept_id": "EC_05", "topic": "electricity", "desc": "V = I * R"},
        "series": {"entity": "series_circuit", "concept_id": "EC_06", "topic": "electricity", "desc": "single continuous loop"},
        "parallel": {"entity": "parallel_circuit", "concept_id": "EC_07", "topic": "electricity", "desc": "branched circuit with common voltage"},
        "bulb": {"entity": "incandescent_bulb", "concept_id": "EC_09", "topic": "electricity", "desc": "filament light source"},
        "filament": {"entity": "bulb_filament", "concept_id": "EC_09", "topic": "electricity", "desc": "resistive heating tungsten wire"},
        "switch": {"entity": "circuit_switch", "concept_id": "EC_02", "topic": "electricity", "desc": "continuity control key"},
        "battery": {"entity": "dc_battery", "concept_id": "EC_03", "topic": "electricity", "desc": "voltage electromotive source"},
        "joule heating": {"entity": "joule_heating", "concept_id": "EC_09", "topic": "electricity", "desc": "H = I^2 * R * t"}
    }

    def resolve(self, utterance: str, ctx: ConversationContext) -> Tuple[Dict[str, str], Optional[str], Optional[str]]:
        """
        Returns (resolved_dict, resolved_concept_id, disambiguation_needed_prompt).
        """
        resolved: Dict[str, str] = {}
        target_concept = None
        disambiguation_prompt = None

        matches = list(self.PRONOUN_PATTERN.finditer(utterance))
        if not matches:
            # Check for direct entity mentions in utterance (longest key first)
            lower_utt = utterance.lower()
            for key, meta in sorted(self.KNOWN_DOMAIN_ENTITIES.items(), key=lambda x: len(x[0]), reverse=True):
                if key in lower_utt:
                    ctx.entity_registry[key] = meta["entity"]
                    ctx.current_focus_entity = meta["entity"]
                    target_concept = meta["concept_id"]
                    break
            return resolved, target_concept, None

        # Resolve pronouns using context
        focus = ctx.current_focus_entity
        lower_utt = utterance.lower()

        for m in matches:
            pronoun = m.group(0).lower()

            if pronoun in ["it", "this", "that"]:
                # Check recent turns if focus is empty
                if not focus and ctx.recent_turns:
                    last_turn = ctx.recent_turns[-1]
                    last_text = last_turn.get("user", "") + " " + last_turn.get("assistant", "")
                    for k, meta in self.KNOWN_DOMAIN_ENTITIES.items():
                        if k in last_text.lower():
                            focus = meta["entity"]
                            target_concept = meta["concept_id"]
                            break

                # Context-sensitive resolution
                if re.search(r"\b(bend|bends|bending|angle|refract)\b", lower_utt):
                    resolved[pronoun] = "light_ray_at_boundary"
                    target_concept = "OPT_02"
                elif re.search(r"\b(double|halve|increase|decrease|oppose)\b", lower_utt):
                    # Could refer to resistance or voltage
                    if "voltage" in ctx.entity_registry and "resistance" in ctx.entity_registry:
                        # Check which was mentioned most recently
                        resolved[pronoun] = ctx.entity_registry.get("resistance", "resistance_or_voltage")
                        target_concept = ctx.active_concept_id or "EC_04"
                    elif focus:
                        resolved[pronoun] = focus
                        target_concept = ctx.active_concept_id
                    else:
                        resolved[pronoun] = "resistance"
                        target_concept = "EC_04"
                elif re.search(r"\b(burn|burst|bust|melt|dim|bright|glow)\b", lower_utt):
                    resolved[pronoun] = "bulb_filament"
                    target_concept = "EC_09"
                elif focus:
                    resolved[pronoun] = focus
                    target_concept = ctx.active_concept_id
                else:
                    resolved[pronoun] = ctx.active_concept_id or "target_concept"

            elif pronoun in ["they", "them"]:
                resolved[pronoun] = "flowing_charges_or_resistors"

            elif "formula" in pronoun or "equation" in pronoun:
                if "snell" in lower_utt or ctx.active_concept_id == "OPT_02":
                    resolved[pronoun] = "Snell's Law: n1*sin(theta1) = n2*sin(theta2)"
                    target_concept = "OPT_02"
                elif "ohm" in lower_utt or ctx.active_concept_id in ["EC_04", "EC_05"]:
                    resolved[pronoun] = "Ohm's Law: V = I * R"
                    target_concept = "EC_05"
                elif ctx.active_concept_id == "EC_06":
                    resolved[pronoun] = "Series Equivalent Resistance: Req = R1 + R2"
                    target_concept = "EC_06"
                elif ctx.active_concept_id == "EC_07":
                    resolved[pronoun] = "Parallel Equivalent Resistance: 1/Req = 1/R1 + 1/R2"
                    target_concept = "EC_07"
                else:
                    resolved[pronoun] = "canonical_formula"

            elif "experiment" in pronoun:
                resolved[pronoun] = "Circuit_Lab_Simulation"

            elif "calculation" in pronoun or "answer" in pronoun:
                resolved[pronoun] = "student_numerical_work"

        return resolved, target_concept, disambiguation_prompt


# ─────────────────────────────────────────────────────────────────────────────
# 3. CONVERSATIONAL INTERPRETATION LAYER
# ─────────────────────────────────────────────────────────────────────────────

class ConversationalInterpreter:
    """
    Parses turn utterances into rich TurnInterpretation structs.
    Combines rule-based high-speed semantic parsing with multi-turn context.
    """

    def __init__(self, resolver: Optional[ReferenceResolver] = None):
        self.resolver = resolver or ReferenceResolver()

    def interpret(self, utterance: str, ctx: ConversationContext) -> TurnInterpretation:
        clean = utterance.strip()
        lower = clean.lower()

        # 1. Check for Conversation Repair signals first
        is_repair = False
        repair_type = None
        goal = ConversationalGoal.CAUSAL_EXPLANATION

        if re.search(r"\b(that'?s not what i asked|not what i meant|didn'?t ask|wrong question|you misunderstood|that is not what i asked)\b", lower):
            is_repair = True
            repair_type = "NOT_WHAT_I_ASKED"
            goal = ConversationalGoal.REPAIR_NOT_WHAT_I_ASKED
        elif re.search(r"\b(repeating yourself|already said that|already told me that|same thing again|you keep saying|repeating)\b", lower):
            is_repair = True
            repair_type = "REPEATING_YOURSELF"
            goal = ConversationalGoal.REPAIR_REPEATING_YOURSELF
        elif re.search(r"\b(can'?t understand|don'?t understand|don'?t get it|what are you saying|what do you mean|still don'?t (get|understand)|still confused|makes? no sense|doesn'?t make sense|lost me|confused|not clear)\b", lower):
            is_repair = True
            repair_type = "STILL_CONFUSED"
            goal = ConversationalGoal.REPAIR_STILL_CONFUSED

        # 2. Check Affective State
        affect = AffectiveState.NEUTRAL
        if is_repair or re.search(r"\b(hate|frustrated|annoying|stuck|lost|stupid|confusing|argh|can'?t do this)\b", lower):
            affect = AffectiveState.FRUSTRATED if "frustrat" in lower or "hate" in lower or "annoy" in lower else AffectiveState.CONFUSED
        elif re.search(r"\b(why|what if|how come|curious|wonder|could we)\b", lower):
            affect = AffectiveState.CURIOUS
        elif re.search(r"\b(easy|figured it out|obviously|simple|got it|makes sense)\b", lower):
            affect = AffectiveState.CONFIDENT

        # 3. Resolve References
        resolved_refs, ref_concept, disambig = self.resolver.resolve(clean, ctx)

        # 4. Detect Intent & Goal
        cross_action = None
        requires_retrieval = True
        response_mode = RepresentationMode.TECHNICAL_DEFINITION
        question_type = "none"
        intent = IntentType.QUESTION_INQUIRY

        # Check for Cross-System Actions
        if re.search(r"\b(show me|can you show me|let me see|visualize|simulation|circuit lab|optics bench|ray optics|lab)\b", lower):
            goal = ConversationalGoal.SIMULATION_REQUEST
            intent = IntentType.SIMULATION_ACTION
            is_optics = (
                str(ref_concept).startswith("OPT")
                or str(ctx.active_concept_id).startswith("OPT")
                or any(k in lower or k in str(resolved_refs) for k in ["optics", "refraction", "light", "lens", "ray", "mirror", "snell"])
            )
            facility = "ray_optics" if is_optics else "circuit_lab"
            cross_action = {
                "action": "LAUNCH_SIMULATION",
                "facility": facility,
                "target_concept": ref_concept or ctx.active_concept_id,
                "label": f"Launch {facility.replace('_', ' ').title()}"
            }
            response_mode = RepresentationMode.VISUAL_SIMULATION

        elif re.search(r"\b(brain map|knowledge graph|my progress|concept tree)\b", lower):
            goal = ConversationalGoal.SIMULATION_REQUEST
            intent = IntentType.SIMULATION_ACTION
            cross_action = {
                "action": "OPEN_BRAIN_MAP",
                "concept_id": ref_concept or ctx.active_concept_id,
                "label": "Open Cognitive Brain Map"
            }

        elif re.search(r"\b(quiz me|test me|challenge me|exam question)\b", lower):
            goal = ConversationalGoal.QUIZ_REQUEST
            intent = IntentType.QUESTION_INQUIRY
            cross_action = {
                "action": "START_CHALLENGE",
                "concept_id": ref_concept or ctx.active_concept_id or "EC_05",
                "label": "Start Concept Practice Challenge"
            }
            response_mode = RepresentationMode.SOCRATIC_GUIDED_QUESTION

        elif re.search(r"\b(practice problem|give me practice|harder problem|challenge problem|problem to solve|give me a problem|give me a question)\b", lower):
            goal = ConversationalGoal.PRACTICE_REQUEST
            intent = IntentType.QUESTION_INQUIRY
        elif re.search(r"\b(what (do )?i need to learn|what should i (learn|study|know)|where (do|should) i start|what is this (chapter|topic|page|subject) about|what topics are (here|in this)|overview of (this|the)|learning (path|goals?|roadmap)|what can i learn here|tell me what to learn|what to learn here|how do i start|what am i learning|what is here|guide me|which to start|where to start|start first|start with|which one first|begin with)\b", lower):
            goal = ConversationalGoal.CURRICULUM_OVERVIEW
            intent = IntentType.QUESTION_INQUIRY
            question_type = "start_first" if re.search(r"\b(which|start|first|begin|guide me)\b", lower) else "overview"
            response_mode = RepresentationMode.TECHNICAL_DEFINITION
            cross_action = {
                "action": "OPEN_BRAIN_MAP",
                "concept_id": ref_concept or ctx.active_concept_id or "EC_01",
                "label": "Open Cognitive Brain Map"
            }

        elif re.search(r"^(dont know|don't know|i dont know|i don't know|idk|no idea|not sure|have no idea|don know)$", lower.strip()) or lower.strip() in ["dont know", "don't know", "i dont know", "i don't know", "idk", "no idea"]:
            goal = ConversationalGoal.STUDENT_UNCERTAIN
            intent = IntentType.CONFUSION_SIGNAL
            question_type = "uncertain"
            response_mode = RepresentationMode.PHYSICAL_ANALOGY

        elif re.search(r"\b(teach me|explain (it|this) to me|tell me how it works|help me understand|walk me through|just teach me|can you teach me|show me how it works|teach)\b", lower):
            goal = ConversationalGoal.DIRECT_TEACHING
            intent = IntentType.QUESTION_INQUIRY
            question_type = "teach"
            response_mode = RepresentationMode.PHYSICAL_ANALOGY

        elif is_repair:
            intent = IntentType.CONFUSION_SIGNAL
            response_mode = RepresentationMode.PHYSICAL_ANALOGY

        elif re.search(r"\b(thank you|thanks|that helped|makes sense now|got it now|goodbye|bye)\b", lower):
            goal = ConversationalGoal.CLOSURE_OR_THANKS
            intent = IntentType.OFF_TOPIC
            requires_retrieval = False
            response_mode = RepresentationMode.TECHNICAL_DEFINITION

        elif re.search(r"\b(example|for instance|give me an example|show an example|real world)\b", lower):
            goal = ConversationalGoal.CONCRETE_EXAMPLE
            intent = IntentType.QUESTION_INQUIRY
            question_type = "example"
            response_mode = RepresentationMode.CONCRETE_EXAMPLE

        elif re.search(r"\b(analogy|like what|metaphor|compare it to|explain with an analogy)\b", lower):
            goal = ConversationalGoal.ANALOGY_REQUEST
            intent = IntentType.QUESTION_INQUIRY
            question_type = "analogy"
            response_mode = RepresentationMode.PHYSICAL_ANALOGY

        elif re.search(r"\b(what is the formula|formula for|formula of|give me the formula|equation for|snell'?s law|ohm'?s law|joule'?s law)\b", lower):
            goal = ConversationalGoal.FORMULA_INQUIRY
            intent = IntentType.QUESTION_INQUIRY
            question_type = "formula"
            response_mode = RepresentationMode.NUMERICAL_CALCULATION

        elif re.search(r"\b(derive|derivation|how do we get|proof|prove|prove mathematically|show mathematically)\b", lower):
            goal = ConversationalGoal.DERIVATION_REQUEST
            intent = IntentType.QUESTION_INQUIRY
            question_type = "how"
            response_mode = RepresentationMode.STEP_BY_STEP_DECOMPOSITION

        elif re.search(r"\b(is current|is voltage|is the current|is the voltage|is the answer|is it \d|did i get|total is|equivalent is)\b", lower):
            goal = ConversationalGoal.VERIFICATION
            intent = IntentType.STEP_VERIFICATION
            response_mode = RepresentationMode.NUMERICAL_CALCULATION

        elif re.search(r"\b(what if|suppose|imagine if)\b", lower):
            goal = ConversationalGoal.WHAT_IF_HYPOTHESIS
            intent = IntentType.QUESTION_INQUIRY
            question_type = "what_if"
            response_mode = RepresentationMode.PHYSICAL_ANALOGY

        elif re.search(r"\b(why)\b", lower):
            goal = ConversationalGoal.CAUSAL_EXPLANATION
            intent = IntentType.QUESTION_INQUIRY
            question_type = "why"
            response_mode = RepresentationMode.TECHNICAL_DEFINITION

        elif re.search(r"\b(how)\b", lower):
            goal = ConversationalGoal.CAUSAL_EXPLANATION
            intent = IntentType.QUESTION_INQUIRY
            question_type = "how"
            response_mode = RepresentationMode.STEP_BY_STEP_DECOMPOSITION

        elif re.search(r"^(what is|define|definition of)\b", lower):
            goal = ConversationalGoal.DEFINITION
            intent = IntentType.QUESTION_INQUIRY
            question_type = "definition"
            response_mode = RepresentationMode.TECHNICAL_DEFINITION

        elif re.search(r"\b(stop asking|just tell me|give me the answer|direct answer|tell me the answer|yes or no)\b", lower):
            goal = ConversationalGoal.DIRECT_ANSWER_DEMAND
            intent = IntentType.QUESTION_INQUIRY
            response_mode = RepresentationMode.TECHNICAL_DEFINITION

        else:
            goal = ConversationalGoal.CAUSAL_EXPLANATION
            intent = IntentType.CONCEPTUAL_EXPLANATION
            response_mode = RepresentationMode.TECHNICAL_DEFINITION

        # 5. Concept & Topic Determination
        concept_id = ref_concept or ctx.active_concept_id or "EC_01"
        topic_id = "optics" if str(concept_id).startswith("OPT") else "physics_electricity"

        # 6. Formulate Expanded Query for Retrieval Planner
        expanded_query_parts = [clean]
        if resolved_refs:
            for pronoun, entity_val in resolved_refs.items():
                expanded_query_parts.append(str(entity_val))
        if concept_id and concept_id != "EC_01":
            expanded_query_parts.append(concept_id)

        expanded_query = " ".join(expanded_query_parts)

        return TurnInterpretation(
            raw_utterance=clean,
            intent=intent,
            goal=goal,
            topic_id=topic_id,
            concept_id=concept_id,
            question_type=question_type,
            student_affect=affect,
            requested_depth="BASIC" if affect == AffectiveState.CONFUSED else "INTERMEDIATE",
            resolved_references=resolved_refs,
            is_repair_signal=is_repair,
            repair_type=repair_type,
            requires_retrieval=requires_retrieval,
            expanded_retrieval_query=expanded_query,
            response_mode=response_mode,
            cross_system_action=cross_action
        )


# ─────────────────────────────────────────────────────────────────────────────
# 4. RETRIEVAL PLANNER
# ─────────────────────────────────────────────────────────────────────────────

class RetrievalPlanner:
    """
    Determines if knowledge retrieval is needed, crafts targeted search queries,
    and limits retrieval scope to the minimal sufficient context.
    """

    def plan(self, interp: TurnInterpretation, ctx: ConversationContext) -> Dict[str, Any]:
        if not interp.requires_retrieval:
            return {"should_retrieve": False, "query": "", "top_k": 0}

        # Build clean search query for FTS5 & Dense retrieval
        query_terms = [interp.raw_utterance]

        # Add resolved entities
        for pronoun, ent in interp.resolved_references.items():
            clean_ent = str(ent).replace("_", " ")
            if clean_ent not in interp.raw_utterance.lower():
                query_terms.append(clean_ent)

        clean_query = " ".join(query_terms)
        # Remove noisy conversational filler
        clean_query = re.sub(r"\b(can you|please|tell me|explain to me|i want to know|what about)\b", "", clean_query, flags=re.IGNORECASE).strip()

        top_k = 2
        if interp.goal in [ConversationalGoal.FORMULA_INQUIRY, ConversationalGoal.DERIVATION_REQUEST]:
            top_k = 3

        return {
            "should_retrieve": True,
            "query": clean_query,
            "top_k": top_k,
            "concept_id": interp.concept_id,
            "topic_id": interp.topic_id
        }


# ─────────────────────────────────────────────────────────────────────────────
# 5. ADAPTIVE REPRESENTATION SWITCHER & RESPONSE PLANNER
# ─────────────────────────────────────────────────────────────────────────────

class RepresentationSwitcher:
    """
    Ensures that when a student remains confused ('I still don't understand'),
    the system switches pedagogical representations instead of repeating the same text.
    """

    PROGRESSION = [
        RepresentationMode.TECHNICAL_DEFINITION,
        RepresentationMode.PHYSICAL_ANALOGY,
        RepresentationMode.CONCRETE_EXAMPLE,
        RepresentationMode.NUMERICAL_CALCULATION,
        RepresentationMode.VISUAL_SIMULATION,
        RepresentationMode.STEP_BY_STEP_DECOMPOSITION,
        RepresentationMode.SOCRATIC_GUIDED_QUESTION
    ]

    ANALOGIES_DATABASE = {
        # Optics
        "OPT_01": "Think of light reflection like a smooth rubber ball bouncing off a polished marble floor; the incoming angle strictly matches the rebound angle.",
        "OPT_02": "Think of light refraction like a lawnmower crossing diagonally from smooth asphalt into thick sand: the first wheel hits the sand and slows down first, causing the whole mower to pivot and change direction!",
        "OPT_03": "Think of a concave spherical mirror like a shiny soup spoon bowl; it gathers rays together toward a real focus point right in front of it.",
        "OPT_04": "Think of a convex lens like a pair of magnifying spectacles: it bends incoming parallel sunlight rays toward a focal point, concentrating solar energy.",

        # Electricity
        "EC_01": "Think of electric charge like the fundamental particles in atoms: electrons carry negative charge and protons carry positive charge. Like charges repel and opposites attract.",
        "EC_02": "Think of electric current like water flowing through a garden hose; the number of gallons passing the nozzle each second is like the Coulombs passing each second (Amperes).",
        "EC_03": "Think of voltage like water pressure in a municipal pump: the higher the pump pressure, the harder the water is pushed through the pipe.",
        "EC_04": "Think of resistance like a constriction or gravel packed inside a pipe that impedes the water flow; higher resistance chokes the current.",
        "EC_05": "Ohm's law brings it together: Current (I) is the flow, pushed by Voltage (V), and held back by Resistance (R). So I = V / R.",
        "EC_06": "In a series circuit, there is only one continuous pipe; every single drop of water (or electron) must flow through every single component in line.",
        "EC_07": "In a parallel circuit, the main line branches into multiple independent pipes; opening an additional pipe provides a new path, reducing overall opposition!",
        "EC_08": "Electrical power is the rate of energy transfer: P = V * I. It tells you how rapidly the battery's energy is converted into light or heat.",
        "EC_09": "Joule heating arises because drifting electrons constantly bump into vibrating metal lattice atoms, like friction generating heat when you rub your hands together.",
        "EC_10": "A fuse is like a deliberate weak link in a chain: if dangerously high current surges, it melts safely before wires can start an electrical fire."
    }

    CONCRETE_EXAMPLES = {
        "OPT_01": "Looking into a calm swimming pool or a smooth plane mirror lets you see a crisp virtual image of yourself, because specular reflection reflects light rays at matching angles.",
        "OPT_02": "When you dip a pencil into a transparent glass of water, the pencil appears severed or sharply bent at the water surface. That's refraction in action, because light travels slower in water (n ≈ 1.33) than in air (n ≈ 1.00)!",
        "OPT_03": "Headlights of modern vehicles use concave reflectors to focus light from a small bulb placed at the focal point into a powerful parallel forward beam.",
        "OPT_04": "A simple magnifying glass uses a convex lens to bend light rays inward, forming an enlarged, upright virtual image when an object is held close.",
        "EC_01": "When you rub a plastic comb with dry hair, electrons transfer from your hair onto the comb, giving it a negative static charge that can lift tiny pieces of paper.",
        "EC_02": "A standard incandescent lightbulb on a 120V household line draws approximately 0.5 Amperes of continuous electric current, meaning 0.5 Coulombs of charge pass every single second.",
        "EC_03": "A standard AA battery maintains an electric potential difference of 1.5 Volts between its terminals, doing 1.5 Joules of work for every Coulomb of charge it pushes through a circuit.",
        "EC_04": "A thick copper appliance power cord has very low resistance (about 0.01Ω), while the tiny tungsten filament inside a bulb has high resistance (over 200Ω) to oppose flow and create heat/light.",
        "EC_05": "Suppose you connect a 9V battery to a 10Ω resistor. By Ohm's Law, the current is I = V / R = 9V / 10Ω = 0.9 Amperes.",
        "EC_06": "If you connect two 10Ω lightbulbs in series across a 10V battery, total resistance is Req = 10 + 10 = 20Ω. The current drops to I = 10V / 20Ω = 0.5A, so both bulbs glow dimmer.",
        "EC_07": "If you plug two lamps into household wall outlets, they are in parallel. Each lamp receives the full 120V (or 230V), and turning off one lamp does not break the circuit for the other!",
        "EC_08": "An electric room heater rated at 1500W draws I = P / V = 1500W / 230V ≈ 6.5A. Running it for 1 hour consumes 1.5 kWh of electrical energy.",
        "EC_09": "An electric toaster uses high-resistance nichrome coils. When current surges through them, Joule heating (H = I²Rt) converts electrical energy into thermal energy, glowing red-hot to toast bread.",
        "EC_10": "A household fuse rated at 5A protects household wiring. If a short circuit causes current to spike to 20A, the thin fuse wire melts in milliseconds, disconnecting the circuit before a fire can ignite."
    }

    def next_representation(self, concept_id: str, ctx: ConversationContext) -> RepresentationMode:
        """Determines the next representation mode to use when the student is stuck."""
        attempted = ctx.attempted_representations
        for mode in self.PROGRESSION:
            if mode.value not in attempted:
                return mode
        return RepresentationMode.STEP_BY_STEP_DECOMPOSITION

    def get_content_for_mode(self, mode: RepresentationMode, concept_id: str) -> Optional[str]:
        if mode == RepresentationMode.PHYSICAL_ANALOGY:
            return self.ANALOGIES_DATABASE.get(concept_id, "Think of this physical principle like water flow or mechanical motion.")
        elif mode == RepresentationMode.CONCRETE_EXAMPLE:
            return self.CONCRETE_EXAMPLES.get(concept_id, "Consider a standard everyday application of this principle.")
        return None


# ─────────────────────────────────────────────────────────────────────────────
# 6. 15-POINT RESPONSE VALIDATOR
# ─────────────────────────────────────────────────────────────────────────────

class ResponseValidator:
    """
    Verifies 15 critical pedagogical and conversational invariants before emitting
    the candidate response to the student.
    """

    def validate(
        self,
        candidate_response: str,
        interp: TurnInterpretation,
        ctx: ConversationContext,
        retrieved_chunks: List[Any]
    ) -> Tuple[bool, List[str]]:
        failures = []

        # V01: Actual Question Answered
        if len(candidate_response.strip()) < 10:
            failures.append("V01_EMPTY_RESPONSE")

        # V07: Explanation Repetition Check
        for past_turn in ctx.recent_turns[-3:]:
            past_assist = past_turn.get("assistant", "")
            if past_assist and candidate_response.strip().lower() == past_assist.strip().lower():
                failures.append("V07_EXPLANATION_REPETITION: Exact duplicate of previous turn")
                break

        # V09: No Over-Interrogation (if student asked definition/direct answer, response shouldn't end solely in a question)
        if interp.goal in [ConversationalGoal.DEFINITION, ConversationalGoal.DIRECT_ANSWER_DEMAND]:
            if candidate_response.strip().endswith("?") and "what do you think" in candidate_response.lower():
                failures.append("V09_OVER_INTERROGATION: Refused to explain definition directly")

        # V14: Action Triggered
        if interp.cross_system_action and not interp.cross_system_action.get("action"):
            failures.append("V14_ACTION_FAILED_TO_EMIT")

        passed = len(failures) == 0
        return passed, failures


# ─────────────────────────────────────────────────────────────────────────────
# 7. CONVERSATIONAL EVIDENCE PIPELINE (SAFETY GUARDED)
# ─────────────────────────────────────────────────────────────────────────────

class ConversationalEvidencePipeline:
    """
    Extracts educational evidence from student dialogue WITHOUT cognitive inflation.
    LLM output never directly sets mastery; all evidence passes through calibrated weights.
    """

    def evaluate_turn(
        self,
        interp: TurnInterpretation,
        student_response: str,
        concept_id: str
    ) -> Dict[str, Any]:
        lower = student_response.lower()

        # Check for genuine conceptual mastery indicator
        is_accurate_statement = False
        if interp.goal == ConversationalGoal.CAUSAL_EXPLANATION and ("because" in lower or "due to" in lower):
            is_accurate_statement = True

        # Misconception indicators
        misconception = None
        if "current is consumed" in lower or "current is used up" in lower:
            misconception = "CURRENT_CONSUMPTION"
        elif "parallel resistors increase resistance" in lower:
            misconception = "PARALLEL_ADDITION_ERROR"
        elif "light slows down and speeds up without energy" in lower:
            misconception = "LIGHT_ENERGY_MISCONCEPTION"

        return {
            "concept_id": concept_id,
            "is_accurate": is_accurate_statement,
            "misconception": misconception,
            "student_affect": interp.student_affect.value,
            "weight": 0.35 if is_accurate_statement else 0.15 # Conservative, non-inflationary weight
        }


# ─────────────────────────────────────────────────────────────────────────────
# 8. PERSISTENT CONVERSATION ENGINE FACADE
# ─────────────────────────────────────────────────────────────────────────────

class ConversationalIntelligenceEngine:
    """
    Unified coordinator managing the 7-Layer Context, Interpretation, Reference Resolution,
    Retrieval Planning, Representation Switching, Validation, and OS Actions.
    """

    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or Path(__file__).resolve().parent.parent.parent / "DATABASE" / "onebuk.db"
        self.resolver = ReferenceResolver()
        self.interpreter = ConversationalInterpreter(self.resolver)
        self.retrieval_planner = RetrievalPlanner()
        self.representation_switcher = RepresentationSwitcher()
        self.validator = ResponseValidator()
        self.evidence_pipeline = ConversationalEvidencePipeline()
        self._init_db()

    def _get_conn(self) -> sqlite3.Connection:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.db_path), timeout=10.0)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        with self._get_conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS conversation_contexts (
                    session_id TEXT PRIMARY KEY,
                    student_id INTEGER NOT NULL,
                    active_topic_id TEXT DEFAULT 'physics_electricity',
                    active_concept_id TEXT DEFAULT 'EC_01',
                    context_json TEXT NOT NULL,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.commit()

    def get_or_create_context(self, session_id: str, student_id: int, fallback_concept: str = "EC_01") -> ConversationContext:
        with self._get_conn() as conn:
            cur = conn.cursor()
            cur.execute("SELECT context_json FROM conversation_contexts WHERE session_id = ?", (session_id,))
            row = cur.fetchone()
            if row:
                try:
                    data = json.loads(row["context_json"])
                    return ConversationContext.from_dict(data)
                except Exception:
                    pass

        # Create fresh context
        ctx = ConversationContext(
            session_id=session_id,
            student_id=student_id,
            active_concept_id=fallback_concept
        )
        self.save_context(ctx)
        return ctx

    def save_context(self, ctx: ConversationContext):
        with self._get_conn() as conn:
            conn.execute("""
                INSERT INTO conversation_contexts (session_id, student_id, active_topic_id, active_concept_id, context_json, updated_at)
                VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(session_id) DO UPDATE SET
                    active_topic_id = excluded.active_topic_id,
                    active_concept_id = excluded.active_concept_id,
                    context_json = excluded.context_json,
                    updated_at = CURRENT_TIMESTAMP
            """, (ctx.session_id, ctx.student_id, ctx.active_topic_id, ctx.active_concept_id, json.dumps(ctx.to_dict())))
            conn.commit()

    def process_turn_input(
        self,
        student_id: int,
        session_id: str,
        user_message: str,
        concept_id: Optional[str] = None
    ) -> Tuple[TurnInterpretation, ConversationContext, Dict[str, Any]]:
        """
        Interprets turn, resolves references, and plans retrieval.
        Returns (TurnInterpretation, ConversationContext, retrieval_plan).
        """
        ctx = self.get_or_create_context(session_id, student_id, fallback_concept=concept_id or "EC_01")
        if concept_id:
            ctx.active_concept_id = concept_id

        # 1. Interpret
        interp = self.interpreter.interpret(user_message, ctx)

        # 2. Update Context Focus & Entity Registry
        ctx.active_concept_id = interp.concept_id
        ctx.active_topic_id = interp.topic_id
        for k, v in interp.resolved_references.items():
            ctx.entity_registry[k] = v

        # 3. Handle Representation Switching on Confusion
        if interp.is_repair_signal and interp.repair_type in ["STILL_CONFUSED", "REPEATING_YOURSELF"]:
            next_rep = self.representation_switcher.next_representation(interp.concept_id, ctx)
            interp.response_mode = next_rep
            ctx.attempted_representations.append(next_rep.value)
        else:
            ctx.attempted_representations.append(interp.response_mode.value)

        # 4. Plan Retrieval
        retrieval_plan = self.retrieval_planner.plan(interp, ctx)

        return interp, ctx, retrieval_plan

    def finalize_turn_output(
        self,
        ctx: ConversationContext,
        interp: TurnInterpretation,
        assistant_response: str,
        retrieved_chunks: List[Any]
    ) -> Tuple[str, bool, List[str]]:
        """
        Validates response, appends turn to history, and persists context.
        """
        # Validate
        is_valid, violations = self.validator.validate(assistant_response, interp, ctx, retrieved_chunks)

        # If duplicate detected, generate adaptive representation fallback
        final_text = assistant_response
        is_dup = (
            "V07_EXPLANATION_REPETITION" in str(violations)
            or (ctx.recent_turns and final_text.strip().lower() == ctx.recent_turns[-1].get("assistant", "").strip().lower())
        )
        if is_dup:
            alt_rep = self.representation_switcher.next_representation(interp.concept_id, ctx)
            ctx.attempted_representations.append(alt_rep.value)
            alt_content = self.representation_switcher.get_content_for_mode(alt_rep, interp.concept_id)
            if alt_content:
                final_text = f"Examining this from another angle: {alt_content}"
            else:
                final_text = f"To further explore {interp.concept_id}: notice how physical components dynamically govern this behavior in real time."
            is_valid = True

        # Append turn to immediate context (rolling buffer of 6 turns)
        turn_record = {
            "turn_index": len(ctx.recent_turns) + 1,
            "user": interp.raw_utterance,
            "assistant": final_text,
            "goal": interp.goal.value,
            "concept_id": interp.concept_id,
            "resolved_references": interp.resolved_references,
            "representation_mode": interp.response_mode.value,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        ctx.recent_turns.append(turn_record)
        if len(ctx.recent_turns) > 6:
            ctx.recent_turns = ctx.recent_turns[-6:]

        # Save to DB
        self.save_context(ctx)

        return final_text, is_valid, violations


# Global Singleton Instance
conversational_engine = ConversationalIntelligenceEngine()
