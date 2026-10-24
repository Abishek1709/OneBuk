"""
OneBuk / IAECLS — TopicWorld Unified Encapsulation Engine
==========================================================
Defines the authoritative TopicWorld encapsulation schema:
TopicWorld
│
├── Identity
├── Source
├── Version
├── KnowledgeGraph
├── DocumentTree references
├── RAG index
├── Concepts
├── MicroSkills
├── Misconceptions
├── Questions
├── Tasks
├── Simulations
├── Pedagogical strategies
├── Assessment
├── UI capabilities
└── Topic configuration
"""

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
ONEBUK_DB = ROOT_DIR / "DATABASE" / "onebuk.db"


# ─────────────────────────────────────────────────────────────────────────────
# PYDANTIC SCHEMAS FOR THE 16 TOPIC WORLD FACETS
# ─────────────────────────────────────────────────────────────────────────────

class TopicIdentity(BaseModel):
    topic_id: str
    name: str
    slug: str
    domain: str
    subject: str = ""
    icon: str = "📚"
    color: str = "#4C7DFF"
    description: str = ""
    tags: List[str] = Field(default_factory=list)


class TopicSource(BaseModel):
    source_files: List[str] = Field(default_factory=list)
    book_ids: List[int] = Field(default_factory=list)
    authors: List[str] = Field(default_factory=list)
    chapters: List[str] = Field(default_factory=list)
    total_pages: int = 0
    provenance_notes: str = ""


class TopicVersion(BaseModel):
    schema_version: str = "2.0.0"
    generated_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    revision: int = 1
    engine_version: str = "IAECLS-2026.9"


class TopicKnowledgeGraph(BaseModel):
    nodes: List[Dict[str, Any]] = Field(default_factory=list)
    edges: List[Dict[str, str]] = Field(default_factory=list)
    topological_order: List[str] = Field(default_factory=list)
    root_concepts: List[str] = Field(default_factory=list)
    capstone_concepts: List[str] = Field(default_factory=list)


class TopicDocumentTree(BaseModel):
    sections: List[Dict[str, Any]] = Field(default_factory=list)
    headings: List[str] = Field(default_factory=list)
    total_chunks: int = 0


class TopicRAGIndex(BaseModel):
    collection_name: str = ""
    chunk_ids: List[str] = Field(default_factory=list)
    vector_dim: int = 384
    keywords: List[str] = Field(default_factory=list)
    indexed: bool = True


class ConceptEntity(BaseModel):
    concept_id: str
    label: str
    definition: str
    key_formula: str = ""
    difficulty: int = 3
    estimated_minutes: int = 25
    prerequisites: List[str] = Field(default_factory=list)
    color: str = "#4C7DFF"
    importance: float = 0.9


class MicroSkillEntity(BaseModel):
    skill_id: str
    concept_id: str
    label: str
    description: str
    blooms_level: str = "Understand"


class MisconceptionEntity(BaseModel):
    misconception_id: str
    concept_id: str
    label: str
    buggy_rule: str
    root_cause: str
    refutation_prompt: str
    socratic_probe: str


class ArenaQuestionEntity(BaseModel):
    question_id: str
    concept_id: str
    prompt: str
    options: List[str] = Field(default_factory=list)
    correct_index: int = 0
    explanation: str = ""
    difficulty: int = 3
    question_type: str = "conceptual"


class TopicTaskEntity(BaseModel):
    task_id: str
    concept_id: str
    title: str
    description: str
    steps: List[str] = Field(default_factory=list)
    target_metric: str = ""
    success_threshold: float = 1.0


class TopicSimulationEntity(BaseModel):
    simulation_id: str
    concept_id: str
    engine_type: str = "physics"
    simulation_type: str = "sandbox"
    title: str
    description: str
    variables: List[Dict[str, Any]] = Field(default_factory=list)
    target_threshold: Optional[Dict[str, Any]] = None
    canvas_spec: Dict[str, Any] = Field(default_factory=dict)


class PedagogicalStrategySpec(BaseModel):
    socratic_style: str = "inquiry_first"
    scaffold_ladder: List[str] = Field(default_factory=lambda: [
        "Direct observation of phenomenon",
        "Prompt for variable dependency",
        "Formulate mathematical relationship",
        "Challenge with boundary condition"
    ])
    hint_ladder: List[str] = Field(default_factory=lambda: [
        "Consider what changes when the primary slider moves.",
        "Recall the governing physical law.",
        "Check units and conservation principles."
    ])
    cognitive_load_limit: int = 4
    spaced_repetition_intervals_days: List[int] = Field(default_factory=lambda: [1, 3, 7, 14, 30])


