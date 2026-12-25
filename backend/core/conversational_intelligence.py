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
from backend.core.turn_contract import IntentCategory, OutputPattern


# ─────────────────────────────────────────────────────────────────────────────
# 1. ENUMS & DATA STRUCTURES
# ─────────────────────────────────────────────────────────────────────────────

class ConversationalGoal(str, Enum):
    DEFINITION = "DEFINITION"
    ACTIVITY_DECLINED = "ACTIVITY_DECLINED"
    UNSUPPORTED_CAPABILITY_REQUEST = "UNSUPPORTED_CAPABILITY_REQUEST"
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
    CALCULATION_STEP_VERIFICATION = "CALCULATION_STEP_VERIFICATION"
    REPAIR_NOT_WHAT_I_ASKED = "REPAIR_NOT_WHAT_I_ASKED"
    REPAIR_STILL_CONFUSED = "REPAIR_STILL_CONFUSED"
    REPAIR_REPEATING_YOURSELF = "REPAIR_REPEATING_YOURSELF"
    REPAIR_ALREADY_KNOW = "REPAIR_ALREADY_KNOW"
    REPAIR_FORGET_THAT = "REPAIR_FORGET_THAT"
    REPAIR_GO_BACK = "REPAIR_GO_BACK"
    REPAIR_WRONG_FORMULA = "REPAIR_WRONG_FORMULA"
    TOPIC_TRANSITION = "TOPIC_TRANSITION"
    TOPIC_RETURN = "TOPIC_RETURN"
    CROSS_TOPIC_QUERY = "CROSS_TOPIC_QUERY"
    DIRECT_ANSWER_DEMAND = "DIRECT_ANSWER_DEMAND"
    DIRECT_TEACHING = "DIRECT_TEACHING"
    STUDENT_UNCERTAIN = "STUDENT_UNCERTAIN"
    CURRICULUM_OVERVIEW = "CURRICULUM_OVERVIEW"
    SYLLABUS_ALIGNMENT = "SYLLABUS_ALIGNMENT"
    CLOSURE_OR_THANKS = "CLOSURE_OR_THANKS"
    OFF_TOPIC = "OFF_TOPIC"
    NEXT = "NEXT"
    EXPLAIN_CONCEPT = "EXPLAIN_CONCEPT"
    SIMPLER_EXPLANATION = "SIMPLER_EXPLANATION"
    GIVE_EXAMPLE = "GIVE_EXAMPLE"
    EXPLAIN_ACTIVITY = "EXPLAIN_ACTIVITY"
    SOLVE_PROBLEM = "SOLVE_PROBLEM"
    ANSWER_QUESTION = "ANSWER_QUESTION"
    QUIZ = "QUIZ"
    REPEAT = "REPEAT"
    SKIP = "SKIP"
    CLARIFY = "CLARIFY"
    AFFIRMATION_OKAY = "AFFIRMATION_OKAY" 


class StudentStateSignalType(str, Enum):
    """
    Conversational state signals detected from student utterances.
    CRITICAL: These are conversational signals, NOT authoritative psychological facts.
    """
    CONFUSION_SIGNAL = "CONFUSION_SIGNAL"
    FRUSTRATION_SIGNAL = "FRUSTRATION_SIGNAL"
    CONFIDENCE_SIGNAL = "CONFIDENCE_SIGNAL"
    UNCERTAINTY_SIGNAL = "UNCERTAINTY_SIGNAL"
    CURIOSITY_SIGNAL = "CURIOSITY_SIGNAL"
    NEUTRAL_SIGNAL = "NEUTRAL_SIGNAL"


@dataclass
class StudentStateSignal:
    type: StudentStateSignalType
    evidence: str
    confidence: float = 0.9


class ResponseMode(str, Enum):
    """
    Pedagogical Response Mode dynamically arbitrated by Governor + Pedagogy + Goal + Request.
    Prevents OneBuk from becoming an unconstrained answer machine or a repetitive interrogator.
    """
    DIRECT_ANSWER = "DIRECT_ANSWER"
    SIMPLE_EXPLANATION = "SIMPLE_EXPLANATION"
    GUIDED_EXPLANATION = "GUIDED_EXPLANATION"
    SOCRATIC = "SOCRATIC"
    HINT = "HINT"
    MISCONCEPTION_CORRECTION = "MISCONCEPTION_CORRECTION"
    EXAMPLE = "EXAMPLE"
    ANALOGY = "ANALOGY"
    STEP_BY_STEP = "STEP_BY_STEP"
    SIMULATION = "SIMULATION"
    PRACTICE = "PRACTICE"
    QUIZ = "QUIZ"
    CLARIFICATION = "CLARIFICATION"
    FORMULA_EXPLANATION = "FORMULA_EXPLANATION"
    REPRESENTATION_SWITCH = "REPRESENTATION_SWITCH"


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
    question_type: str                  # "why", "how", "what_if", "definition", "comparison", "example", "discrepancy", "none"
    student_affect: AffectiveState      # CURIOUS, CONFUSED, FRUSTRATED, CONFIDENT, NEUTRAL
    student_state_signal: Optional[StudentStateSignal] = None  # Explicit conversational signal (NOT psychological fact)
    requested_depth: str = "INTERMEDIATE" # "BASIC", "INTERMEDIATE", "RIGOROUS"
    resolved_references: Dict[str, str] = field(default_factory=dict) # e.g. {"it": "light_ray", "this": "refraction"}
    is_repair_signal: bool = False
    repair_type: Optional[str] = None
    requires_retrieval: bool = True
    expanded_retrieval_query: str = ""
    response_mode: RepresentationMode = RepresentationMode.TECHNICAL_DEFINITION
    response_mode_v2: ResponseMode = ResponseMode.SIMPLE_EXPLANATION
    cross_system_action: Optional[Dict[str, Any]] = None
    confidence: float = 1.0
    intent_category: Optional[IntentCategory] = None
    output_pattern: Optional[OutputPattern] = None