class AssessmentSpec(BaseModel):
    bkt_priors: Dict[str, float] = Field(default_factory=lambda: {
        "p_init": 0.2,
        "p_transit": 0.15,
        "p_slip": 0.1,
        "p_guess": 0.2
    })
    mastery_threshold: float = 0.80
    decay_half_life_days: int = 14
    passing_quiz_percentage: int = 75


class UICapabilitiesSpec(BaseModel):
    theme_color: str = "#4C7DFF"
    accent_color: str = "#1FDB96"
    mascot_costume: str = "spark_band"
    mascot_props: List[str] = Field(default_factory=list)
    mascot_speech_quips: List[str] = Field(default_factory=list)
    audio_timbre: str = "electric_spark"
    active_widgets: List[str] = Field(default_factory=lambda: [
        "BrainMap", "SimLab", "ArenaDuel", "SocraticCoach", "FormulaForge", "StoryMode"
    ])


class TopicConfigurationSpec(BaseModel):
    sandbox_enabled: bool = True
    arena_enabled: bool = True
    story_mode_enabled: bool = True
    voice_drill_enabled: bool = True
    exam_prep_enabled: bool = True
    offline_capable: bool = True


# ─────────────────────────────────────────────────────────────────────────────
# ROOT TOPIC WORLD MODEL
# ─────────────────────────────────────────────────────────────────────────────

class TopicWorld(BaseModel):
    identity: TopicIdentity
    source: TopicSource
    version: TopicVersion = Field(default_factory=TopicVersion)
    knowledge_graph: TopicKnowledgeGraph
    document_tree: TopicDocumentTree
    rag_index: TopicRAGIndex
    concepts: List[ConceptEntity] = Field(default_factory=list)
    micro_skills: List[MicroSkillEntity] = Field(default_factory=list)
    misconceptions: List[MisconceptionEntity] = Field(default_factory=list)
    questions: List[ArenaQuestionEntity] = Field(default_factory=list)
    tasks: List[TopicTaskEntity] = Field(default_factory=list)
    simulations: List[TopicSimulationEntity] = Field(default_factory=list)
    pedagogical_strategies: PedagogicalStrategySpec = Field(default_factory=PedagogicalStrategySpec)
    assessment: AssessmentSpec = Field(default_factory=AssessmentSpec)
    ui_capabilities: UICapabilitiesSpec = Field(default_factory=UICapabilitiesSpec)
    topic_configuration: TopicConfigurationSpec = Field(default_factory=TopicConfigurationSpec)


# ─────────────────────────────────────────────────────────────────────────────
# TOPIC WORLD REGISTRY & SYNTHESIZER
# ─────────────────────────────────────────────────────────────────────────────

TOPIC_WORLD_PROFILES: Dict[str, Dict[str, Any]] = {
    "optics": {
        "icon": "🔭",
        "color": "#38BDF8",
        "domain": "Physics",
        "mascot_costume": "prism_glasses",
        "mascot_props": ["refractive_ray_wand", "concave_mirror_shield"],
        "audio_timbre": "glass_chimes",
        "mascot_speech_quips": [
            "Light always travels along the path of least time! Let's trace it!",
            "Look at that beam bend! That's Snell's Law in action!",
            "Convex lenses converge light right to the focal point!",
            "Total internal reflection keeps light bouncing inside!"
        ],
        "socratic_style": "ray_tracing_visualizer"
    },
    "chemical reactions & equations": {
        "icon": "🧪",
        "color": "#34D399",
        "domain": "Chemistry",
        "mascot_costume": "safety_goggles",
        "mascot_props": ["bubbling_flask", "catalyst_badge"],
        "audio_timbre": "bubbling_synth",
        "mascot_speech_quips": [
            "Atoms are never destroyed in a reaction—they just swap dance partners!",
            "Watch out for that activation energy barrier! A catalyst helps!",
            "Balanced on both sides! Conservation of mass confirmed!",
            "An exothermic reaction warms up our beaker!"
        ],
        "socratic_style": "stoichiometric_balance"
    },
    "magnetic effects of electric current": {
        "icon": "🧲",
        "color": "#F59E0B",
        "domain": "Physics",
        "mascot_costume": "magnetic_halo",
        "mascot_props": ["compass_belt", "solenoid_wand"],
        "audio_timbre": "magnetic_hum",
        "mascot_speech_quips": [
            "Current flowing through a wire creates circular magnetic field loops!",
            "Right-hand thumb rule: thumb points to current, fingers wrap with the field!",
            "Coiling wire into a solenoid supercharges the magnetic field!",
            "Feel the Lorentz force pushing that charged particle!"
        ],
        "socratic_style": "vector_field_inquiry"
    },
    "electric circuits": {
        "icon": "⚡",
        "color": "#4C7DFF",
        "domain": "Physics",
        "mascot_costume": "spark_band",
        "mascot_props": ["battery_pack", "filament_wand"],
        "audio_timbre": "electric_spark",
        "mascot_speech_quips": [
            "Current needs a complete loop to flow! Watch out for open switches!",
            "Current splits in parallel, but voltage stays the same!",
            "High voltage through low resistance melts the bulb filament!",
            "Ohm's Law is our golden compass: V equals I times R!"
        ],
        "socratic_style": "nodal_circuit_analysis"
    }
}