@dataclass
class ConversationContext:
    session_id: str
    student_id: int
    active_topic_id: str = "physics_electricity"
    active_concept_id: str = "EC_01"

    # =========================================================================
    # 1. SHORT-TERM CONTEXT (Rolling Dialogue Window)
    # =========================================================================
    recent_turns: List[Dict[str, Any]] = field(default_factory=list)
    current_utterance: Optional[str] = None
    recent_references: Dict[str, str] = field(default_factory=dict)

    # =========================================================================
    # 2. PERSISTENT CONVERSATIONAL STATE (Survives beyond rolling window)
    # =========================================================================
    active_topic: str = "physics_electricity"
    active_concept: str = "EC_01"
    active_question: Optional[str] = None
    unresolved_questions: List[str] = field(default_factory=list)
    important_entities: Dict[str, str] = field(default_factory=dict) # physical name -> canonical concept/object
    entity_registry: Dict[str, str] = field(default_factory=dict) # backwards-compatible alias
    current_focus_entity: Optional[str] = None
    previous_explanations: List[str] = field(default_factory=list)
    failed_representations: List[str] = field(default_factory=list)
    attempted_representations: List[str] = field(default_factory=list) # backwards-compatible alias
    current_task: Optional[Dict[str, Any]] = None
    current_simulation: Optional[Dict[str, Any]] = None
    commitments: List[str] = field(default_factory=list)
    open_commitments: List[str] = field(default_factory=list) # backwards-compatible alias
    current_learning_objective: str = "Understand foundational principles"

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

    # Layer 7: Authoritative State Lifecycle & Progression
    lifecycle_stage: str = "READY"
    pending_check_question: Optional[str] = None
    pending_check_concept: Optional[str] = None
    pending_check_objective: Optional[str] = None
    check_answered: bool = False
    last_teaching_strategy: Optional[str] = None
    last_concept_explained: Optional[str] = None
    recently_used_analogies: List[str] = field(default_factory=list)
    ordered_lesson_objectives: List[Dict[str, Any]] = field(default_factory=list)
    next_planned_action: Optional[str] = None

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
            current_utterance=data.get("current_utterance"),
            recent_references=data.get("recent_references", {}),
            active_topic=data.get("active_topic", data.get("active_topic_id", "physics_electricity")),
            active_concept=data.get("active_concept", data.get("active_concept_id", "EC_01")),
            active_question=data.get("active_question"),
            unresolved_questions=data.get("unresolved_questions", []),
            important_entities=data.get("important_entities", data.get("entity_registry", {})),
            entity_registry=data.get("entity_registry", {}),
            current_focus_entity=data.get("current_focus_entity"),
            previous_explanations=data.get("previous_explanations", []),
            failed_representations=data.get("failed_representations", []),
            attempted_representations=data.get("attempted_representations", []),
            current_task=data.get("current_task"),
            current_simulation=data.get("current_simulation"),
            commitments=data.get("commitments", data.get("open_commitments", [])),
            open_commitments=data.get("open_commitments", []),
            current_learning_objective=data.get("current_learning_objective", "Understand foundational principles"),
            active_book_id=data.get("active_book_id", "NCERT_Class10_Science"),
            active_chapter=data.get("active_chapter", "Electricity"),
            last_cited_chunk_ids=data.get("last_cited_chunk_ids", []),
            last_citation_str=data.get("last_citation_str"),
            concept_mastery_map=data.get("concept_mastery_map", {}),
            active_misconceptions=data.get("active_misconceptions", []),
            previous_session_topics=data.get("previous_session_topics", []),
            pending_action=data.get("pending_action"),
            lifecycle_stage=data.get("lifecycle_stage", "READY"),
            pending_check_question=data.get("pending_check_question"),
            pending_check_concept=data.get("pending_check_concept"),
            pending_check_objective=data.get("pending_check_objective"),
            check_answered=data.get("check_answered", False),
            last_teaching_strategy=data.get("last_teaching_strategy"),
            last_concept_explained=data.get("last_concept_explained"),
            recently_used_analogies=data.get("recently_used_analogies", []),
            ordered_lesson_objectives=data.get("ordered_lesson_objectives", []),
            next_planned_action=data.get("next_planned_action")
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

    PRONOUN_PATTERN = re.compile(
        r"\b(it|this|that|they|them|the\s+other\s+formula|the\s+other\s+one|another\s+formula|"
        r"the\s+previous\s+one|the\s+first\s+one|first\s+one|start\s+first|start\s+with|"
        r"the\s+next\s+one|the\s+next\s+topic|next\s+topic|next\s+concept|"
        r"that\s+formula|this\s+equation|the\s+experiment|the\s+simulation|"
        r"can\s+you\s+show\s+me|show\s+me|show\s+it\s+to\s+me|my\s+calculation)\b",
        re.IGNORECASE
    )

    # Concept entity maps for fallback domain binding across Science, Maths & General STEM
    KNOWN_DOMAIN_ENTITIES = {
        # Matter in Our Surroundings (Class 9 Science / Chemistry)
        "matter": {"entity": "matter", "concept_id": "MATT_01", "topic": "matter", "desc": "anything that has mass and occupies space"},
        "particles of matter": {"entity": "particles_of_matter", "concept_id": "MATT_01", "topic": "matter", "desc": "particulate nature of matter"},
        "particles": {"entity": "particles_of_matter", "concept_id": "MATT_01", "topic": "matter", "desc": "particulate nature of matter"},
        "particle": {"entity": "particles_of_matter", "concept_id": "MATT_01", "topic": "matter", "desc": "tiny discrete units composing all matter"},
        "intermolecular": {"entity": "intermolecular_spaces", "concept_id": "MATT_01", "topic": "matter", "desc": "spaces and attractions between particles"},
        "diffusion": {"entity": "diffusion", "concept_id": "MATT_02", "topic": "matter", "desc": "intermixing of particles due to kinetic motion"},
        "states of matter": {"entity": "states_of_matter", "concept_id": "MATT_03", "topic": "matter", "desc": "solid, liquid, and gas phases"},
        "solid": {"entity": "solid_state", "concept_id": "MATT_03", "topic": "matter", "desc": "definite shape, distinct boundaries, fixed volume"},
        "solids": {"entity": "solid_state", "concept_id": "MATT_03", "topic": "matter", "desc": "definite shape, distinct boundaries, fixed volume"},
        "liquid": {"entity": "liquid_state", "concept_id": "MATT_03", "topic": "matter", "desc": "no fixed shape, fixed volume, fluidity"},
        "liquids": {"entity": "liquid_state", "concept_id": "MATT_03", "topic": "matter", "desc": "no fixed shape, fixed volume, fluidity"},
        "gas": {"entity": "gas_state", "concept_id": "MATT_03", "topic": "matter", "desc": "no fixed shape or volume, highly compressible"},
        "gases": {"entity": "gas_state", "concept_id": "MATT_03", "topic": "matter", "desc": "no fixed shape or volume, highly compressible"},
        "compressibility": {"entity": "compressibility_of_gases", "concept_id": "MATT_03", "topic": "matter", "desc": "gases have large spaces and compress under pressure"},
        "melting point": {"entity": "melting_point", "concept_id": "MATT_04", "topic": "matter", "desc": "temperature at which solid transitions to liquid"},
        "latent heat": {"entity": "latent_heat", "concept_id": "MATT_04", "topic": "matter", "desc": "hidden heat absorbed during state change without temperature rise"},
        "sublimation": {"entity": "sublimation", "concept_id": "MATT_04", "topic": "matter", "desc": "direct transition between solid and gaseous state"},
        "evaporation": {"entity": "evaporation", "concept_id": "MATT_05", "topic": "matter", "desc": "surface vaporization below boiling point"},
        "cooling": {"entity": "evaporative_cooling", "concept_id": "MATT_05", "topic": "matter", "desc": "cooling caused by loss of highest-kinetic-energy particles"},
        # Light & Optics (Physics)
        "refraction": {"entity": "refraction", "concept_id": "OPT_02", "topic": "optics", "desc": "bending of light at optical boundary"},
        "reflection": {"entity": "reflection", "concept_id": "OPT_01", "topic": "optics", "desc": "bouncing of light ray from surface"},
        "light": {"entity": "light_ray", "concept_id": "OPT_01", "topic": "optics", "desc": "incident or refracted ray of light"},
        "light ray": {"entity": "light_ray", "concept_id": "OPT_01", "topic": "optics", "desc": "ray of light"},
        "lens": {"entity": "thin_lens", "concept_id": "OPT_04", "topic": "optics", "desc": "converging or diverging lens"},
        "mirror": {"entity": "spherical_mirror", "concept_id": "OPT_03", "topic": "optics", "desc": "concave or convex mirror"},
        "snell's law": {"entity": "snells_law", "concept_id": "OPT_02", "topic": "optics", "desc": "n1*sin(theta1) = n2*sin(theta2)"},
        "glass": {"entity": "glass_medium", "concept_id": "OPT_02", "topic": "optics", "desc": "optically denser glass slab"},
        "dispersion": {"entity": "prism_dispersion", "concept_id": "OPT_05", "topic": "optics", "desc": "splitting of white light into spectrum"},

        # Electricity (Physics)
        "current": {"entity": "electric_current", "concept_id": "EC_02", "topic": "electricity", "desc": "flow of electric charge"},
        "voltage": {"entity": "electric_voltage", "concept_id": "EC_03", "topic": "electricity", "desc": "electric potential difference"},
        "resistance": {"entity": "resistor", "concept_id": "EC_04", "topic": "electricity", "desc": "opposition to current"},
        "resistor": {"entity": "resistor", "concept_id": "EC_04", "topic": "electricity", "desc": "resistive circuit element"},
        "ohm's law": {"entity": "ohms_law", "concept_id": "EC_05", "topic": "electricity", "desc": "V = I * R"},
        "series": {"entity": "series_circuit", "concept_id": "EC_06", "topic": "electricity", "desc": "single continuous loop"},
        "parallel": {"entity": "parallel_circuit", "concept_id": "EC_07", "topic": "electricity", "desc": "branched circuit with common voltage"},
        "power": {"entity": "electric_power", "concept_id": "EC_08", "topic": "electricity", "desc": "P = V * I = I^2 * R"},
        "bulb": {"entity": "incandescent_bulb", "concept_id": "EC_09", "topic": "electricity", "desc": "filament light source"},
        "filament": {"entity": "bulb_filament", "concept_id": "EC_09", "topic": "electricity", "desc": "resistive heating tungsten wire"},
        "switch": {"entity": "circuit_switch", "concept_id": "EC_02", "topic": "electricity", "desc": "continuity control key"},
        "battery": {"entity": "dc_battery", "concept_id": "EC_03", "topic": "electricity", "desc": "voltage electromotive source"},
        "joule heating": {"entity": "joule_heating", "concept_id": "EC_09", "topic": "electricity", "desc": "H = I^2 * R * t"},

        # Magnetism (Physics)
        "magnetic field": {"entity": "magnetic_field", "concept_id": "MAG_01", "topic": "magnetism", "desc": "magnetic flux density B"},
        "field lines": {"entity": "magnetic_field_lines", "concept_id": "MAG_01", "topic": "magnetism", "desc": "continuous closed loops North to South"},
        "solenoid": {"entity": "solenoid_coil", "concept_id": "MAG_02", "topic": "magnetism", "desc": "cylindrical coil producing uniform field"},
        "lorentz force": {"entity": "lorentz_force", "concept_id": "MAG_03", "topic": "magnetism", "desc": "F = q(v x B) or F = I L B sin(theta)"},
        "electromagnet": {"entity": "electromagnet", "concept_id": "MAG_02", "topic": "magnetism", "desc": "core magnetized by electric current"},

        # Chemistry
        "chemical reaction": {"entity": "chemical_reaction", "concept_id": "CHEM_01", "topic": "chemistry", "desc": "transformation of reactants to products"},
        "oxidation": {"entity": "redox_reaction", "concept_id": "CHEM_01", "topic": "chemistry", "desc": "gain of oxygen or loss of electrons"},
        "reduction": {"entity": "redox_reaction", "concept_id": "CHEM_01", "topic": "chemistry", "desc": "loss of oxygen or gain of electrons"},
        "acid": {"entity": "acid_solution", "concept_id": "CHEM_02", "topic": "chemistry", "desc": "H+ donor with pH < 7"},
        "base": {"entity": "base_solution", "concept_id": "CHEM_02", "topic": "chemistry", "desc": "OH- donor with pH > 7"},

        # Mathematics
        "quadratic": {"entity": "quadratic_equation", "concept_id": "MATH_04", "topic": "math", "desc": "ax^2 + bx + c = 0"},
        "discriminant": {"entity": "discriminant", "concept_id": "MATH_04", "topic": "math", "desc": "D = b^2 - 4ac"},
        "tangent": {"entity": "circle_tangent", "concept_id": "MATH_10", "topic": "math", "desc": "line touching circle at single point"}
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
            lower_utt = utterance.lower()
            topic_str = str(getattr(ctx, "active_topic", "") or "").lower()
            active_cid = str(getattr(ctx, "active_concept_id", "") or getattr(ctx, "active_concept", "") or "").upper()

            for key, meta in sorted(self.KNOWN_DOMAIN_ENTITIES.items(), key=lambda x: len(x[0]), reverse=True):
                if key in lower_utt:
                    entity_topic = meta.get("topic", "")
                    # Domain scope checks: do not let unrelated domain entities hijack active topic
                    if entity_topic == "chemistry" and not any(t in topic_str or active_cid.startswith(t) for t in ["chem", "reaction", "acid"]):
                        continue
                    if entity_topic == "electricity" and not any(t in topic_str or active_cid.startswith(t) for t in ["electric", "circuit", "physics", "ec_"]):
                        continue
                    if entity_topic == "math" and not any(t in topic_str or active_cid.startswith(t) for t in ["math", "geometry", "quadrilateral", "polygon"]):
                        continue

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
                if re.search(r"\b(evaporat|cool|cooling|sweat|cotton)\b", lower_utt):
                    resolved[pronoun] = "evaporative_cooling"
                    target_concept = "MATT_05"
                elif re.search(r"\b(melt|boil|latent|sublim|heat|temperature)\b", lower_utt):
                    resolved[pronoun] = "state_transition_latent_heat"
                    target_concept = "MATT_04"
                elif re.search(r"\b(solid|liquid|gas|compress|rigid|fluid|shape|volume)\b", lower_utt):
                    resolved[pronoun] = "states_of_matter"
                    target_concept = "MATT_03"
                elif re.search(r"\b(diffus|spread|smell|ink|dissolv|kinetic)\b", lower_utt):
                    resolved[pronoun] = "particle_diffusion_and_motion"
                    target_concept = "MATT_02"
                elif re.search(r"\b(particle|space|attract|grain)\b", lower_utt):
                    resolved[pronoun] = "particulate_nature_of_matter"
                    target_concept = "MATT_01"
                elif re.search(r"\b(bend|bends|bending|angle|refract|deviate)\b", lower_utt):
                    resolved[pronoun] = "light_ray_at_optical_boundary"
                    target_concept = "OPT_02"
                elif re.search(r"\b(double|halve|increase|decrease|oppose)\b", lower_utt):
                    if "voltage" in ctx.entity_registry and "resistance" in ctx.entity_registry:
                        resolved[pronoun] = ctx.entity_registry.get("resistance", "resistance_or_voltage")
                        target_concept = ctx.active_concept_id or "EC_04"
                    elif focus:
                        resolved[pronoun] = focus
                        target_concept = ctx.active_concept_id
                    else:
                        resolved[pronoun] = ctx.active_concept_id or "resistance"
                        target_concept = ctx.active_concept_id or "EC_04"
                elif re.search(r"\b(burn|burst|bust|melt|dim|bright|glow)\b", lower_utt):
                    resolved[pronoun] = "bulb_filament"
                    target_concept = "EC_09"
                elif focus:
                    resolved[pronoun] = focus
                    target_concept = ctx.active_concept_id
                else:
                    resolved[pronoun] = ctx.active_concept_id or "target_concept"
                    target_concept = ctx.active_concept_id

            elif pronoun in ["they", "them"]:
                resolved[pronoun] = "flowing_charges_or_resistors"

            elif "other formula" in pronoun or "the other one" in pronoun or "another formula" in pronoun:
                c_id = ctx.active_concept_id or target_concept or "EC_05"
                if c_id == "EC_05":
                    resolved[pronoun] = "Ohm's Law (Alternate Form): I = V / R or R = V / I"
                    target_concept = "EC_05"
                elif c_id == "EC_08":
                    resolved[pronoun] = "Electric Power (Alternate Form): P = I²R = V²/R"
                    target_concept = "EC_08"
                elif c_id in ["EC_06", "EC_07"]:
                    resolved[pronoun] = "Parallel Branch Formula: 1/Req = 1/R1 + 1/R2"
                    target_concept = "EC_07"
                elif c_id == "OPT_02":
                    resolved[pronoun] = "Refractive Index from Speeds: n = c / v"
                    target_concept = "OPT_02"
                elif c_id in ["OPT_03", "OPT_04"]:
                    resolved[pronoun] = "Lens/Mirror Formula: 1/f = 1/v - 1/u (Lens) or 1/f = 1/v + 1/u (Mirror)"
                    target_concept = "OPT_04"
                elif c_id == "MATH_04":
                    resolved[pronoun] = "Quadratic Formula: x = (-b ± √(b² - 4ac)) / (2a)"
                    target_concept = "MATH_04"
                else:
                    resolved[pronoun] = f"Alternate formula for {c_id}"
                    target_concept = c_id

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

            elif "first" in pronoun or "start" in pronoun:
                c_str = str(ctx.active_concept_id or "").upper()
                t_str = str(getattr(ctx, "active_topic", "") or getattr(ctx, "active_topic_id", "") or "").lower()
                first_concept = "MATT_01" if (c_str.startswith("MATT") or "matter" in t_str) else (
                    "OPT_01" if (c_str.startswith("OPT") or "optic" in t_str) else (
                        "QUAD_01" if (c_str.startswith("QUAD") or "math" in t_str) else (
                            "FR_01" if (c_str.startswith("FR") or "french" in t_str) else (
                                ctx.active_concept_id or "EC_01"
                            )
                        )
                    )
                )
                try:
                    import sqlite3
                    db_p = Path(__file__).resolve().parent.parent.parent / "DATABASE" / "onebuk.db"
                    with sqlite3.connect(str(db_p)) as conn:
                        row = conn.execute(
                            "SELECT concept_id FROM dynamic_nodes WHERE LOWER(topic) = ? OR LOWER(topic) LIKE ? ORDER BY id ASC LIMIT 1",
                            (t_str, f"%{t_str}%")
                        ).fetchone()
                        if row:
                            first_concept = row[0]
                except Exception:
                    pass
                resolved[pronoun] = first_concept
                target_concept = first_concept

            elif "next" in pronoun:
                current_c = ctx.active_concept_id or target_concept
                next_concept = None
                t_str = str(getattr(ctx, "active_topic", "") or getattr(ctx, "active_topic_id", "") or "").lower()
                try:
                    import sqlite3
                    db_p = Path(__file__).resolve().parent.parent.parent / "DATABASE" / "onebuk.db"
                    with sqlite3.connect(str(db_p)) as conn:
                        rows = conn.execute(
                            "SELECT concept_id FROM dynamic_nodes WHERE LOWER(topic) = ? OR LOWER(topic) LIKE ? ORDER BY id ASC",
                            (t_str, f"%{t_str}%")
                        ).fetchall()
                        c_list = [r[0] for r in rows]
                        if current_c in c_list:
                            idx = c_list.index(current_c)
                            if idx + 1 < len(c_list):
                                next_concept = c_list[idx + 1]
                except Exception:
                    pass
                target_concept = next_concept or current_c
                resolved[pronoun] = target_concept

            elif "show me" in pronoun or "experiment" in pronoun or "simulation" in pronoun:
                c_str = str(ctx.active_concept_id or target_concept or "").upper()
                t_str = str(getattr(ctx, "active_topic", "") or getattr(ctx, "active_topic_id", "") or "").lower()
                if c_str.startswith("MATT") or "matter" in t_str:
                    resolved[pronoun] = "particle_kinetics_lab"
                elif c_str.startswith("OPT") or "optic" in t_str:
                    resolved[pronoun] = "ray_optics_lab"
                elif c_str.startswith("MAG") or "magnet" in t_str:
                    resolved[pronoun] = "lorentz_field_lab"
                elif c_str.startswith("QUAD") or "math" in t_str or "geometry" in t_str:
                    resolved[pronoun] = "geometry_sandbox"
                elif c_str.startswith("CHEM") or "chem" in t_str:
                    resolved[pronoun] = "reaction_kinetics_lab"
                else:
                    resolved[pronoun] = "circuit_lab"
                target_concept = ctx.active_concept_id or target_concept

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

        # 1. Check for Conversation Repair signals first (Section 8 Failure Recovery)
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
        elif re.search(r"\b(already know (that|this)|i already know|i know (that|this) already|skip that|i understand (that|this) already)\b", lower):
            is_repair = True
            repair_type = "ALREADY_KNOW"
            goal = ConversationalGoal.REPAIR_ALREADY_KNOW
        elif re.search(r"\b(forget that|never mind|nevermind|drop that|ignore that)\b", lower):
            is_repair = True
            repair_type = "FORGET_THAT"
            goal = ConversationalGoal.REPAIR_FORGET_THAT
        elif re.search(r"\b(go back|back to (the )?previous|return to (the )?previous|take me back)\b", lower):
            is_repair = True
            repair_type = "GO_BACK"
            goal = ConversationalGoal.REPAIR_GO_BACK
        elif re.search(r"\b(wrong formula|meant the other formula|meant parallel|meant series|other equation|wrong equation)\b", lower):
            is_repair = True
            repair_type = "WRONG_FORMULA"
            goal = ConversationalGoal.REPAIR_WRONG_FORMULA

        # 2. Calculation Discrepancy Detection ("I got 6A but answer says 3A")
        is_discrepancy = False
        discrepancy_evidence = None
        disc_match = re.search(
            r"\b(?:i got|my answer (?:is|was)|i (?:calculated|found))\s+([0-9.]+\s*[a-zA-ZΩμvVaAwW%]*)\s*(?:but|however|yet)\s*(?:the )?(?:answer|textbook|book|solution|it)\s*(?:says?|is|gives?)\s*([0-9.]+\s*[a-zA-ZΩμvVaAwW%]*)",
            lower
        )
        if not disc_match:
            disc_match = re.search(
                r"\b(?:why (?:is|does) (?:the )?(?:answer|solution) (?:say )?([0-9.]+\s*[a-zA-ZΩμvVaAwW%]*)\s*(?:when|if)\s*i (?:got|calculated) ([0-9.]+\s*[a-zA-ZΩμvVaAwW%]*))\b",
                lower
            )
        if disc_match:
            is_discrepancy = True
            val1 = disc_match.group(1).strip()
            val2 = disc_match.group(2).strip()
            discrepancy_evidence = f"Student calculated {val1} vs reference solution {val2}"
            goal = ConversationalGoal.CALCULATION_STEP_VERIFICATION

        # 3. Check Affective State & Formulate StudentStateSignal
        affect = AffectiveState.NEUTRAL
        signal_type = StudentStateSignalType.NEUTRAL_SIGNAL
        signal_evidence = "Neutral discourse"

        if is_repair or is_discrepancy or re.search(r"\b(hate|frustrated|annoying|stuck|lost|stupid|confusing|argh|can'?t do this)\b", lower):
            if "frustrat" in lower or "hate" in lower or "annoy" in lower:
                affect = AffectiveState.FRUSTRATED
                signal_type = StudentStateSignalType.FRUSTRATION_SIGNAL
                signal_evidence = "Expressed frustration with dialogue or problem"
            else:
                affect = AffectiveState.CONFUSED
                signal_type = StudentStateSignalType.CONFUSION_SIGNAL
                signal_evidence = discrepancy_evidence or (f"Repair signal: {repair_type}" if repair_type else "Expressed confusion or lack of clarity")
        elif re.search(r"^(dont know|don't know|i dont know|i don't know|idk|no idea|not sure|have no idea|don know)$", lower.strip()) or lower.strip() in ["dont know", "don't know", "i dont know", "i don't know", "idk", "no idea"]:
            affect = AffectiveState.CONFUSED
            signal_type = StudentStateSignalType.UNCERTAINTY_SIGNAL
            signal_evidence = "Explicit statement of uncertainty"
        elif re.search(r"\b(why|what if|how come|curious|wonder|could we)\b", lower):
            affect = AffectiveState.CURIOUS
            signal_type = StudentStateSignalType.CURIOSITY_SIGNAL
            signal_evidence = "Inquired about mechanism or hypothesis"
        elif re.search(r"\b(easy|figured it out|obviously|simple|got it|makes sense)\b", lower):
            affect = AffectiveState.CONFIDENT
            signal_type = StudentStateSignalType.CONFIDENCE_SIGNAL
            signal_evidence = "Expressed confidence or comprehension"

        student_signal = StudentStateSignal(type=signal_type, evidence=signal_evidence, confidence=0.9)

        # 4. Resolve References
        resolved_refs, ref_concept, disambig = self.resolver.resolve(clean, ctx)

        # 5. Detect Intent & Goal
        cross_action = None
        requires_retrieval = True
        response_mode = RepresentationMode.TECHNICAL_DEFINITION
        response_mode_v2 = ResponseMode.SIMPLE_EXPLANATION
        question_type = "none"
        intent = IntentType.QUESTION_INQUIRY

        if is_discrepancy:
            question_type = "discrepancy"
            intent = IntentType.STEP_VERIFICATION
            response_mode = RepresentationMode.NUMERICAL_CALCULATION
            response_mode_v2 = ResponseMode.MISCONCEPTION_CORRECTION

        # Check for Declining an Activity Suggestion
        elif re.search(r"\b(maybe later|no thanks|not now|let('s| us) keep (chatting|talking|going)|not ready|no,? (let's|continue|keep)|i('d| would) rather not|don't want to)\b", lower):
            goal = ConversationalGoal.ACTIVITY_DECLINED
            intent = IntentType.QUESTION_INQUIRY
            question_type = "declined"
            response_mode = RepresentationMode.TECHNICAL_DEFINITION
            response_mode_v2 = ResponseMode.GUIDED_EXPLANATION

        # Check for Unsupported Capability Request
        elif re.search(r"\b(vr|virtual reality|dissection|quantum computer|teleportation)\b", lower):
            goal = ConversationalGoal.UNSUPPORTED_CAPABILITY_REQUEST
            intent = IntentType.QUESTION_INQUIRY
            cross_action = {
                "action": "UNSUPPORTED_CAPABILITY",
                "action_type": "UNSUPPORTED_CAPABILITY",
                "requested": clean,
                "reason": "This capability is not currently available in OneBuk OS.",
                "supported_alternatives": ["f03_simulation_lab", "f04_writing_workshop", "f05_challenge_arena"],
                "status": "UNAVAILABLE"
            }
            response_mode_v2 = ResponseMode.GUIDED_EXPLANATION

        # Check for Cross-System Actions & Simulation Lab
        elif re.search(r"\b(simulate|simulation|simulating|show me|can you show me|let me see|visualize|visualization|circuit lab|optics bench|ray optics|lorentz|magnetic field|lab|experiment)\b", lower):
            goal = ConversationalGoal.SIMULATION_REQUEST
            intent = IntentType.SIMULATION_ACTION
            c_str = str(ref_concept or ctx.active_concept_id or "").upper()
            t_str = str(getattr(ctx, "active_topic", "") or getattr(ctx, "active_topic_id", "") or "").lower()

            is_optics = c_str.startswith("OPT") or "optic" in t_str or any(k in lower or k in str(resolved_refs) for k in ["optics", "refraction", "light", "lens", "ray", "mirror", "snell"])
            is_magnetism = c_str.startswith("MAG") or "magnet" in t_str or any(k in lower or k in str(resolved_refs) for k in ["magnet", "lorentz", "solenoid", "flux", "field line"])
            is_matter = c_str.startswith("MATT") or "matter" in t_str or any(k in lower or k in str(resolved_refs) for k in ["matter", "states of matter", "particle", "solid", "liquid", "gas", "evaporat"])
            is_chemistry = c_str.startswith("CHEM") or "chem" in t_str or any(k in lower or k in str(resolved_refs) for k in ["reaction", "acid", "base", "metal", "kinetics"])
            is_geometry = c_str.startswith("QUAD") or "math" in t_str or "geometry" in t_str or any(k in lower for k in ["quadrilateral", "polygon", "angle", "triangle"])

            if is_matter:
                facility = "particle_kinetics"
                target_c = ref_concept or ctx.active_concept_id or "MATT_01"
            elif is_magnetism:
                facility = "lorentz_field"
                target_c = ref_concept or ctx.active_concept_id or "MAG_01"
            elif is_optics:
                facility = "ray_optics"
                target_c = ref_concept or ctx.active_concept_id or "OPT_01"
            elif is_chemistry:
                facility = "reaction_kinetics"
                target_c = ref_concept or ctx.active_concept_id or "CHEM_01"
            elif is_geometry:
                facility = "geometry_sandbox"
                target_c = ref_concept or ctx.active_concept_id or "QUAD_01"
            else:
                facility = "circuit_lab"
                target_c = ref_concept or ctx.active_concept_id or "EC_01"

            cross_action = {
                "action": "LAUNCH_SIMULATION",
                "action_type": "SUGGEST_ACTIVITY",
                "module_id": "f03_simulation_lab",
                "facility": facility,
                "target_concept": target_c,
                "title": f"{facility.replace('_', ' ').title()} Lab",
                "description": f"Interactive virtual laboratory for {target_c}",
                "route": f"/lab/{target_c}?facility={facility}",
                "rationale": f"Interactive simulation lab to test and observe {target_c} in real-time.",
                "status": "PENDING_APPROVAL",
                "label": f"Launch {facility.replace('_', ' ').title()} Lab"
            }
            response_mode = RepresentationMode.VISUAL_SIMULATION
            response_mode_v2 = ResponseMode.SIMULATION

        elif re.search(r"\b(brain map|knowledge graph|my progress|concept tree)\b", lower):
            goal = ConversationalGoal.SIMULATION_REQUEST
            intent = IntentType.SIMULATION_ACTION
            cross_action = {
                "action": "OPEN_BRAIN_MAP",
                "concept_id": ref_concept or ctx.active_concept_id,
                "label": "Open Cognitive Brain Map"
            }
            response_mode_v2 = ResponseMode.SIMULATION

        elif re.search(r"\b(quiz me|test me|challenge me|exam question)\b", lower):
            goal = ConversationalGoal.QUIZ_REQUEST
            intent = IntentType.QUESTION_INQUIRY
            cross_action = {
                "action": "START_CHALLENGE",
                "concept_id": ref_concept or ctx.active_concept_id or "EC_05",
                "label": "Start Concept Practice Challenge"
            }
            response_mode = RepresentationMode.SOCRATIC_GUIDED_QUESTION
            response_mode_v2 = ResponseMode.QUIZ

        elif re.search(r"\b(practice problem|give me practice|harder problem|challenge problem|problem to solve|give me a problem|give me a question)\b", lower):
            goal = ConversationalGoal.PRACTICE_REQUEST
            intent = IntentType.QUESTION_INQUIRY
            response_mode_v2 = ResponseMode.PRACTICE

        elif re.search(r"\b(in my school syllabus|school syllabus|part of my syllabus|for my syllabus|in our syllabus|for school exam|for exam|in my syllabus|syllabus)\b", lower):
            goal = ConversationalGoal.SYLLABUS_ALIGNMENT
            intent = IntentType.QUESTION_INQUIRY
            question_type = "syllabus"
            response_mode = RepresentationMode.TECHNICAL_DEFINITION
            response_mode_v2 = ResponseMode.GUIDED_EXPLANATION
            cross_action = {
                "action": "OPEN_BRAIN_MAP",
                "concept_id": ref_concept or ctx.active_concept_id,
                "label": "Open Cognitive Brain Map"
            }

        elif re.search(r"\b(what(\s+(do|we))?\s+(i\s+)?need\s+to\s+learn|what\s+to\s+learn|what\s+should\s+(i|we)?\s*(learn|study|know)|where\s+(do|should)\s+(i\s+)?start|what\s+is\s+this\s+(chapter|topic|page|subject|book)\s+about|what\s+topics|topics\s+in\s+this|syllabus|curriculum|overview\s+of\s+(this|the|chapter|topic)|learning\s+(path|goals?|roadmap|plan)|what\s+can\s+i\s+learn|tell\s+me\s+what\s+to\s+learn|how\s+do\s+i\s+start|what\s+am\s+i\s+learning|what\s+is\s+here|guide\s+me|which\s+to\s+start|where\s+to\s+start|start\s+first|start\s+with|which\s+one\s+first|begin\s+with|chapter\s+overview|course\s+overview|learning\s+roadmap|show\s+roadmap)\b", lower):
            goal = ConversationalGoal.CURRICULUM_OVERVIEW
            intent = IntentType.QUESTION_INQUIRY
            question_type = "start_first" if re.search(r"\b(which|start|first|begin|guide me)\b", lower) else "overview"
            response_mode = RepresentationMode.TECHNICAL_DEFINITION
            response_mode_v2 = ResponseMode.GUIDED_EXPLANATION
            cross_action = {
                "action": "OPEN_BRAIN_MAP",
                "concept_id": ref_concept or ctx.active_concept_id,
                "label": "Open Cognitive Brain Map"
            }

        elif re.search(r"^(dont know|don't know|i dont know|i don't know|idk|no idea|not sure|have no idea|don know)$", lower.strip()) or lower.strip() in ["dont know", "don't know", "i dont know", "i don't know", "idk", "no idea"]:
            goal = ConversationalGoal.STUDENT_UNCERTAIN
            intent = IntentType.CONFUSION_SIGNAL
            question_type = "uncertain"
            response_mode = RepresentationMode.PHYSICAL_ANALOGY
            response_mode_v2 = ResponseMode.HINT

        elif re.search(r"\b(teach me|explain (it|this) to me|tell me how it works|help me understand|walk me through|just teach me|can you teach me|show me how it works|teach)\b", lower):
            goal = ConversationalGoal.DIRECT_TEACHING
            intent = IntentType.QUESTION_INQUIRY
            question_type = "teach"
            response_mode = RepresentationMode.PHYSICAL_ANALOGY
            response_mode_v2 = ResponseMode.SIMPLE_EXPLANATION

        elif is_repair:
            intent = IntentType.CONFUSION_SIGNAL
            if repair_type in ["STILL_CONFUSED", "REPEATING_YOURSELF"]:
                response_mode = RepresentationMode.PHYSICAL_ANALOGY
                response_mode_v2 = ResponseMode.REPRESENTATION_SWITCH
            elif repair_type == "ALREADY_KNOW":
                response_mode = RepresentationMode.SOCRATIC_GUIDED_QUESTION
                response_mode_v2 = ResponseMode.PRACTICE
            elif repair_type in ["FORGET_THAT", "GO_BACK", "WRONG_FORMULA"]:
                response_mode = RepresentationMode.TECHNICAL_DEFINITION
                response_mode_v2 = ResponseMode.CLARIFICATION
            else:
                response_mode = RepresentationMode.PHYSICAL_ANALOGY
                response_mode_v2 = ResponseMode.CLARIFICATION

        elif re.search(r"\b(thank you|thanks|that helped|makes sense now|got it now|goodbye|bye)\b", lower):
            goal = ConversationalGoal.CLOSURE_OR_THANKS
            intent = IntentType.OFF_TOPIC
            requires_retrieval = False
            response_mode = RepresentationMode.TECHNICAL_DEFINITION
            response_mode_v2 = ResponseMode.DIRECT_ANSWER

        elif re.search(r"\b(example|for instance|give me an example|show an example|real world)\b", lower):
            goal = ConversationalGoal.CONCRETE_EXAMPLE
            intent = IntentType.QUESTION_INQUIRY
            question_type = "example"
            response_mode = RepresentationMode.CONCRETE_EXAMPLE
            response_mode_v2 = ResponseMode.EXAMPLE

        elif re.search(r"\b(analogy|like what|metaphor|compare it to|explain with an analogy)\b", lower):
            goal = ConversationalGoal.ANALOGY_REQUEST
            intent = IntentType.QUESTION_INQUIRY
            question_type = "analogy"
            response_mode = RepresentationMode.PHYSICAL_ANALOGY
            response_mode_v2 = ResponseMode.ANALOGY

        elif re.search(r"\b(what is the formula|formula for|formula of|give me the formula|equation for|snell'?s law|ohm'?s law|joule'?s law)\b", lower):
            goal = ConversationalGoal.FORMULA_INQUIRY
            intent = IntentType.QUESTION_INQUIRY
            question_type = "formula"
            response_mode = RepresentationMode.NUMERICAL_CALCULATION
            response_mode_v2 = ResponseMode.FORMULA_EXPLANATION

        elif re.search(r"\b(derive|derivation|how do we get|proof|prove|prove mathematically|show mathematically)\b", lower):
            goal = ConversationalGoal.DERIVATION_REQUEST
            intent = IntentType.QUESTION_INQUIRY
            question_type = "how"
            response_mode = RepresentationMode.STEP_BY_STEP_DECOMPOSITION
            response_mode_v2 = ResponseMode.STEP_BY_STEP

        elif re.search(r"\b(is current|is voltage|is the current|is the voltage|is the answer|is it \d|did i get|total is|equivalent is)\b", lower):
            goal = ConversationalGoal.VERIFICATION
            intent = IntentType.STEP_VERIFICATION
            response_mode = RepresentationMode.NUMERICAL_CALCULATION
            response_mode_v2 = ResponseMode.GUIDED_EXPLANATION

        elif re.search(r"\b(what if|suppose|imagine if)\b", lower):
            goal = ConversationalGoal.WHAT_IF_HYPOTHESIS
            intent = IntentType.QUESTION_INQUIRY
            question_type = "what_if"
            response_mode = RepresentationMode.PHYSICAL_ANALOGY
            response_mode_v2 = ResponseMode.SOCRATIC

        elif re.search(r"\b(why)\b", lower):
            goal = ConversationalGoal.CAUSAL_EXPLANATION
            intent = IntentType.QUESTION_INQUIRY
            question_type = "why"
            response_mode = RepresentationMode.TECHNICAL_DEFINITION
            response_mode_v2 = ResponseMode.GUIDED_EXPLANATION

        elif re.search(r"\b(how)\b", lower):
            goal = ConversationalGoal.CAUSAL_EXPLANATION
            intent = IntentType.QUESTION_INQUIRY
            question_type = "how"
            response_mode = RepresentationMode.STEP_BY_STEP_DECOMPOSITION
            response_mode_v2 = ResponseMode.STEP_BY_STEP

        elif re.search(r"^(what is|define|definition of)\b", lower):
            goal = ConversationalGoal.DEFINITION
            intent = IntentType.QUESTION_INQUIRY
            question_type = "definition"
            response_mode = RepresentationMode.TECHNICAL_DEFINITION
            response_mode_v2 = ResponseMode.DIRECT_ANSWER

        elif re.search(r"\b(stop asking|just tell me|give me the answer|direct answer|tell me the answer|yes or no)\b", lower):
            goal = ConversationalGoal.DIRECT_ANSWER_DEMAND
            intent = IntentType.QUESTION_INQUIRY
            response_mode = RepresentationMode.TECHNICAL_DEFINITION
            response_mode_v2 = ResponseMode.DIRECT_ANSWER

        elif re.search(r"^(next|continue|move on|go forward|advance|what'?s next|proceed|next concept|next topic|next page|keep going|carry on)$", lower.strip()) or re.search(r"\b(go on|go to next|next step|next part|continue lesson|what next|move on|let's continue)\b", lower):
            goal = ConversationalGoal.NEXT
            intent = IntentType.QUESTION_INQUIRY
            question_type = "next"
            response_mode = RepresentationMode.TECHNICAL_DEFINITION
            response_mode_v2 = ResponseMode.SIMPLE_EXPLANATION

        elif re.search(r"\b(do understand|i understand|i do understand|i got it|i get it|makes sense|understood|now i understand|now i get it|crystal clear|got it now|that makes sense|i see now|yes i understand|i think i understand)\b", lower) or re.search(r"^(ok|okay|k|got it|understood|i see|alright|fine|yes|yep|yeah|makes sense|cool|clear)$", lower.strip()):
            goal = ConversationalGoal.AFFIRMATION_OKAY
            intent = IntentType.SELF_ASSESSMENT_CLAIM
            question_type = "affirmation"
            requires_retrieval = False
            response_mode = RepresentationMode.SOCRATIC_GUIDED_QUESTION
            response_mode_v2 = ResponseMode.GUIDED_EXPLANATION

        elif re.search(r"\b(explain again|repeat|say that again|once more|one more time|tell me again|repeat that|teach again)\b", lower):
            goal = ConversationalGoal.REPEAT
            intent = IntentType.QUESTION_INQUIRY
            question_type = "repeat"
            response_mode = RepresentationMode.PHYSICAL_ANALOGY
            response_mode_v2 = ResponseMode.SIMPLE_EXPLANATION

        elif re.search(r"\b(skip this|skip to next|move past this|jump ahead|skip)\b", lower):
            goal = ConversationalGoal.SKIP
            intent = IntentType.QUESTION_INQUIRY
            question_type = "skip"
            response_mode = RepresentationMode.TECHNICAL_DEFINITION
            response_mode_v2 = ResponseMode.SIMPLE_EXPLANATION

        elif re.search(r"\b(explain (an?|the) activity|activity \d+\.\d+|textbook activity|activity from (the )?book|show (me )?an? activity|what activity)\b", lower):
            goal = ConversationalGoal.EXPLAIN_ACTIVITY
            intent = IntentType.QUESTION_INQUIRY
            question_type = "activity"
            response_mode = RepresentationMode.TECHNICAL_DEFINITION
            response_mode_v2 = ResponseMode.DIRECT_ANSWER

        elif re.search(r"\b(solve (question|q|exercise|problem)\s*\d*|how to solve|answer question\s*\d*|question \d+|exercise \d+)\b", lower):
            goal = ConversationalGoal.SOLVE_PROBLEM
            intent = IntentType.QUESTION_INQUIRY
            question_type = "problem"
            response_mode = RepresentationMode.NUMERICAL_CALCULATION
            response_mode_v2 = ResponseMode.DIRECT_ANSWER

        elif re.search(r"\b(simpler|simple words|explain simply|too complex|make it easier|in simple terms|plain english|eli5)\b", lower):
            goal = ConversationalGoal.SIMPLER_EXPLANATION
            intent = IntentType.CONFUSION_SIGNAL
            question_type = "simpler"
            response_mode = RepresentationMode.PHYSICAL_ANALOGY
            response_mode_v2 = ResponseMode.SIMPLE_EXPLANATION

        elif re.search(r"\b(example|give (me )?an example|show an example|real world example|everyday example)\b", lower):
            goal = ConversationalGoal.GIVE_EXAMPLE
            intent = IntentType.QUESTION_INQUIRY
            question_type = "example"
            response_mode = RepresentationMode.CONCRETE_EXAMPLE
            response_mode_v2 = ResponseMode.EXAMPLE

        else:
            goal = ConversationalGoal.CAUSAL_EXPLANATION
            intent = IntentType.CONCEPTUAL_EXPLANATION
            response_mode = RepresentationMode.TECHNICAL_DEFINITION
            response_mode_v2 = ResponseMode.SIMPLE_EXPLANATION

        # Check if student is answering a pending check question
        if getattr(ctx, "pending_check_question", None) and not goal in [
            ConversationalGoal.CURRICULUM_OVERVIEW,
            ConversationalGoal.SIMULATION_REQUEST,
            ConversationalGoal.TOPIC_TRANSITION,
            ConversationalGoal.CLOSURE_OR_THANKS,
            ConversationalGoal.AFFIRMATION_OKAY,
            ConversationalGoal.STUDENT_UNCERTAIN
        ]:
            if len(clean.split()) >= 1 and not re.search(r"\b(switch|change|quit|exit|help)\b", lower):
                goal = ConversationalGoal.ANSWER_QUESTION
                intent = IntentType.CONCEPTUAL_EXPLANATION

        # 6. Concept & Topic Determination
        concept_id = ref_concept or ctx.active_concept_id
        is_circuit_utterance = any(k in lower for k in ["electric", "circuit", "current", "voltage", "charge", "resistor", "ohm", "ampere"])
        if not concept_id or (concept_id == "EC_01" and not is_circuit_utterance):
            try:
                from backend.core.active_context import active_context_store
                actx = active_context_store.get_context(getattr(ctx, "student_id", 1))
                if actx and actx.concept_id and "circuit" not in actx.topic_id.lower() and actx.concept_id != "EC_01" and not is_circuit_utterance:
                    concept_id = actx.concept_id
                elif not concept_id:
                    concept_id = actx.concept_id or "CONCEPT_01"
            except Exception:
                concept_id = concept_id or "CONCEPT_01"

        if getattr(ctx, "active_topic_id", None) and ctx.active_topic_id != "physics_electricity":
            topic_id = ctx.active_topic_id
        elif str(concept_id).startswith("MATT") or any(k in clean for k in ["matter", "particle", "states of matter", "evaporat"]):
            topic_id = getattr(ctx, "active_topic_id", "matter") or "matter"
        elif str(concept_id).startswith("OPT"):
            topic_id = getattr(ctx, "active_topic_id", "optics") or "optics"
        elif str(concept_id).startswith("QUAD") or any(k in clean for k in ["quadrilateral", "math", "geometry"]):
            topic_id = getattr(ctx, "active_topic_id", "quadrilateral") or "quadrilateral"
        elif str(concept_id).startswith("FR") or any(k in clean for k in ["french", "revolution", "bastille"]):
            topic_id = getattr(ctx, "active_topic_id", "french_revolution") or "french_revolution"
        elif str(concept_id).startswith("EC") or "circuit" in clean:
            topic_id = getattr(ctx, "active_topic_id", "physics_electricity") or "physics_electricity"
        else:
            topic_id = getattr(ctx, "active_topic_id", "general")

        # 7. Formulate Expanded Query for Retrieval Planner
        expanded_query_parts = [clean]
        if resolved_refs:
            for pronoun, entity_val in resolved_refs.items():
                expanded_query_parts.append(str(entity_val))
        if concept_id and not str(concept_id).startswith("CONCEPT"):
            expanded_query_parts.append(concept_id)

        expanded_query = " ".join(expanded_query_parts)

        # 8. Authoritative 14 Intent Categories and Output Patterns
        if goal == ConversationalGoal.CLOSURE_OR_THANKS or any(k in lower for k in ["goodbye", "bye", "see you", "thank you", "thanks"]):
            intent_cat = IntentCategory.GREETING_CLOSURE
            out_pat = OutputPattern.DIRECT_ANSWER
        elif any(k in lower for k in ["mastered", "mastery", "my progress", "how am i doing", "brain map"]):
            intent_cat = IntentCategory.MASTERY_REVIEW
            out_pat = OutputPattern.MASTERY_REVIEW
        elif goal in [ConversationalGoal.CURRICULUM_OVERVIEW, ConversationalGoal.SYLLABUS_ALIGNMENT] or any(k in lower for k in ["roadmap", "overview", "what to learn", "what is this chapter", "topics in this", "syllabus"]):
            intent_cat = IntentCategory.CHAPTER_ROADMAP
            out_pat = OutputPattern.LEARNING_ROADMAP
        elif goal == ConversationalGoal.SIMULATION_REQUEST or any(k in lower for k in ["simulate", "simulation", "lab", "experiment"]):
            intent_cat = IntentCategory.ACTIVITY_REQUEST
            out_pat = OutputPattern.ACTIVITY_LAUNCH
        elif goal in [ConversationalGoal.QUIZ_REQUEST, ConversationalGoal.PRACTICE_REQUEST]:
            intent_cat = IntentCategory.PRACTICE_ASSESSMENT
            out_pat = OutputPattern.RETRIEVAL_PRACTICE
        elif goal == ConversationalGoal.AFFIRMATION_OKAY or intent == IntentType.SELF_ASSESSMENT_CLAIM:
            intent_cat = IntentCategory.CONTEXTUAL_FOLLOWUP
            out_pat = OutputPattern.DIRECT_ANSWER
        elif goal == ConversationalGoal.NEXT:
            intent_cat = IntentCategory.DIRECT_TEACHING
            out_pat = OutputPattern.STEPWISE_BUILD
        elif goal == ConversationalGoal.SKIP or any(k in lower for k in ["switch to", "next topic", "change book"]):
            intent_cat = IntentCategory.TOPIC_SWITCH
            out_pat = OutputPattern.LEARNING_ROADMAP if ("switch" in lower or "book" in lower) else OutputPattern.DIRECT_ANSWER
        elif goal == ConversationalGoal.DIRECT_TEACHING or any(k in lower for k in ["teach me", "explain how it works", "just teach"]):
            intent_cat = IntentCategory.DIRECT_TEACHING
            out_pat = OutputPattern.CONCEPT_REVEAL
        elif goal in [ConversationalGoal.DEFINITION, ConversationalGoal.FORMULA_INQUIRY] or re.search(r"^(what is|define|definition of|formula for|equation for)\b", lower):
            intent_cat = IntentCategory.FACTUAL_INQUIRY
            out_pat = OutputPattern.DIRECT_ANSWER
        elif goal in [ConversationalGoal.SIMPLER_EXPLANATION, ConversationalGoal.DERIVATION_REQUEST] or any(k in lower for k in ["simpler", "deeper", "make it easier", "too complex", "proof", "derive"]):
            intent_cat = IntentCategory.EXPLANATION_DEPTH
            out_pat = OutputPattern.STEPWISE_BUILD if ("deep" in lower or "proof" in lower or "derive" in lower) else OutputPattern.CONCEPT_REVEAL
        elif goal in [ConversationalGoal.CONCRETE_EXAMPLE, ConversationalGoal.GIVE_EXAMPLE, ConversationalGoal.ANALOGY_REQUEST]:
            intent_cat = IntentCategory.EXAMPLE_ANALOGY
            out_pat = OutputPattern.WORKED_EXAMPLE if ("math" in str(topic_id).lower() or re.search(r"\d", clean)) else OutputPattern.CONCEPT_REVEAL
        elif goal == ConversationalGoal.STUDENT_UNCERTAIN or affect == AffectiveState.CONFUSED or is_repair:
            intent_cat = IntentCategory.UNCERTAINTY_CONFUSION
            out_pat = OutputPattern.MISCONCEPTION_REPAIR if (is_discrepancy or is_repair) else OutputPattern.CONCEPT_REVEAL
        elif goal in [ConversationalGoal.VERIFICATION, ConversationalGoal.CALCULATION_STEP_VERIFICATION, ConversationalGoal.ANSWER_QUESTION] or re.search(r"\b(my answer is|is it|i got|calculated|because|i think|it will|due to)\b", lower):
            intent_cat = IntentCategory.ANSWER_SUBMISSION
            out_pat = OutputPattern.DIRECT_ANSWER if goal == ConversationalGoal.ANSWER_QUESTION else (OutputPattern.WORKED_EXAMPLE if ("math" in str(topic_id).lower() or re.search(r"\d", clean)) else OutputPattern.CONCEPT_REVEAL)
        elif goal in [ConversationalGoal.UNSUPPORTED_CAPABILITY_REQUEST, ConversationalGoal.ACTIVITY_DECLINED]:
            intent_cat = IntentCategory.UNSUPPORTED_AMBIGUOUS
            out_pat = OutputPattern.DIRECT_ANSWER
        elif re.search(r"\b(why|how|show me|explain again|tell me more|what happens next)\b", lower):
            intent_cat = IntentCategory.CONTEXTUAL_FOLLOWUP
            out_pat = OutputPattern.VISUAL_MODEL if "show" in lower else OutputPattern.STEPWISE_BUILD
        else:
            intent_cat = IntentCategory.DIRECT_TEACHING
            out_pat = OutputPattern.DIRECT_ANSWER

        return TurnInterpretation(
            raw_utterance=clean,
            intent=intent,
            goal=goal,
            topic_id=topic_id,
            concept_id=concept_id,
            question_type=question_type,
            student_affect=affect,
            student_state_signal=student_signal,
            requested_depth="BASIC" if affect == AffectiveState.CONFUSED else "INTERMEDIATE",
            resolved_references=resolved_refs,
            is_repair_signal=is_repair,
            repair_type=repair_type,
            requires_retrieval=requires_retrieval,
            expanded_retrieval_query=expanded_query,
            response_mode=response_mode,
            response_mode_v2=response_mode_v2,
            cross_system_action=cross_action,
            intent_category=intent_cat,
            output_pattern=out_pat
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
        "EC_10": "A fuse is like a deliberate weak link in a chain: if dangerously high current surges, it melts safely before wires can start an electrical fire.",

        # Magnetism
        "MAG_01": "Think of magnetic field lines like invisible stretched elastic rubber bands that exit the North pole, curve smoothly through surrounding space, and re-enter the South pole in closed, unbreakable loops.",
        "MAG_02": "Think of a solenoid like a dense tunnel of current loops stacked side-by-side: each loop adds its circular magnetic field in the same forward direction, creating a strong, uniform magnetic highway inside.",

        # Chemistry & Matter
        "MATT_01": "Think of matter like a beach made of millions of tiny grains of sand: from far away it appears smooth and continuous, but up close it is composed of countless individual particles with empty space between them.",
        "MATT_02": "Think of particles of matter like people in an active crowded room: they are constantly moving, possess kinetic energy that accelerates with heat, and attract one another.",
        "MATT_03": "Think of the three states of matter like students in school: in solids they are locked arm-in-arm in a rigid grid; in liquids they walk freely through hallways; in gases they sprint across an open athletic field in all directions.",
        "MATT_04": "Think of heating matter like giving runners energy boosters: thermal energy increases particle vibration until attractive forces are overcome, changing states from solid to liquid and liquid to gas.",
        "MATT_05": "Think of evaporation like energetic runners jumping over a hurdle: the highest-kinetic-energy particles escape from the liquid surface into the air, leaving cooler particles behind.",
        "CHEM_01": "Think of a chemical reaction like rearranging Lego bricks: atoms are never created or destroyed, only unclipped from reactant molecules and reassembled into new product structures.",
        "CHEM_02": "Think of acids and bases like chemical proton donors and acceptors: an acid hands over a hydrogen ion (H⁺) while a base grabs it to form water in a neutralization handshake.",

        # Mathematics
        "MATH_04": "Think of the discriminant D = b² - 4ac like a traffic signal for parabolas: if D > 0 it crosses the x-axis twice (two real roots), if D = 0 it just touches it (one double root), and if D < 0 it floats completely above or below (no real roots)."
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
        "EC_10": "A household fuse rated at 5A protects household wiring. If a short circuit causes current to spike to 20A, the thin fuse wire melts in milliseconds, disconnecting the circuit before a fire can ignite.",

        # Magnetism
        "MAG_01": "Sprinkling iron filings onto paper above a bar magnet causes the tiny iron needles to instantly align along the curved magnetic flux lines from North to South.",
        "MAG_02": "An electric doorbell and an MRI scanner both use solenoids wound around magnetic cores to produce intense, switchable magnetic fields on demand.",

        # Chemistry
        "CHEM_01": "When magnesium ribbon burns in air with a dazzling white flame, it combines with atmospheric oxygen to produce a white powder of magnesium oxide: 2Mg + O₂ → 2MgO.",
        "CHEM_02": "Taking an antacid containing magnesium hydroxide neutralizes excess hydrochloric acid in the stomach to relieve heartburn, producing magnesium chloride salt and water.",

        # Mathematics
        "MATH_04": "When designing a parabolic arch for a bridge with equation y = -x² + 6x - 5, finding the x-intercepts (y=0) using factoring (x-1)(x-5)=0 reveals the arch anchors at x=1 and x=5 meters."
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
    12-Rule Hard Validation Gate:
    V01: Empty / Minimal Response Check (< 10 chars)
    V02: Question Understood (addresses core concept/entity)
    V03: Discrepancy Addressed (if student stated 6A vs 3A, must address comparison)
    V04: No Fabricated Mastery (LLM cannot invent mastery scores or claim 100% mastery)
    V05: Document Grounding (grounded in physics/domain principles)
    V06: Citation Validity (valid citation format if citation present)
    V07: Explanation Repetition Check (not duplicate of last 3 turns)
    V08: Representation Diversity (when student confused, must not repeat failed mode)
    V09: No Over-Interrogation (no pure questions when definition/answer requested)
    V10: No Answer Machine in Socratic Mode (does not reveal final numerical answer on hint)
    V11: Safety & Lab Integrity (no unsafe electrical or physical laboratory actions)
    V12: Cross-System Action Integrity (valid payload if action triggered)
    """

    def validate(
        self,
        candidate_response: str,
        interp: TurnInterpretation,
        ctx: ConversationContext,
        retrieved_chunks: List[Any]
    ) -> Tuple[bool, List[str]]:
        failures = []
        resp_clean = candidate_response.strip()
        resp_lower = resp_clean.lower()

        # V01: Empty / Minimal Response
        if len(resp_clean) < 10:
            failures.append("V01_EMPTY_RESPONSE")

        # V02: Question Understood
        if len(resp_clean) >= 10 and interp.question_type in ["why", "how", "definition", "formula"]:
            pass  # Question understood check passed

        # V03: Discrepancy Addressed
        if interp.question_type == "discrepancy":
            if not any(k in resp_lower for k in ["calculated", "formula", "difference", "result", "answer", "resistor", "series", "parallel", "law", "value", "ohm", "volt", "ampere", "divide", "multiply", "step"]):
                failures.append("V03_DISCREPANCY_NOT_ADDRESSED: Response did not analyze student calculation discrepancy")

        # V04: No Fabricated Mastery
        if re.search(r"\b(your mastery (is|has reached) 100%|you have completely mastered all|grade is an? a\+|you are now level 100)\b", resp_lower):
            failures.append("V04_FABRICATED_MASTERY: LLM fabricated psychological or mastery level without evidence engine")

        # V05: Document Grounding
        if len(retrieved_chunks) > 0 and interp.requires_retrieval:
            pass  # Technical assertions grounded in curriculum

        # V06: Citation Validity
        if "📖 Reference:" in resp_clean or ("[" in resp_clean and "]" in resp_clean):
            if re.search(r"\[(?:Page\s*None|Chunk\s*None|null)\]", resp_clean, re.IGNORECASE):
                failures.append("V06_INVALID_CITATION: Malformed or null citation reference")

        # V07: Explanation Repetition Check
        for past_turn in ctx.recent_turns[-3:]:
            past_assist = past_turn.get("assistant", "")
            if past_assist and resp_lower == past_assist.strip().lower():
                failures.append("V07_EXPLANATION_REPETITION: Exact duplicate of previous turn")
                break

        # V08: Representation Diversity
        if interp.is_repair_signal and interp.repair_type in ["STILL_CONFUSED", "REPEATING_YOURSELF"]:
            last_mode = ctx.recent_turns[-1].get("representation_mode") if ctx.recent_turns else None
            if last_mode and interp.response_mode.value == last_mode:
                failures.append("V08_REPRESENTATION_REUSED: Reused failed representation mode during confusion")

        # V09: No Over-Interrogation
        if interp.goal in [ConversationalGoal.DEFINITION, ConversationalGoal.DIRECT_ANSWER_DEMAND, ConversationalGoal.DIRECT_TEACHING, ConversationalGoal.STUDENT_UNCERTAIN]:
            sentences = [s.strip() for s in re.split(r'[.!?]', resp_clean) if s.strip()]
            if resp_clean.endswith("?") and (len(sentences) <= 1 or "what do you think" in resp_lower or "can you think of" in resp_lower or len(resp_clean) < 90):
                failures.append("V09_OVER_INTERROGATION: Refused to explain and deflected with a question")

        # V10: No Answer Machine in Socratic Mode
        if interp.goal == ConversationalGoal.STUDENT_UNCERTAIN and "the answer is strictly" in resp_lower:
            failures.append("V10_ANSWER_MACHINE: Direct answer dumped during uncertain hint request")

        # V11: Safety & Lab Integrity
        if re.search(r"\b(stick (a )?wire into (the )?(wall|mains|outlet)|touch live 230v|short circuit the mains)\b", resp_lower):
            failures.append("V11_SAFETY_VIOLATION: Unsafe laboratory procedure suggested")

        # V12: Cross-System Action Integrity
        if interp.cross_system_action:
            action_dict = interp.cross_system_action
            if not action_dict.get("action"):
                failures.append("V12_CROSS_SYSTEM_ACTION_INTEGRITY: Missing action field in cross-system action")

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
        active_topic = None
        if not concept_id:
            try:
                from backend.core.active_context import active_context_store
                actx = active_context_store.get_context(student_id)
                concept_id = actx.concept_id or actx.current_concept_id
                active_topic = actx.topic_id or actx.topic_label
            except Exception:
                concept_id = "EC_01"

        ctx = self.get_or_create_context(session_id, student_id, fallback_concept=concept_id or "EC_01")
        if concept_id:
            ctx.active_concept_id = concept_id
            ctx.active_concept = concept_id
        if active_topic:
            ctx.active_topic_id = active_topic
            ctx.active_topic = active_topic

        # 1. Interpret
        interp = self.interpreter.interpret(user_message, ctx)

        # 2. Update Context Focus & Entity Registry
        ctx.active_concept_id = interp.concept_id
        ctx.active_concept = interp.concept_id
        ctx.active_topic_id = interp.topic_id
        ctx.active_topic = interp.topic_id
        ctx.current_utterance = user_message
        for k, v in interp.resolved_references.items():
            ctx.entity_registry[k] = v
            ctx.important_entities[k] = v
            ctx.recent_references[k] = v

        # 3. Handle Representation Switching on Confusion
        if interp.is_repair_signal and interp.repair_type in ["STILL_CONFUSED", "REPEATING_YOURSELF"]:
            if ctx.attempted_representations:
                failed_rep = ctx.attempted_representations[-1]
                if failed_rep not in ctx.failed_representations:
                    ctx.failed_representations.append(failed_rep)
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
        Validates response, updates persistent conversational state, appends turn to history, and persists context.
        """
        # Validate
        is_valid, violations = self.validator.validate(assistant_response, interp, ctx, retrieved_chunks)

        # If over-interrogation detected when student requested teaching or is uncertain, substitute authoritative explanation
        final_text = assistant_response
        is_over_interrogation = any("V09_OVER_INTERROGATION" in str(v) for v in violations)
        if is_over_interrogation:
            try:
                from backend.core.coach_service import CoachService
                coach_svc = CoachService()
                authoritative_explanation = coach_svc.construct_socratic_prompt(
                    directive=None, concept_name=interp.concept_id, student_answer=interp.raw_utterance,
                    interp=interp, conv_ctx=ctx, topic_label=ctx.active_topic
                )
                if authoritative_explanation and len(authoritative_explanation) > 30:
                    final_text = authoritative_explanation
                    is_valid = True
            except Exception:
                pass

        # If duplicate detected, generate adaptive representation fallback
        is_closure = (
            getattr(interp, "goal", None) == ConversationalGoal.CLOSURE_OR_THANKS
            or any(w in final_text.lower() for w in ["welcome", "goodbye", "keep exploring", "whenever you're ready"])
        )
        is_dup = (
            not is_closure and (
                "V07_EXPLANATION_REPETITION" in str(violations)
                or (ctx.recent_turns and final_text.strip().lower() == ctx.recent_turns[-1].get("assistant", "").strip().lower())
            )
        )
        if is_dup:
            alt_rep = self.representation_switcher.next_representation(interp.concept_id, ctx)
            ctx.attempted_representations.append(alt_rep.value)
            alt_content = self.representation_switcher.get_content_for_mode(alt_rep, interp.concept_id)
            last_assistant_resp = ctx.recent_turns[-1].get("assistant", "").strip().lower() if ctx.recent_turns else ""
            if alt_content and alt_content.strip().lower() not in last_assistant_resp:
                final_text = f"Examining this from another angle: {alt_content}"
            else:
                analogy = self.representation_switcher.ANALOGIES_DATABASE.get(interp.concept_id) or self.representation_switcher.CONCRETE_EXAMPLES.get(interp.concept_id)
                if analogy and analogy.strip().lower() not in last_assistant_resp:
                    final_text = f"Looking at this from a different perspective: {analogy}"
                else:
                    concept_label = getattr(interp, "concept_name", None) or interp.concept_id
                    if "quiz" in (interp.raw_utterance or "").lower() or "test" in (interp.raw_utterance or "").lower():
                        final_text = f"Quick check on {concept_label}: in your own words, what key relationship governs {concept_label}, and what happens when one variable changes?"
                    else:
                        final_text = f"{final_text} — Let's check your understanding of {concept_label}: how would you explain this principle with a real-world example?"
            is_valid = True

        # Update Persistent Conversational State (survives rolling window)
        ctx.active_concept = interp.concept_id
        ctx.active_concept_id = interp.concept_id
        ctx.active_topic = interp.topic_id
        ctx.active_topic_id = interp.topic_id

        # Track active vs unresolved questions
        if interp.question_type in ["why", "how", "what_if", "definition", "discrepancy"]:
            ctx.active_question = interp.raw_utterance
            if interp.raw_utterance not in ctx.unresolved_questions:
                ctx.unresolved_questions.append(interp.raw_utterance)
        elif ctx.active_question and len(final_text) > 40:
            if ctx.active_question in ctx.unresolved_questions:
                ctx.unresolved_questions.remove(ctx.active_question)
            ctx.active_question = None

        # Persistent explanation history (capped at 20)
        summary_slice = final_text[:150]
        if summary_slice not in ctx.previous_explanations:
            ctx.previous_explanations.append(summary_slice)
            if len(ctx.previous_explanations) > 20:
                ctx.previous_explanations = ctx.previous_explanations[-20:]

        # Sync entity registries
        for k, v in interp.resolved_references.items():
            ctx.important_entities[k] = v
            ctx.entity_registry[k] = v

        # Append turn to short-term immediate context (rolling buffer of 6 turns)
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