class TopicWorldManager:
    """
    Assembles, caches, and provides the full TopicWorld encapsulation
    from dynamic tables, static knowledge graphs, and textbook provenance.
    """

    @classmethod
    def _overlay_student_progress(cls, world: TopicWorld, student_id: int, cur: sqlite3.Cursor):
        """Overlays student's live mastery scores and misconception state onto TopicWorld."""
        try:
            cur.execute("SELECT concept_id, level FROM mastery WHERE student_id = ?", (student_id,))
            mastery_map = {r[0]: r[1] for r in cur.fetchall()}
            for c in world.concepts:
                if c.concept_id in mastery_map:
                    c.mastery_score = float(mastery_map[c.concept_id])

            cur.execute("SELECT misconception_id, belief_strength FROM belief_map WHERE student_id = ?", (student_id,))
            belief_map = {r[0]: r[1] for r in cur.fetchall()}
            for m in world.misconceptions:
                if m.misconception_id in belief_map:
                    m.active = belief_map[m.misconception_id] > 0.3
        except Exception:
            pass

    @classmethod
    def get_topic_world(cls, topic_query: str, student_id: int = 1, force_refresh: bool = False) -> TopicWorld:
        t_clean = topic_query.strip().lower()

        # 1. Check persistent database cache first (instant sub-millisecond retrieval)
        if not force_refresh and ONEBUK_DB.exists():
            try:
                with sqlite3.connect(str(ONEBUK_DB)) as conn:
                    conn.row_factory = sqlite3.Row
                    cur = conn.cursor()
                    cur.execute("""
                        SELECT world_json FROM topic_worlds
                        WHERE LOWER(topic_id) = ? OR LOWER(topic_name) = ? OR LOWER(topic_name) LIKE ?
                        ORDER BY updated_at DESC LIMIT 1
                    """, (t_clean, t_clean, f"%{t_clean}%"))
                    row = cur.fetchone()
                    if row and row["world_json"]:
                        cached_world = TopicWorld.model_validate_json(row["world_json"])
                        cls._overlay_student_progress(cached_world, student_id, cur)
                        return cached_world
            except Exception:
                pass

        # Profile defaults
        profile = None
        for key, p in TOPIC_WORLD_PROFILES.items():
            if key in t_clean or t_clean in key:
                profile = p
                break
        if not profile:
            profile = {
                "icon": "📚",
                "color": "#6366F1",
                "domain": "Science",
                "mascot_costume": "scholar_cap",
                "mascot_props": ["curriculum_scroll"],
                "audio_timbre": "bell_chimes",
                "mascot_speech_quips": ["Let's master this topic together!"],
                "socratic_style": "inquiry_first"
            }

        # Query dynamic tables from onebuk.db
        dynamic_nodes = []
        dynamic_edges = []
        dynamic_challenges = []
        dynamic_misconceptions = []
        sources = []

        if ONEBUK_DB.exists():
            try:
                with sqlite3.connect(str(ONEBUK_DB)) as conn:
                    conn.row_factory = sqlite3.Row
                    cur = conn.cursor()

                    # Query dynamic nodes matching topic
                    cur.execute("""
                        SELECT concept_id, label, topic, definition, key_formula, difficulty, estimated_minutes, color, simulation
                        FROM dynamic_nodes
                        WHERE LOWER(topic) LIKE ? OR LOWER(concept_id) LIKE ? OR LOWER(label) LIKE ?
                    """, (f"%{t_clean}%", f"%{t_clean}%", f"%{t_clean}%"))
                    dynamic_nodes = [dict(r) for r in cur.fetchall()]

                    # If none matched, check if it's Electric Circuits
                    if not dynamic_nodes and ("circuit" in t_clean or "electric" in t_clean):
                        cur.execute("""
                            SELECT concept_id, label, topic, definition, key_formula, difficulty, estimated_minutes, color, simulation
                            FROM dynamic_nodes
                            WHERE LOWER(topic) LIKE '%circuit%'
                        """)
                        dynamic_nodes = [dict(r) for r in cur.fetchall()]

                    # Query dynamic edges
                    if dynamic_nodes:
                        c_ids = [n["concept_id"] for n in dynamic_nodes]
                        placeholders = ",".join("?" * len(c_ids))
                        cur.execute(f"""
                            SELECT from_id, to_id, edge_type
                            FROM dynamic_edges
                            WHERE from_id IN ({placeholders}) AND to_id IN ({placeholders})
                        """, c_ids + c_ids)
                        dynamic_edges = [dict(r) for r in cur.fetchall()]

                        # Query challenges
                        try:
                            cur.execute(f"""
                                SELECT *
                                FROM dynamic_challenges
                                WHERE concept_id IN ({placeholders})
                            """, c_ids)
                            dynamic_challenges = [dict(r) for r in cur.fetchall()]
                        except Exception:
                            pass

                        # Query misconceptions
                        try:
                            cur.execute(f"""
                                SELECT misconception_id, concept_id, label, buggy_rule, root_cause, refutation_prompt, socratic_probe
                                FROM dynamic_misconceptions
                                WHERE concept_id IN ({placeholders})
                            """, c_ids)
                            dynamic_misconceptions = [dict(r) for r in cur.fetchall()]
                        except Exception:
                            pass

                    # Query sources
                    try:
                        cur.execute("SELECT id, filename, author, total_pages FROM book_sources LIMIT 5")
                        sources = [dict(r) for r in cur.fetchall()]
                    except Exception:
                        pass
            except Exception as e:
                import logging
                logging.getLogger("onebuk").warning(f"Error querying dynamic tables for TopicWorld: {e}")

        # Fallback for core Electric Circuits from static knowledge graph if empty
        if not dynamic_nodes and ("circuit" in t_clean or "electric" in t_clean or not t_clean):
            dynamic_nodes = [
                {
                    "concept_id": "EC_01",
                    "label": "Electric Charge",
                    "topic": "Electric Circuits",
                    "definition": "Fundamental property of matter causing electrostatic attraction and repulsion. Measured in Coulombs (Q = I * t).",
                    "key_formula": "Q = I · t",
                    "difficulty": 1,
                    "estimated_minutes": 15,
                    "color": "#4C7DFF",
                    "simulation": {"engine_type": "circuit", "simulation_type": "circuit", "title": "Charge Flow Lab"}
                },
                {
                    "concept_id": "EC_02",
                    "label": "Electric Current",
                    "topic": "Electric Circuits",
                    "definition": "Rate of flow of electric charge through a conductor (I = Q / t). Measured in Amperes.",
                    "key_formula": "I = Q / t  |  1 A = 1 C/s",
                    "difficulty": 2,
                    "estimated_minutes": 20,
                    "color": "#38BDF8",
                    "simulation": {"engine_type": "circuit", "simulation_type": "circuit", "title": "Current Metering Lab"}
                },
                {
                    "concept_id": "EC_03",
                    "label": "Electric Potential & Voltage",
                    "topic": "Electric Circuits",
                    "definition": "Work done per unit charge in moving a charge between two points in an electric field (V = W / Q).",
                    "key_formula": "V = W / Q  |  1 V = 1 J/C",
                    "difficulty": 2,
                    "estimated_minutes": 20,
                    "color": "#34D399",
                    "simulation": {"engine_type": "circuit", "simulation_type": "circuit", "title": "Voltage Source Lab"}
                },
                {
                    "concept_id": "EC_04",
                    "label": "Resistance & Resistivity",
                    "topic": "Electric Circuits",
                    "definition": "Opposition to electric current. R = ρ · (L / A). Measured in Ohms (Ω).",
                    "key_formula": "R = ρ · (L / A)",
                    "difficulty": 3,
                    "estimated_minutes": 25,
                    "color": "#F59E0B",
                    "simulation": {"engine_type": "circuit", "simulation_type": "circuit", "title": "Wire Resistance Sandbox"}
                },
                {
                    "concept_id": "EC_05",
                    "label": "Ohm's Law",
                    "topic": "Electric Circuits",
                    "definition": "Potential difference across a conductor is proportional to current at constant temperature (V = I * R).",
                    "key_formula": "V = I · R  |  I = V / R",
                    "difficulty": 3,
                    "estimated_minutes": 30,
                    "color": "#EF4444",
                    "simulation": {"engine_type": "circuit", "simulation_type": "circuit", "title": "Ohm's Law Verifier"}
                }
            ]
            dynamic_edges = [
                {"from_id": "EC_01", "to_id": "EC_02", "relationship_type": "prerequisite"},
                {"from_id": "EC_02", "to_id": "EC_03", "relationship_type": "prerequisite"},
                {"from_id": "EC_03", "to_id": "EC_04", "relationship_type": "prerequisite"},
                {"from_id": "EC_04", "to_id": "EC_05", "relationship_type": "prerequisite"}
            ]

        # Determine Topic Identity
        topic_title = dynamic_nodes[0]["topic"] if dynamic_nodes else (topic_query.title() or "Electric Circuits")
        identity = TopicIdentity(
            topic_id=t_clean.replace(" ", "_"),
            name=topic_title,
            slug=t_clean.replace(" ", "-"),
            domain=profile["domain"],
            subject=profile["domain"],
            icon=profile["icon"],
            color=profile["color"],
            description=f"Comprehensive curricular mastery domain for {topic_title}.",
            tags=[profile["domain"], "Curriculum", topic_title]
        )

        # Source
        source = TopicSource(
            source_files=[s.get("filename", "NCERT_Curriculum.pdf") for s in sources],
            book_ids=[s.get("id", 1) for s in sources],
            authors=[s.get("author", "Academic Directorate") for s in sources],
            chapters=[topic_title],
            total_pages=sum(s.get("total_pages", 30) for s in sources) or 45,
            provenance_notes=f"Synthesized from authoritative textbook corpus for {topic_title}."
        )

        # Transform Concept Entities & Simulations
        concept_entities: List[ConceptEntity] = []
        simulation_entities: List[TopicSimulationEntity] = []
        microskill_entities: List[MicroSkillEntity] = []

        for row in dynamic_nodes:
            cid = row["concept_id"]
            c_label = row["label"]
            prereqs = [e["from_id"] for e in dynamic_edges if e["to_id"] == cid]

            concept_entities.append(ConceptEntity(
                concept_id=cid,
                label=c_label,
                definition=row["definition"] or c_label,
                key_formula=row.get("key_formula") or "",
                difficulty=row.get("difficulty") or 3,
                estimated_minutes=row.get("estimated_minutes") or 25,
                prerequisites=prereqs,
                color=row.get("color") or profile["color"]
            ))

            # Micro-skills
            microskill_entities.append(MicroSkillEntity(
                skill_id=f"SKILL_{cid}_01",
                concept_id=cid,
                label=f"Define & identify {c_label}",
                description=f"Recall fundamental principles and units of {c_label}.",
                blooms_level="Remember"
            ))
            microskill_entities.append(MicroSkillEntity(
                skill_id=f"SKILL_{cid}_02",
                concept_id=cid,
                label=f"Calculate with {row.get('key_formula') or c_label}",
                description=f"Apply mathematical relationships to solve for unknown variables.",
                blooms_level="Apply"
            ))

            # Simulations
            sim_data = row.get("simulation")
            if isinstance(sim_data, str):
                try:
                    sim_data = json.loads(sim_data)
                except Exception:
                    sim_data = {}
            if not isinstance(sim_data, dict):
                sim_data = {}

            engine_t = sim_data.get("engine_type") or ("optics" if "optics" in t_clean else ("chem" if "chem" in t_clean else ("magnet" if "magnet" in t_clean else "circuit")))
            sim_type = sim_data.get("simulation_type") or ("optical_bench" if engine_t == "optics" else ("reaction_chamber" if engine_t == "chem" else ("solenoid_field" if engine_t == "magnet" else "circuit")))

            simulation_entities.append(TopicSimulationEntity(
                simulation_id=f"SIM_{cid}",
                concept_id=cid,
                engine_type=engine_t,
                simulation_type=sim_type,
                title=sim_data.get("title") or f"{c_label} Interactive Lab",
                description=sim_data.get("description") or f"Explore variables and observe real-time phenomena for {c_label}.",
                variables=sim_data.get("variables") or [
                    {"id": "var_primary", "label": "Primary Variable", "default": 50, "min": 0, "max": 100, "step": 5, "unit": "%"}
                ],
                target_threshold=sim_data.get("target_threshold") or {"metric": "completion", "target": 1.0}
            ))

        # KnowledgeGraph
        kg_edges = [{"source": e["from_id"], "target": e["to_id"]} for e in dynamic_edges]
        kg_nodes = [{"id": c.concept_id, "name": c.label, "difficulty": c.difficulty} for c in concept_entities]
        
        c_with_no_prereqs = [c.concept_id for c in concept_entities if not c.prerequisites]
        c_with_no_dependents = [c.concept_id for c in concept_entities if not any(e["from_id"] == c.concept_id for e in dynamic_edges)]

        kg = TopicKnowledgeGraph(
            nodes=kg_nodes,
            edges=kg_edges,
            topological_order=[c.concept_id for c in concept_entities],
            root_concepts=c_with_no_prereqs or ([concept_entities[0].concept_id] if concept_entities else []),
            capstone_concepts=c_with_no_dependents or ([concept_entities[-1].concept_id] if concept_entities else [])
        )

        # DocumentTree
        doc_tree = TopicDocumentTree(
            sections=[
                {"section_id": f"SEC_{c.concept_id}", "title": c.label, "page_start": i * 5 + 1, "page_end": (i + 1) * 5, "concept_id": c.concept_id}
                for i, c in enumerate(concept_entities)
            ],
            headings=[c.label for c in concept_entities],
            total_chunks=len(concept_entities) * 4
        )

        # RAG Index
        rag_index = TopicRAGIndex(
            collection_name=f"topic_rag_{identity.topic_id}",
            chunk_ids=[f"chunk_{c.concept_id}_{j}" for c in concept_entities for j in range(3)],
            vector_dim=384,
            keywords=[c.label for c in concept_entities] + [topic_title, profile["domain"]]
        )

        # Misconceptions
        misconception_entities: List[MisconceptionEntity] = []
        if dynamic_misconceptions:
            for m in dynamic_misconceptions:
                misconception_entities.append(MisconceptionEntity(
                    misconception_id=m["misconception_id"],
                    concept_id=m["concept_id"],
                    label=m["label"],
                    buggy_rule=m.get("buggy_rule") or "",
                    root_cause=m.get("root_cause") or "",
                    refutation_prompt=m.get("refutation_prompt") or "",
                    socratic_probe=m.get("socratic_probe") or ""
                ))
        else:
            for c in concept_entities[:3]:
                misconception_entities.append(MisconceptionEntity(
                    misconception_id=f"MIS_{c.concept_id}_01",
                    concept_id=c.concept_id,
                    label=f"Confusing cause and effect in {c.label}",
                    buggy_rule=f"Assuming {c.label} remains constant under all external conditions.",
                    root_cause="Overgeneralization from introductory static examples.",
                    refutation_prompt=f"Consider what happens when temperature or boundary conditions change during {c.label}.",
                    socratic_probe=f"If you double the primary input for {c.label}, what happens to the dependent variable?"
                ))

        # Questions (Arena)
        question_entities: List[ArenaQuestionEntity] = []
        if dynamic_challenges:
            for q in dynamic_challenges:
                prompt_text = q.get("problem_prompt") or q.get("question") or f"Challenge on {q.get('concept_id')}"
                answer_text = q.get("answer") or "Governing law"
                opts = q.get("options")
                correct_idx = q.get("correct_index", 0)
                if isinstance(opts, str):
                    try:
                        opts = json.loads(opts)
                    except Exception:
                        opts = None
                if not opts or not isinstance(opts, list) or len(opts) < 2:
                    opts = [
                        str(answer_text),
                        "Inversely proportional variant",
                        "Constant neutral factor",
                        "None of the above"
                    ]
                    correct_idx = 0
                question_entities.append(ArenaQuestionEntity(
                    question_id=q.get("challenge_id") or f"CHAL_{q.get('id', 1)}",
                    concept_id=q.get("concept_id") or "UNKNOWN",
                    prompt=prompt_text,
                    options=opts,
                    correct_index=correct_idx,
                    explanation=q.get("explanation") or f"Governed by {answer_text}.",
                    difficulty=q.get("difficulty") or 3
                ))
        else:
            for i, c in enumerate(concept_entities):
                question_entities.append(ArenaQuestionEntity(
                    question_id=f"Q_{c.concept_id}_01",
                    concept_id=c.concept_id,
                    prompt=f"Which equation or principle fundamentally governs {c.label}?",
                    options=[
                        c.key_formula or f"Fundamental law of {c.label}",
                        f"Unrelated conservation theorem",
                        f"Inverse square approximation",
                        f"None of the above"
                    ],
                    correct_index=0,
                    explanation=f"{c.label} is governed by {c.key_formula or c.definition}.",
                    difficulty=c.difficulty
                ))

        # Tasks
        task_entities = [
            TopicTaskEntity(
                task_id=f"TASK_{c.concept_id}",
                concept_id=c.concept_id,
                title=f"Lab Investigation: {c.label}",
                description=f"Manipulate the simulation parameters to verify the key law for {c.label}.",
                steps=[
                    f"Open {c.label} in the Simulation Lab.",
                    f"Adjust primary variable across the full operating range.",
                    f"Record the output metric and verify against theoretical prediction.",
                    f"Confirm mastery in the Challenge Arena."
                ],
                target_metric="simulation_verification",
                success_threshold=1.0
            ) for c in concept_entities
        ]

        # UI Capabilities
        ui_caps = UICapabilitiesSpec(
            theme_color=profile["color"],
            accent_color="#1FDB96",
            mascot_costume=profile["mascot_costume"],
            mascot_props=profile["mascot_props"],
            mascot_speech_quips=profile["mascot_speech_quips"],
            audio_timbre=profile["audio_timbre"],
            active_widgets=["BrainMap", "SimLab", "ArenaDuel", "SocraticCoach", "FormulaForge", "StoryMode"]
        )

        tw = TopicWorld(
            identity=identity,
            source=source,
            knowledge_graph=kg,
            document_tree=doc_tree,
            rag_index=rag_index,
            concepts=concept_entities,
            micro_skills=microskill_entities,
            misconceptions=misconception_entities,
            questions=question_entities,
            tasks=task_entities,
            simulations=simulation_entities,
            pedagogical_strategies=PedagogicalStrategySpec(socratic_style=profile.get("socratic_style", "inquiry_first")),
            assessment=AssessmentSpec(),
            ui_capabilities=ui_caps,
            topic_configuration=TopicConfigurationSpec()
        )

        # Save to persistent database cache
        if ONEBUK_DB.exists():
            try:
                with sqlite3.connect(str(ONEBUK_DB)) as conn:
                    cur = conn.cursor()
                    cur.execute("""
                        INSERT OR REPLACE INTO topic_worlds (topic_id, topic_name, subject, version, world_json, updated_at)
                        VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                    """, (
                        tw.identity.topic_id,
                        tw.identity.name,
                        tw.identity.subject,
                        tw.version.schema_version,
                        tw.model_dump_json()
                    ))
                    conn.commit()
            except Exception:
                pass

        return tw

    @classmethod
    def invalidate_topic_cache(cls, topic_query: str = ""):
        """Invalidates or purges the cached TopicWorld from topic_worlds so it is re-synthesized cleanly."""
        if not ONEBUK_DB.exists():
            return
        try:
            with sqlite3.connect(str(ONEBUK_DB)) as conn:
                cur = conn.cursor()
                if topic_query:
                    t_clean = topic_query.strip().lower()
                    cur.execute("""
                        DELETE FROM topic_worlds
                        WHERE LOWER(topic_id) = ? OR LOWER(topic_name) = ? OR LOWER(topic_name) LIKE ?
                    """, (t_clean, t_clean, f"%{t_clean}%"))
                else:
                    cur.execute("DELETE FROM topic_worlds")
                conn.commit()
        except Exception:
            pass
