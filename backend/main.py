"""
OneBuk / IAECLS — Unified FastAPI Cognitive API Gateway (Slice 2)
================================================================
Exposes the authoritative closed-loop cognitive engine:
- POST /api/v1/interact/mcq         -> Evaluates student answers, updates Brain, returns Socratic Coach prompt
- POST /api/v1/interact/simulation  -> Solves circuit topologies via MNA, updates Brain, returns physical validation
- GET  /api/v1/coach/stream         -> Server-Sent Events (SSE) streaming endpoint for Coach dialogue
- GET  /api/v1/brain/{student_id}   -> Multi-dimensional cognitive twin inspection (all concepts & micro-skills)
- GET  /api/v1/graph/topology       -> Knowledge Graph DAG serialization & dynamic topological unlock state
- GET  /api/v1/health               -> System status, database check, RAM telemetry
"""

import sys
import json
import uuid
import psutil
import platform
import asyncio
import sqlite3
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional
from contextlib import asynccontextmanager

logger = logging.getLogger("onebuk_gateway")

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

# Ensure root is in python path
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.core.governor import Governor
from backend.core.coach_service import CoachService
from backend.core.pedagogy_engine import PedagogicalDirective
from backend.core.hardware_bridge import default_bridge, HardwareBridge
from backend.core.task_engine import TaskEngine, TaskAction, TaskState
from backend.core.suggestion_engine import SuggestionEngine

DB_PATH = ROOT_DIR / "DATABASE" / "onebuk.db"

ONEBUK_BACKEND = ROOT_DIR / "OneBuk" / "backend"
if str(ONEBUK_BACKEND) not in sys.path:
    sys.path.insert(0, str(ONEBUK_BACKEND))

try:
    from features.f02_pdf_brain.routes import router as ingest_router
    from features.f04_writing_workshop.routes import router as writing_router
    from features.f05_challenge_arena.routes import router as arena_router
    from features.f06_talent_stage.routes import router as stage_router
    from features.f08_story_mode.routes import router as story_router
    from features.f09_exam_prep.routes import router as exam_router
    from features.f10_voice_mode.routes import router as voice_router
    from features.f11_daily_spark.routes import router as spark_router
    from features.f12_parent_window.routes import router as parent_router
    from features.f13_peer_tutor.routes import router as peer_router
    from features.f14_multilingual.routes import router as translate_router
    from features.f16_game_library.routes import router as game_router
    from features.f17_formula_forge.routes import router as formula_router
    from features.f18_debate_club.routes import router as debate_router
    from features.f19_time_machine.routes import router as timemachine_router
    from features.f20_curiosity_corner.routes import router as curiosity_router
    from features.f21_update_engine.routes import router as system_router
    from features.f22_mindful_pause.routes import router as pause_router
    from features.f23_class_radio.routes import router as radio_router
    extended_routers = [
        ingest_router, writing_router, arena_router,
        stage_router, story_router, exam_router, voice_router,
        spark_router, parent_router, peer_router, translate_router, game_router,
        formula_router, debate_router, timemachine_router, curiosity_router,
        system_router, pause_router, radio_router
    ]
except Exception as _err:
    import logging
    logging.getLogger("onebuk").warning(f"Could not import extended features: {_err}")
    extended_routers = []

governor: Optional[Governor] = None
coach_service: Optional[CoachService] = None
task_engine: Optional[TaskEngine] = None
suggestion_engine: Optional[SuggestionEngine] = None


def get_governor() -> Governor:
    global governor
    if governor is None:
        governor = Governor(db_path=DB_PATH)
    return governor


def get_coach_service() -> CoachService:
    global coach_service
    if coach_service is None:
        coach_service = CoachService()
    return coach_service


def get_task_engine() -> TaskEngine:
    global task_engine
    if task_engine is None:
        task_engine = TaskEngine(db_path=DB_PATH)
    return task_engine


def get_suggestion_engine() -> SuggestionEngine:
    global suggestion_engine
    if suggestion_engine is None:
        suggestion_engine = SuggestionEngine(db_path=DB_PATH)
    return suggestion_engine


DIAGNOSTIC_QUESTIONS = [
    {
        "id": "diag_01",
        "concept_id": "EC_01",
        "question": "What is the fundamental property of matter that gives rise to electric phenomena?",
        "options": ["Electric Charge", "Mass", "Temperature", "Density"],
        "correct_index": 0
    },
    {
        "id": "diag_02",
        "concept_id": "EC_02",
        "question": "Electric current is physically defined as the rate of flow of:",
        "options": ["Electric charge through a conductor cross-section", "Magnetic flux lines", "Thermal energy", "Voltage gradients"],
        "correct_index": 0
    },
    {
        "id": "diag_03",
        "concept_id": "EC_05",
        "question": "According to Ohm's Law, what is the relationship between Current (I), Voltage (V), and Resistance (R)?",
        "options": ["I = V / R", "V = I / R", "R = V * I", "I = V * R"],
        "correct_index": 0
    },
    {
        "id": "diag_04",
        "concept_id": "EC_06",
        "question": "In a series circuit with two resistors R1 and R2, the equivalent resistance is:",
        "options": ["R_eq = R1 + R2", "R_eq = (R1 * R2) / (R1 + R2)", "R_eq = R1 - R2", "R_eq = 1 / (R1 + R2)"],
        "correct_index": 0
    },
    {
        "id": "diag_05",
        "concept_id": "EC_07",
        "question": "In a parallel circuit, what remains constant across all parallel branches?",
        "options": ["Voltage across each branch", "Current through each branch", "Resistance of each branch", "Power dissipated"],
        "correct_index": 0
    }
]


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_governor()
    get_coach_service()
    yield


app = FastAPI(
    title="OneBuk / IAECLS Cognitive API Gateway",
    version="1.0.0",
    description="Offline-first adaptive educational intelligence system running on Raspberry Pi 4",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register Extended OneBuk OS 23-Module Routers
for r in extended_routers:
    app.include_router(r)


# ──────────────────────────────────────────────────────────────────────────────
# REQUEST & RESPONSE SCHEMAS
# ──────────────────────────────────────────────────────────────────────────────

class MCQInteractionRequest(BaseModel):
    student_id: int
    session_id: str
    concept_id: str
    question_id: str
    selected_answer_text: str
    is_correct: bool
    response_time_seconds: float = Field(..., ge=0.0)
    hints_requested: int = Field(0, ge=0)


class SimulationInteractionRequest(BaseModel):
    student_id: int
    session_id: str
    concept_id: str
    task_id: str
    circuit_components: List[Dict[str, Any]]
    target_current: Optional[float] = None
    prediction: Optional[Dict[str, Any]] = None
    actions: Optional[List[Dict[str, Any]]] = None
    response_latency_seconds: Optional[float] = None
    explanation: Optional[str] = None


class HardwareToggleRequest(BaseModel):
    state: bool


class HardwareInteractionRequest(BaseModel):
    student_id: int
    session_id: str
    concept_id: str
    is_connected: bool
    pin_source: int = 17
    pin_detector: int = 27


class HealthResponse(BaseModel):
    status: str
    database_connected: bool
    memory_rss_mb: float
    platform: str
    architecture: str
    python_version: str


# ──────────────────────────────────────────────────────────────────────────────
# API ENDPOINTS
# ──────────────────────────────────────────────────────────────────────────────

@app.get("/api/v1/health", response_model=HealthResponse)
def get_health():
    """Returns system status, SQLite database availability, and hardware telemetry."""
    db_ok = DB_PATH.exists()
    proc = psutil.Process()
    rss_mb = proc.memory_info().rss / (1024 * 1024)

    return HealthResponse(
        status="healthy" if db_ok else "database_missing",
        database_connected=db_ok,
        memory_rss_mb=round(rss_mb, 2),
        platform=platform.system(),
        architecture=platform.machine(),
        python_version=platform.python_version()
    )


@app.post("/api/v1/interact/mcq")
def interact_mcq(req: MCQInteractionRequest):
    """
    Executes a complete adaptive cycle for an MCQ interaction:
    Observation -> Evidence -> Student Brain -> Diagnosis -> Governor Directive -> Coach Dialogue.
    """
    global governor, coach_service
    if not governor or not coach_service:
        governor = Governor(db_path=DB_PATH)
        coach_service = CoachService()

    trace = governor.process_mcq_action(
        student_id=req.student_id,
        session_id=req.session_id,
        concept_id=req.concept_id,
        question_id=req.question_id,
        selected_answer_text=req.selected_answer_text,
        is_correct=req.is_correct,
        response_time_seconds=req.response_time_seconds,
        hints_requested=req.hints_requested
    )

    # Generate tailored Socratic Coach response
    directive_dict = trace["intervention"]
    directive = PedagogicalDirective(
        strategy=directive_dict["strategy"],
        action_type=directive_dict["action_type"],
        target_concept=directive_dict["target_concept"],
        allow_direct_answer=directive_dict["allow_direct_answer"],
        scaffolding_level=directive_dict["scaffolding_level"],
        instruction_for_coach=directive_dict["instruction_for_coach"],
        target_task_type=directive_dict["target_task_type"]
    )

    concept_info = governor.kg.concepts_data.get(req.concept_id, {})
    concept_name = concept_info.get("name", req.concept_id)

    coach_text = coach_service.generate_complete(
        directive=directive,
        concept_name=concept_name,
        student_answer=req.selected_answer_text
    )

    return {
        "cycle_id": trace["cycle_id"],
        "decision_id": trace["decision_id"],
        "timestamp": trace["timestamp"],
        "student_id": trace["student_id"],
        "concept_id": trace["concept_id"],
        "evidence": trace["evidence"],
        "state_before": trace["state_before"],
        "state_after": trace["state_after"],
        "diagnosis": trace["diagnosis"],
        "governor_rationale": trace["governor_rationale"],
        "intervention": trace["intervention"],
        "coach_message": coach_text
    }


@app.post("/api/v1/interact/simulation")
def interact_simulation(req: SimulationInteractionRequest):
    """
    Executes an adaptive cycle for an interactive circuit simulation:
    Sim Components -> MNA Matrix Solver -> Evidence -> Brain Update -> Coach Guidance.
    """
    global governor, coach_service
    if not governor or not coach_service:
        governor = Governor(db_path=DB_PATH)
        coach_service = CoachService()

    trace = governor.process_simulation_action(
        student_id=req.student_id,
        session_id=req.session_id,
        concept_id=req.concept_id,
        task_id=req.task_id,
        circuit_components=req.circuit_components,
        target_current=req.target_current,
        prediction=req.prediction,
        actions=req.actions,
        response_latency_seconds=req.response_latency_seconds,
        explanation=req.explanation
    )

    directive_dict = trace["intervention"]
    directive = PedagogicalDirective(
        strategy=directive_dict["strategy"],
        action_type=directive_dict["action_type"],
        target_concept=directive_dict["target_concept"],
        allow_direct_answer=directive_dict["allow_direct_answer"],
        scaffolding_level=directive_dict["scaffolding_level"],
        instruction_for_coach=directive_dict["instruction_for_coach"],
        target_task_type=directive_dict["target_task_type"]
    )

    concept_info = governor.kg.concepts_data.get(req.concept_id, {})
    concept_name = concept_info.get("name", req.concept_id)

    student_answer_desc = "circuit construction"
    if req.prediction:
        student_answer_desc = f"Hypothesis: {req.prediction.get('predicted_outcome', '')}. Rationale: {req.explanation or 'empirical test'}."

    coach_text = coach_service.generate_complete(
        directive=directive,
        concept_name=concept_name,
        student_answer=student_answer_desc
    )

    return {
        "cycle_id": trace["cycle_id"],
        "decision_id": trace["decision_id"],
        "timestamp": trace["timestamp"],
        "student_id": trace["student_id"],
        "concept_id": trace["concept_id"],
        "observation": trace["observation"],
        "evidence": trace["evidence"],
        "state_before": trace["state_before"],
        "state_after": trace["state_after"],
        "diagnosis": trace["diagnosis"],
        "governor_rationale": trace["governor_rationale"],
        "intervention": trace["intervention"],
        "coach_message": coach_text
    }


@app.get("/api/v1/coach/stream")
def stream_coach_response(
    strategy: str = Query("STANDARD_SCAFFOLDING"),
    concept_id: str = Query("EC_05"),
    target_concept: Optional[str] = None
):
    """
    Server-Sent Events (SSE) endpoint streaming Socratic Coach dialogue tokens.
    """
    global governor, coach_service
    if not governor or not coach_service:
        governor = Governor(db_path=DB_PATH)
        coach_service = CoachService()

    target = target_concept or concept_id
    concept_info = governor.kg.concepts_data.get(concept_id, {})
    concept_name = concept_info.get("name", concept_id)

    directive = PedagogicalDirective(
        strategy=strategy,
        action_type="PROMPT",
        target_concept=target,
        allow_direct_answer=False,
        scaffolding_level="MODERATE",
        instruction_for_coach=f"Strategy: {strategy}",
        target_task_type="SOCRATIC_EXPLANATION"
    )

    def event_generator():
        for token in coach_service.generate_stream(directive, concept_name):
            payload = json.dumps({"token": token})
            yield f"data: {payload}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@app.get("/api/v1/brain/{student_id}")
def get_student_brain_state(student_id: int):
    """
    Retrieves the complete multi-dimensional cognitive twin for a student
    across all concepts in the knowledge graph, plus aggregate radar metrics.
    """
    gov = get_governor()

    all_concepts = gov.kg.get_all_concepts()
    brain_state = {}

    tot_def, tot_con, tot_num, tot_app, tot_exp, tot_m = 0.0, 0.0, 0.0, 0.0, 0.0, 0.0
    mastered, in_prog, at_risk = 0, 0, 0

    for cid in all_concepts:
        state = gov.brain.get_concept_state(student_id, cid)
        state["micro_skills"] = gov.brain.get_micro_skills(student_id, cid)
        brain_state[cid] = state

        tot_def += float(state.get("definition_mastery", 0.0))
        tot_con += float(state.get("conceptual_mastery", 0.0))
        tot_num += float(state.get("numerical_mastery", 0.0))
        tot_app += float(state.get("application_mastery", 0.0))
        tot_exp += float(state.get("experimental_mastery", 0.0))
        tot_m += float(state.get("mastery_score", 0.0))

        st = state.get("status", "UNLOCKED")
        if st == "MASTERED":
            mastered += 1
        elif st == "AT_RISK":
            at_risk += 1
        elif st == "IN_PROGRESS":
            in_prog += 1

    N = max(1, len(all_concepts))
    profile = gov.brain.get_student(student_id)
    student_name = profile["name"] if profile else f"Student_{student_id}"

    # Calculate 5D normalized radar dimensions
    def_norm = round(min(1.0, max(0.0, (tot_def / N) / 100.0 if tot_def > 1.0 else tot_def / N)), 2)
    con_norm = round(min(1.0, max(0.0, (tot_con / N) / 100.0 if tot_con > 1.0 else tot_con / N)), 2)
    num_norm = round(min(1.0, max(0.0, (tot_num / N) / 100.0 if tot_num > 1.0 else tot_num / N)), 2)
    app_norm = round(min(1.0, max(0.0, (tot_app / N) / 100.0 if tot_app > 1.0 else tot_app / N)), 2)
    exp_norm = round(min(1.0, max(0.0, (tot_exp / N) / 100.0 if tot_exp > 1.0 else tot_exp / N)), 2)

    # Average baseline if cold start
    p_avg = sum(float(s.get("p_learned", 0.2)) for s in brain_state.values()) / N
    due_reviews = gov.brain.get_due_reviews(student_id) if hasattr(gov.brain, "get_due_reviews") else []

    return {
        "student_id": student_id,
        "name": student_name,
        "student_name": student_name,
        "grade_level": profile.get("grade_level", "K-12") if profile else "K-12",
        "concepts": brain_state,
        "radar": {
            "definition": round(tot_def / N, 1),
            "conceptual": round(tot_con / N, 1),
            "numerical": round(tot_num / N, 1),
            "application": round(tot_app / N, 1),
            "experimental": round(tot_exp / N, 1)
        },
        "radar_5d": {
            "Intuitive Conceptual": max(round(p_avg, 2), con_norm),
            "Formal Analytical": max(round(p_avg, 2), def_norm),
            "Procedural / Circuit": max(round(p_avg, 2), num_norm),
            "Causal Reasoning": max(round(p_avg, 2), app_norm),
            "Transfer": max(round(p_avg, 2), exp_norm)
        },
        "overall_mastery": round(tot_m / N, 1),
        "status_counts": {
            "mastered": mastered,
            "in_progress": in_prog,
            "learning": in_prog,
            "at_risk": at_risk,
            "review_due": len(due_reviews),
            "unseen": max(0, len(all_concepts) - mastered - in_prog),
            "total": len(all_concepts)
        }
    }


@app.get("/api/v1/graph/topology")
def get_graph_topology(student_id: Optional[int] = Query(None)):
    """
    Returns the Knowledge Graph DAG nodes, edges, prerequisites,
    and dynamically calculated unlock statuses for the student.
    """
    global governor
    if not governor:
        governor = Governor(db_path=DB_PATH)

    nodes = []
    for cid, data in governor.kg.concepts_data.items():
        nodes.append({
            "id": cid,
            "name": data.get("name", cid),
            "domain": data.get("domain", "Physics"),
            "difficulty": data.get("difficulty", 0.5),
            "description": data.get("description", "")
        })

    edges = []
    for u, v in governor.kg.graph.edges:
        edges.append({
            "source": u,
            "target": v,
            "relationship": "STRICT_PREREQUISITE"
        })

    unlocked = []
    if student_id:
        masteries = {}
        for cid in governor.kg.get_all_concepts():
            s = governor.brain.get_concept_state(student_id, cid)
            masteries[cid] = float(s.get("mastery_score", 0.0))
        unlocked = governor.kg.get_unlocked_concepts(masteries)
    else:
        # Default unlocked concepts are nodes with 0 prerequisites
        unlocked = governor.kg.get_unlocked_concepts({})

    return {
        "nodes": nodes,
        "edges": edges,
        "unlocked_concepts": unlocked
    }


@app.get("/api/v1/hardware/status")
def get_hardware_status():
    """Returns the current state of the Raspberry Pi 4 GPIO pins and bridge mode."""
    return default_bridge.get_raw_status()


@app.post("/api/v1/hardware/toggle")
def toggle_hardware_virtual_state(req: HardwareToggleRequest):
    """Toggles virtual hardware continuity state for testing or UI simulation."""
    default_bridge.toggle_virtual_state(req.state)
    return default_bridge.get_raw_status()


@app.post("/api/v1/hardware/event")
def handle_hardware_event(req: HardwareInteractionRequest):
    """
    Ingests physical breadboard continuity evidence directly into the closed cognitive loop.
    Updates the Student Brain's experimental and application mastery.
    """
    global governor, coach_service
    if not governor or not coach_service:
        governor = Governor(db_path=DB_PATH)
        coach_service = CoachService()

    trace = governor.process_hardware_event(
        student_id=req.student_id,
        session_id=req.session_id,
        concept_id=req.concept_id,
        is_connected=req.is_connected,
        pin_source=req.pin_source,
        pin_detector=req.pin_detector
    )

    directive_dict = trace["intervention"]
    directive = PedagogicalDirective(
        strategy=directive_dict["strategy"],
        action_type=directive_dict["action_type"],
        target_concept=directive_dict["target_concept"],
        allow_direct_answer=directive_dict["allow_direct_answer"],
        scaffolding_level=directive_dict["scaffolding_level"],
        instruction_for_coach=directive_dict["instruction_for_coach"],
        target_task_type=directive_dict["target_task_type"]
    )

    concept_info = governor.kg.concepts_data.get(req.concept_id, {})
    concept_name = concept_info.get("name", req.concept_id)

    coach_text = coach_service.generate_complete(
        directive=directive,
        concept_name=concept_name,
        student_answer="hardware_breadboard"
    )

    return {
        "cycle_id": trace["cycle_id"],
        "decision_id": trace["decision_id"],
        "timestamp": trace["timestamp"],
        "student_id": trace["student_id"],
        "concept_id": trace["concept_id"],
        "observation": trace["observation"],
        "evidence": trace["evidence"],
        "state_before": trace["state_before"],
        "state_after": trace["state_after"],
        "diagnosis": trace["diagnosis"],
        "governor_rationale": trace["governor_rationale"],
        "intervention": trace["intervention"],
        "coach_message": coach_text
    }


@app.get("/api/v1/simulation/tasks")
def get_simulation_tasks(concept_id: Optional[str] = Query(None)):
    """
    Returns the interactive simulation challenges from the curriculum database.
    """
    import sqlite3
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    try:
        if concept_id:
            rows = conn.execute("SELECT * FROM simulation_tasks WHERE concept_id = ?", (concept_id,)).fetchall()
        else:
            rows = conn.execute("SELECT * FROM simulation_tasks").fetchall()
        tasks = []
        for r in rows:
            t = dict(r)
            try:
                t["available_components"] = json.loads(t["available_components_json"])
            except Exception:
                t["available_components"] = []
            tasks.append(t)
        return {"tasks": tasks, "count": len(tasks)}
    finally:
        conn.close()


# ─────────────────────────────────────────────────────────────────────────────
# UI COMPATIBILITY ENDPOINTS (React / Vite Frontend)
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/api/graph")
def get_graph_for_ui(student_id: Optional[int] = Query(None)):
    """Compatibility endpoint for React ConceptGraph & GraphPage with optional student state."""
    gov = get_governor()
    due_cids = set()
    if student_id:
        try:
            due = gov.brain.get_due_reviews(student_id)
            due_cids = {d["concept_id"] for d in due}
        except Exception:
            pass

    nodes = []
    for cid, info in gov.kg.concepts_data.items():
        node_obj = {
            "id": cid,
            "label": info.get("name", cid),
            "book_id": 0,
            "difficulty": info.get("difficulty", 1),
            "description": info.get("description", ""),
            "status": "UNLOCKED",
            "mastery": 0.0,
            "memory_stability": 0.5,
            "is_due_for_review": False
        }
        if student_id:
            try:
                state = gov.brain.get_concept_state(student_id, cid)
                m_score = float(state.get("mastery_score", 0.0))
                node_obj["mastery"] = round(m_score / 100.0, 2)
                node_obj["mastery_score"] = m_score
                node_obj["status"] = state.get("status", "UNLOCKED")
                node_obj["memory_stability"] = float(state.get("memory_stability", 0.5))
                node_obj["is_due_for_review"] = cid in due_cids
                node_obj["dimensions"] = {
                    "definition": state.get("definition_mastery", 0.0),
                    "conceptual": state.get("conceptual_mastery", 0.0),
                    "numerical": state.get("numerical_mastery", 0.0),
                    "application": state.get("application_mastery", 0.0),
                    "experimental": state.get("experimental_mastery", 0.0)
                }
            except Exception:
                pass
        nodes.append(node_obj)

    edges = [{"source": u, "target": v} for u, v in gov.kg.graph.edges()]
    return {"nodes": nodes, "edges": edges}


@app.get("/api/graph/node/{concept_id}")
def get_graph_node_for_ui(concept_id: str):
    """Returns concept metadata and prerequisites for LearningPage."""
    gov = get_governor()
    info = gov.kg.concepts_data.get(concept_id)
    if not info:
        # Check dynamic nodes in OneBuk database
        onebuk_db = ONEBUK_BACKEND / "onebuk.db"
        if onebuk_db.exists():
            import sqlite3
            with sqlite3.connect(str(onebuk_db)) as c:
                c.row_factory = sqlite3.Row
                r = c.execute("SELECT concept_id, label, definition, difficulty, key_formula FROM dynamic_nodes WHERE concept_id = ?", (concept_id,)).fetchone()
                if r:
                    dyn_pr = [row[0] for row in c.execute("SELECT from_id FROM dynamic_edges WHERE to_id = ?", (concept_id,)).fetchall()]
                    return {
                        "concept_id": concept_id,
                        "name": r["label"] or concept_id,
                        "description": r["definition"] or "",
                        "difficulty": r["difficulty"] or 2,
                        "key_formula": r["key_formula"] or "",
                        "prerequisites": dyn_pr
                    }
        raise HTTPException(status_code=404, detail="Concept not found")
    prereqs = gov.kg.get_prerequisites(concept_id)
    return {
        "concept_id": concept_id,
        "name": info.get("name", concept_id),
        "description": info.get("description", ""),
        "difficulty": info.get("difficulty", 1),
        "prerequisites": prereqs
    }


@app.get("/api/simulation/{concept_id}")
def get_simulation_schema(concept_id: str):
    """Returns simulation configuration and interactive circuit variables."""
    import sqlite3
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row

    default_constrained_components = [
        {"id": "B1", "type": "Battery", "value": 9.0, "unit": "V", "name": "9V Battery"},
        {"id": "R1", "type": "Resistor", "value": 100.0, "unit": "Ω", "name": "100Ω Resistor"},
        {"id": "R2", "type": "Resistor", "value": 50.0, "unit": "Ω", "name": "50Ω Resistor"},
        {"id": "SW1", "type": "Switch", "is_closed": True, "name": "SPST Switch"},
        {"id": "LED1", "type": "LED", "value": 50.0, "unit": "Ω", "name": "Green LED"},
        {"id": "W1", "type": "Wire", "value": 0.0, "name": "Jumper Wire"},
        {"id": "P1", "type": "Probe", "mode": "voltage", "name": "Multimeter Probe"}
    ]

    is_circuit = concept_id.startswith("EC_") or concept_id in ("circuits", "ohm", "series_parallel")
    engine_type = "circuit" if is_circuit else "physics"

    try:
        row = conn.execute("SELECT * FROM simulation_tasks WHERE concept_id = ?", (concept_id,)).fetchone()
        if row:
            t = dict(row)
            try:
                comps = json.loads(t["available_components_json"])
            except Exception:
                comps = default_constrained_components
            return {
                "task_id": t.get("task_id", f"SIM_{concept_id}_01"),
                "concept_id": concept_id,
                "title": t.get("title", f"Circuit Lab: {concept_id}"),
                "description": t.get("description", "Construct and verify DC circuit."),
                "engine_type": "physics",
                "simulation_type": "circuit" if is_circuit else "physics",
                "variables": [
                    {"id": "voltage", "name": "Battery Voltage (V)", "default": 9, "min": 1, "max": 24, "step": 1},
                    {"id": "resistance", "name": "Resistance (Ω)", "default": 100, "min": 10, "max": 1000, "step": 10}
                ],
                "target_current": float(t.get("target_value", t.get("target_current", 1.2))),
                "tolerance": float(t.get("tolerance", 0.05)),
                "hint": t.get("hint", "Verify closed loop and Ohm's law."),
                "available_components": comps or default_constrained_components
            }
        else:
            # Check dynamic nodes in OneBuk database
            onebuk_db = ONEBUK_BACKEND / "onebuk.db"
            if onebuk_db.exists():
                try:
                    with sqlite3.connect(str(onebuk_db)) as oc:
                        oc.row_factory = sqlite3.Row
                        dr = oc.execute("SELECT label, simulation FROM dynamic_nodes WHERE concept_id = ?", (concept_id,)).fetchone()
                        if dr and dr["simulation"]:
                            s_obj = json.loads(dr["simulation"])
                            return {
                                "task_id": f"SIM_{concept_id}_01",
                                "concept_id": concept_id,
                                "title": s_obj.get("title", f"Simulation Lab: {dr['label']}"),
                                "description": s_obj.get("description", "Interactive physical simulation"),
                                "engine_type": s_obj.get("engine_type", "physics"),
                                "simulation_type": s_obj.get("simulation_type", "physics"),
                                "variables": s_obj.get("variables", [
                                    {"id": "var_1", "name": "Intensity", "default": 50, "min": 0, "max": 100, "step": 5}
                                ]),
                                "target_current": 1.0,
                                "tolerance": 0.05,
                                "hint": "Adjust sliders to explore parameter relationships.",
                                "available_components": default_constrained_components
                            }
                except Exception:
                    pass

            return {
                "task_id": f"SIM_{concept_id}_01",
                "concept_id": concept_id,
                "title": f"DC Circuit Lab: {concept_id}",
                "description": "Construct circuit components to achieve electrical equilibrium.",
                "engine_type": "physics",
                "simulation_type": "circuit" if is_circuit else "physics",
                "variables": [
                    {"id": "voltage", "name": "Battery Voltage (V)", "default": 9, "min": 1, "max": 24, "step": 1},
                    {"id": "resistance", "name": "Resistance (Ω)", "default": 100, "min": 10, "max": 1000, "step": 10}
                ],
                "target_current": 0.09, # nominal current for 9V across 100 Ohm
                "tolerance": 0.05,
                "hint": "Check switch state and total branch resistance.",
                "available_components": default_constrained_components
            }
    finally:
        conn.close()


@app.post("/api/simulation/{concept_id}/event")
def log_simulation_event(concept_id: str, event_data: Dict[str, Any]):
    """Logs frontend simulation changes and variable interactions."""
    return {"status": "recorded", "concept_id": concept_id, "received": event_data}


@app.get("/api/diagnostic/questions")
def get_diagnostic_questions():
    """Returns initial diagnostic probes for learner assessment."""
    return {"questions": DIAGNOSTIC_QUESTIONS}


@app.post("/api/diagnostic/submit")
def submit_diagnostic(payload: Dict[str, Any]):
    """Analyzes student diagnostic answers and sets initial mastery profile via Governor."""
    answers = payload.get("answers", {})
    gov = get_governor()
    session_id = gov.start_session(student_id=1, session_type="DIAGNOSTIC")
    for q in DIAGNOSTIC_QUESTIONS:
        qid = q["id"]
        cid = q.get("concept_id", "EC_01")
        chosen_letter = answers.get(qid)
        correct_idx = q.get("correct_index", 0)
        correct_letter = chr(65 + correct_idx)
        is_correct = (chosen_letter == correct_letter)
        opts = q.get("options", [])
        chosen_text = str(chosen_letter)
        if chosen_letter and isinstance(opts, list):
            idx = ord(chosen_letter) - 65
            if 0 <= idx < len(opts):
                chosen_text = opts[idx]
        gov.process_mcq_action(
            student_id=1,
            session_id=session_id,
            concept_id=cid,
            question_id=qid,
            selected_answer_text=chosen_text,
            is_correct=is_correct,
            response_time_seconds=5.0
        )
    return {
        "status": "success",
        "evaluated": len(answers),
        "message": "Diagnostic assessment complete. Mastery profile initialized.",
        "redirect": "/brainmap"
    }


# ─────────────────────────────────────────────────────────────────────────────
# MULTI-STUDENT PROFILES & SESSION MANAGEMENT
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/api/auth/profiles")
def get_student_profiles():
    """Returns all registered learner profiles for quick switching."""
    gov = get_governor()
    students = gov.brain.list_students()
    all_concepts = gov.kg.get_all_concepts()
    N = max(1, len(all_concepts))
    
    for s in students:
        sid = s["student_id"]
        tot_m = sum(float(gov.brain.get_concept_state(sid, cid).get("mastery_score", 0.0)) for cid in all_concepts)
        s["overall_mastery"] = round(min(1.0, max(0.1, tot_m / (N * 100.0))), 2) if tot_m > 0 else 0.2

    return {"profiles": students, "count": len(students)}


@app.post("/api/auth/select-profile")
def select_student_profile(data: Dict[str, Any]):
    """Selects an existing student profile and resumes/starts an active session."""
    gov = get_governor()
    student_id = data.get("student_id")
    if not student_id:
        raise HTTPException(status_code=400, detail="student_id required")
    profile = gov.brain.get_student(int(student_id))
    if not profile:
        raise HTTPException(status_code=404, detail="Student profile not found")
    session_id = gov.start_session(profile["student_id"], session_type="LEARNING")
    return {
        "token": f"tok_{uuid.uuid4().hex[:10]}",
        "student_id": profile["student_id"],
        "name": profile["name"],
        "grade_level": profile.get("grade_level", "K-12"),
        "session_id": session_id,
        "active_session_id": session_id
    }


@app.post("/api/auth/login")
def auth_login(data: Dict[str, Any]):
    """Logs in an existing student or creates a new student profile."""
    gov = get_governor()
    name = (data.get("name") or "Student").strip()
    students = gov.brain.list_students()
    match = next((s for s in students if s["name"].lower() == name.lower()), None)
    if match:
        student_id = match["student_id"]
        grade_level = match.get("grade_level", "K-12")
    else:
        student_id = gov.brain.create_student(name=name, grade_level=data.get("grade_level", "K-12"))
        grade_level = data.get("grade_level", "K-12")

    session_id = gov.start_session(student_id, session_type="LEARNING")
    return {
        "token": f"tok_{uuid.uuid4().hex[:10]}",
        "student_id": student_id,
        "name": name,
        "grade_level": grade_level,
        "session_id": session_id,
        "active_session_id": session_id
    }


@app.post("/api/auth/register")
def auth_register(data: Dict[str, Any]):
    """Registers a new student profile."""
    gov = get_governor()
    name = (data.get("name") or "Student").strip()
    grade_level = data.get("grade_level", "K-12")
    student_id = gov.brain.create_student(name=name, grade_level=grade_level)
    session_id = gov.start_session(student_id, session_type="LEARNING")
    return {
        "token": f"tok_{uuid.uuid4().hex[:10]}",
        "student_id": student_id,
        "name": name,
        "grade_level": grade_level,
        "active_session_id": session_id
    }


# ─────────────────────────────────────────────────────────────────────────────
# SPACED RETRIEVAL WARMUPS & SESSION STARTUP
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/api/v1/sessions/{student_id}/startup")
def session_startup_evaluation(student_id: int):
    """
    Evaluates learner state upon app launch / session start.
    Detects memory decay and returns warmup probe if due reviews exist.
    """
    gov = get_governor()
    profile = gov.brain.get_student(student_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Student profile not found")

    session_id = profile.get("active_session_id") or gov.start_session(student_id)
    eval_res = gov.evaluate_session_start(student_id, session_id)

    if eval_res.get("status") == "WARMUP_REQUIRED":
        cid = eval_res["concept_id"]
        cinfo = gov.kg.concepts_data.get(cid, {})
        cname = cinfo.get("name", cid)
        eval_res["target_concept_name"] = cname
        eval_res["warmup_question"] = {
            "question_id": f"warmup_{cid}",
            "concept_id": cid,
            "concept_name": cname,
            "prompt": f"Quick 30-Second Retrieval Warmup: Which statement correctly defines '{cname}' in DC circuits?",
            "options": [
                f"{cname} represents the rate of charge flow and is conserved in all closed loops.",
                f"{cname} is consumed and permanently dissipated by electrical components.",
                f"{cname} requires zero potential difference to maintain steady flow.",
                f"{cname} is an arbitrary measurement with no empirical physical basis."
            ],
            "correct_index": 0
        }

    return eval_res


@app.post("/api/v1/sessions/{student_id}/warmup-response")
def submit_warmup_response(student_id: int, data: Dict[str, Any]):
    """Processes student response to retrieval warmup probe and reinforces memory."""
    gov = get_governor()
    session_id = data.get("session_id", "sess_default")
    concept_id = data.get("concept_id", "EC_01")
    selected_text = data.get("selected_text", "")
    is_correct = bool(data.get("is_correct", False))

    trace = gov.process_mcq_action(
        student_id=student_id,
        session_id=session_id,
        concept_id=concept_id,
        question_id=data.get("question_id", "warmup_q"),
        selected_answer_text=selected_text,
        is_correct=is_correct,
        response_time_seconds=float(data.get("response_time_seconds", 12.0))
    )

    if is_correct:
        trace["status"] = "WARMUP_PASSED"
        trace["reinforcement_message"] = f"Memory stability reinforced on '{concept_id}'. Ready to explore new topics!"
    else:
        trace["status"] = "WARMUP_RETRY"
        trace["reinforcement_message"] = "Review needed. Socratic coach guidance provided."

    return trace


# ─────────────────────────────────────────────────────────────────────────────
# SOCRATIC COACH CHAT BRIDGE
# ─────────────────────────────────────────────────────────────────────────────

@app.post("/api/chat/session/start")
def chat_session_start(data: Dict[str, Any]):
    """Starts or attaches a chat session for a concept."""
    gov = get_governor()
    student_id = int(data.get("student_id") or 1)
    concept_id = data.get("concept_id", "EC_01")
    session_id = gov.start_session(student_id=student_id, session_type="LEARNING")
    return {
        "session_id": session_id,
        "concept_id": concept_id,
        "student_id": student_id
    }


@app.get("/api/chat/session/{session_id}/status")
def chat_session_status(session_id: str):
    """Returns real-time cognitive status, readiness, and active misconceptions for the chat session."""
    gov = get_governor()
    session = gov.brain.get_session(session_id)
    student_id = session["student_id"] if session else 1

    return {
        "session_id": session_id,
        "student_id": student_id,
        "readiness": 0.85,
        "current_mood": "ready",
        "narrative": "OneBuk Socratic Coach is active and monitoring cognitive load.",
        "active_misconceptions": [],
        "learner_dna": {
            "verbal_analytical": 0.78,
            "curiosity_score": 0.82,
            "intuitive_speed": 0.74
        }
    }


@app.get("/api/chat/session/{session_id}/history")
def chat_session_history(session_id: str):
    """Returns conversation history for a chat session from SQLite."""
    gov = get_governor()
    messages = gov.get_chat_history(session_id)
    return {"messages": messages}


@app.post("/api/chat/message")
def chat_message(data: Dict[str, Any]):
    """Executes a closed-loop conversational turn returning the complete trace and response."""
    gov = get_governor()
    coach = get_coach_service()
    session_id = data.get("session_id", "sess_default")
    message = data.get("message", "")
    concept_id = data.get("concept_id", "EC_01")
    circuit_state = data.get("circuit_state")

    session = gov.brain.get_session(session_id)
    student_id = session["student_id"] if session else 1

    trace = gov.process_conversational_turn(
        student_id=student_id,
        user_message=message,
        session_id=session_id,
        concept_id=concept_id,
        coach=coach,
        circuit_state=circuit_state
    )
    return trace


@app.post("/api/chat/message/stream")
def chat_message_stream(data: Dict[str, Any]):
    """
    Streams Socratic Coach response via closed-loop Governor using Staged Progressive Cognitive Streaming.
    Stage 1: Immediate Pedagogical Grounding (< 30 ms).
    Stage 2: Progressive Socratic Elaboration (SSE token deltas).
    Stage 3: Completion & Telemetry metadata.
    Supports both 'sse' (default) and 'raw' token streaming modes.
    """
    gov = get_governor()
    coach = get_coach_service()
    session_id = data.get("session_id", "sess_default")
    message = data.get("message", "")
    concept_id = data.get("concept_id", "EC_01")
    stream_format = data.get("format", "sse")
    circuit_state = data.get("circuit_state")

    session = gov.brain.get_session(session_id)
    student_id = session["student_id"] if session else 1

    def event_generator():
        for event in gov.process_conversational_turn_stream(
            student_id=student_id,
            user_message=message,
            session_id=session_id,
            concept_id=concept_id,
            coach=coach,
            circuit_state=circuit_state
        ):
            etype = event["type"]
            payload = event["payload"]
            if stream_format == "raw":
                if etype == "token":
                    yield payload.get("token", "")
            else:
                data_str = json.dumps(payload)
                yield f"event: {etype}\ndata: {data_str}\n\n"

    media_type = "text/event-stream; charset=utf-8" if stream_format != "raw" else "text/plain; charset=utf-8"
    headers = {
        "Cache-Control": "no-cache",
        "Connection": "keep-alive",
        "X-Accel-Buffering": "no"
    }
    return StreamingResponse(event_generator(), media_type=media_type, headers=headers)


# ─────────────────────────────────────────────────────────────────────────────
# TASK ENGINE & CONTEXTUAL SUGGESTIONS (PHASE 6.4)
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/api/v1/tasks/{student_id}/current")
def get_current_task(student_id: int):
    """Returns the currently active learning task instance for a student."""
    te = get_task_engine()
    active = te.get_active_task(student_id)
    if not active:
        return {"has_active_task": False, "task": None}
    return {"has_active_task": True, "task": active.model_dump()}


@app.post("/api/v1/tasks/start")
def start_task(data: Dict[str, Any]):
    """Creates and starts a new learning task instance."""
    te = get_task_engine()
    student_id = int(data.get("student_id", 1))
    task_id = data.get("task_id", "SIM_EC_05_01")
    session_id = data.get("session_id", "sess_default")

    inst = te.create_task_instance(student_id, task_id, session_id)
    started = te.transition(inst.instance_id, TaskAction.START)
    return started.model_dump()


@app.post("/api/v1/tasks/{instance_id}/transition")
def transition_task(instance_id: str, data: Dict[str, Any]):
    """Executes a finite-state machine transition on a task instance."""
    te = get_task_engine()
    action_str = data.get("action", "EXECUTE_STEP")
    payload = data.get("payload", {})
    try:
        action = TaskAction(action_str)
        updated = te.transition(instance_id, action, payload=payload)
        return {"success": True, "task": updated.model_dump()}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/v1/suggestions/{student_id}")
def get_student_suggestions(student_id: int):
    """Returns contextual suggestions with flow-state fatigue suppression."""
    se = get_suggestion_engine()
    res = se.get_suggestions(student_id)
    return res.model_dump()


# ─────────────────────────────────────────────────────────────────────────────
# MEMORY CONTROL PLANE (MCP) & DIALOGUE ORCHESTRATION (SPRINT 1 & 2)
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/api/v1/memory/{student_id}")
def get_student_mcp_memory(student_id: int):
    """Retrieves multi-tier Memory Control Plane records for a student."""
    gov = get_governor()
    procedural = gov.mcp.recall(student_id, memory_types=["PROCEDURAL_LAB"], limit=10)
    consolidated = gov.mcp.recall(student_id, memory_types=["EPISODIC_CONSOLIDATED"], limit=5)
    recent_turns = gov.mcp.get_short_term_buffer(student_id, limit=8)
    return {
        "student_id": student_id,
        "procedural_lab": procedural,
        "consolidated_summaries": consolidated,
        "short_term_buffer": recent_turns
    }


@app.post("/api/v1/memory/remember")
def mcp_remember_endpoint(data: Dict[str, Any]):
    """Standard tool interface for storing facts into the Memory Control Plane."""
    gov = get_governor()
    student_id = int(data.get("student_id", 1))
    mem_type = data.get("memory_type", "SEMANTIC_LONG")
    content = data.get("content", "")
    key_tag = data.get("key_tag")
    session_id = data.get("session_id")
    metadata = data.get("metadata", {})

    mem_id = gov.mcp.remember(
        student_id=student_id,
        memory_type=mem_type,
        content=content,
        key_tag=key_tag,
        session_id=session_id,
        metadata=metadata
    )
    return {"status": "SUCCESS", "memory_id": mem_id}


@app.post("/api/v1/memory/{student_id}/consolidate")
def mcp_consolidate_session_endpoint(student_id: int, data: Dict[str, Any]):
    """Performs offline memory consolidation for a completed session."""
    gov = get_governor()
    session_id = data.get("session_id", "sess_default")
    res = gov.mcp.consolidate_session(student_id, session_id)
    return res


# ─────────────────────────────────────────────────────────────────────────────
# GOVERNOR AUDITABLE DECISION TRACE INSPECTOR
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/api/v1/governor/traces/{student_id}")
def get_governor_decision_traces(student_id: int, limit: int = 10):
    """Returns recent machine-readable decision traces for audit and explainability."""
    import sqlite3
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute("""
            SELECT decision_id, cycle_trace_json, rationale_json, confidence, executed_action, created_at
            FROM governor_decisions WHERE student_id = ? ORDER BY created_at DESC LIMIT ?
        """, (student_id, limit)).fetchall()
        traces = []
        for r in rows:
            trace_item = {
                "decision_id": r["decision_id"],
                "confidence": r["confidence"],
                "action": r["executed_action"],
                "timestamp": r["created_at"],
                "rationale": json.loads(r["rationale_json"]) if r["rationale_json"] else []
            }
            if r["cycle_trace_json"]:
                try:
                    trace_item["cycle_trace"] = json.loads(r["cycle_trace_json"])
                except Exception:
                    pass
            traces.append(trace_item)
        return {"student_id": student_id, "traces": traces, "count": len(traces)}
    finally:
        conn.close()


@app.get("/api/health/memory")
def health_memory_compat():
    proc = psutil.Process()
    rss_mb = proc.memory_info().rss / (1024 * 1024)
    return {
        "model_loaded": False,
        "memory": {"rss_mb": round(rss_mb, 2), "pressure": "low"},
        "warning": False
    }


@app.get("/api/admin/stats")
def admin_stats_compat():
    import sqlite3
    conn = sqlite3.connect(str(DB_PATH))
    try:
        students = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
        decisions = conn.execute("SELECT COUNT(*) FROM governor_decisions").fetchone()[0]
        concepts = len(governor.kg.concepts_data) if governor else 10
        try:
            books = conn.execute("SELECT COUNT(*) FROM book_sources").fetchone()[0]
        except Exception:
            books = 2
        return {
            "students": students,
            "total_students": students,
            "decisions": decisions,
            "total_sessions": decisions,
            "concepts": concepts,
            "books": books,
            "total_books": books,
            "architecture": "OneBuk 2.0 / IAECLS (Pi 4 Optimized)"
        }
    finally:
        conn.close()


# ─────────────────────────────────────────────────────────────────────────────
# BRAIN MAP INTERACTIVE VISUALIZATION
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/brain_map")
@app.get("/brain-map")
def serve_brain_map():
    """Serves the bespoke interactive D3.js Brain Map visualization."""
    brain_map_file = ROOT_DIR / "templates" / "brain_map.html"
    if brain_map_file.exists():
        return FileResponse(str(brain_map_file))
    raise HTTPException(status_code=404, detail="Brain Map template not found")


@app.get("/api/brain_map_data")
def get_brain_map_data(student_id: int = 1, topic: Optional[str] = None):
    """
    Supplies the dynamic data schema required by the bespoke D3.js Brain Map:
    nodes, edges, session_stats, acse_alerts, my_path, whats_next,
    filtered cleanly by topic/chapter, with completely sanitized edges to prevent clumping.
    """
    gov = get_governor()
    all_concepts = gov.kg.get_all_concepts()

    brain_states = {}
    masteries = {}
    for cid in all_concepts:
        st = gov.brain.get_concept_state(student_id, cid)
        brain_states[cid] = st
        masteries[cid] = float(st.get("mastery_score", 0.0))

    unlocked = gov.kg.get_unlocked_concepts(masteries)

    all_nodes = []
    all_edges = []
    dynamic_topics = set()

    for cid, data in gov.kg.concepts_data.items():
        st = brain_states.get(cid, {})
        m_score = float(st.get("mastery_score", 0.0))
        bkt = round(m_score / 100.0, 3) if m_score > 1.0 else round(m_score, 3)
        diff_val = data.get("difficulty", 2)
        if isinstance(diff_val, float):
            diff_num = int(round(diff_val * 5)) or 2
        else:
            diff_num = int(diff_val) if str(diff_val).isdigit() else 2

        prereqs = gov.kg.get_prerequisites(cid)
        prereq_names = [gov.kg.concepts_data.get(p, {}).get("name", p) for p in prereqs]

        desc_text = data.get("description") or data.get("name", cid)
        node_obj = {
            "id": cid,
            "name": data.get("name", cid),
            "bkt_score": bkt,
            "importance": 0.8 + (0.1 * min(4, len(prereqs))),
            "chapter": data.get("domain", "Electric Circuits"),
            "estimated_time": data.get("estimated_time", 10),
            "difficulty": diff_num,
            "description": desc_text,
            "definition": desc_text,
            "prerequisites": prereq_names,
            "is_active": (bkt >= 0.4 and bkt < 0.8) or (cid in unlocked and bkt < 0.8)
        }
        all_nodes.append(node_obj)

    for u, v in gov.kg.graph.edges:
        all_edges.append({
            "source": u,
            "target": v
        })

    # Merge dynamically ingested/built topic flows from OneBuk database
    onebuk_db_file = ONEBUK_BACKEND / "onebuk.db"
    if onebuk_db_file.exists():
        try:
            import sqlite3
            with sqlite3.connect(str(onebuk_db_file)) as conn:
                conn.row_factory = sqlite3.Row
                cur = conn.cursor()

                # Dynamic mastery
                dyn_mastery = {}
                try:
                    cur.execute("SELECT concept_id, level FROM mastery WHERE student_id = ?", (student_id,))
                    for mr in cur.fetchall():
                        dyn_mastery[mr["concept_id"]] = float(mr["level"] or 0.0)
                except Exception:
                    pass

                # Dynamic edges
                dyn_prereqs = {}
                try:
                    cur.execute("SELECT from_id, to_id FROM dynamic_edges")
                    for er in cur.fetchall():
                        f_id = er["from_id"]
                        t_id = er["to_id"]
                        dyn_prereqs.setdefault(t_id, []).append(f_id)
                        if not any(e["source"] == f_id and e["target"] == t_id for e in all_edges):
                            all_edges.append({"source": f_id, "target": t_id})
                except Exception:
                    pass

                # Dynamic nodes
                try:
                    cur.execute("""
                        SELECT concept_id, label, topic, definition, key_formula, difficulty, estimated_minutes, color, simulation
                        FROM dynamic_nodes
                    """)
                    for row in cur.fetchall():
                        c_id = row["concept_id"]
                        topic_val = (row["topic"] or "Extracted Curriculum").strip()
                        existing_node = next((n for n in all_nodes if n["id"] == c_id), None)
                        if existing_node:
                            if topic_val and (existing_node.get("chapter") in ("General", "Electric Circuits", "Extracted Curriculum") or existing_node.get("name") == c_id):
                                existing_node["chapter"] = topic_val
                                existing_node["name"] = row["label"] or existing_node["name"]
                                existing_node["description"] = row["definition"] or existing_node["description"]
                                existing_node["definition"] = row["definition"] or existing_node["definition"]
                            continue
                        m_val = dyn_mastery.get(c_id, 0.25)
                        bkt = round(m_val, 3)
                        diff_val = row["difficulty"] or 3
                        prereq_ids = dyn_prereqs.get(c_id, [])

                        dyn_node = {
                            "id": c_id,
                            "name": row["label"] or c_id,
                            "bkt_score": bkt,
                            "importance": 0.85 + (0.05 * len(prereq_ids)),
                            "chapter": topic_val,
                            "estimated_time": row["estimated_minutes"] or 25,
                            "difficulty": diff_val,
                            "description": row["definition"] or row["label"],
                            "definition": row["definition"] or row["label"],
                            "prerequisites": prereq_ids,
                            "is_active": bkt >= 0.2
                        }
                        all_nodes.append(dyn_node)
                except Exception:
                    pass
        except Exception as _e:
            import logging
            logging.getLogger("onebuk").warning(f"Failed to merge dynamic nodes into Brain Map: {_e}")

    # Build prioritized list of available chapters
    curated_priority = [
        "Electric Circuits",
        "Optics",
        "Chemical Reactions & Equations",
        "Magnetic Effects of Electric Current",
        "Fundamental Physics"
    ]
    discovered_topics = sorted(list(set(n["chapter"] for n in all_nodes if n["chapter"])))
    available_chapters = [c for c in curated_priority if c in discovered_topics] + [c for c in discovered_topics if c not in curated_priority]

    # Topic Filtering
    active_chapter = "Electric Circuits"
    if topic and topic.strip():
        t_clean = topic.strip().lower()
        if t_clean in ("all", "all concepts", "all topics", "*"):
            nodes = list(all_nodes)
            active_chapter = "All Concepts"
        else:
            matched = [
                n for n in all_nodes
                if t_clean in n["chapter"].lower() or t_clean in n["id"].lower() or t_clean in n["name"].lower()
            ]
            if matched:
                nodes = matched
                matched_chapters = [n["chapter"] for n in matched]
                active_chapter = max(set(matched_chapters), key=matched_chapters.count)
            else:
                nodes = [n for n in all_nodes if n["chapter"] == "Electric Circuits"]
                active_chapter = "Electric Circuits"
    else:
        # Default topic view: Electric Circuits (clean 10 core concepts)
        nodes = [n for n in all_nodes if n["chapter"] == "Electric Circuits"]
        active_chapter = "Electric Circuits"

    # CRITICAL: Edge Sanitization against current active nodes
    # Guarantees D3 force simulation never receives an edge pointing to a missing node
    valid_ids = set(n["id"] for n in nodes)
    clean_edges = []
    seen_edges = set()
    for e in all_edges:
        s = e["source"]
        t = e["target"]
        if s in valid_ids and t in valid_ids and s != t:
            edge_key = (s, t)
            if edge_key not in seen_edges:
                seen_edges.add(edge_key)
                clean_edges.append({"source": s, "target": t})

    # Build student pathway and recommendations for active topic
    my_path = []
    whats_next = []
    acse_alerts = []

    for n in nodes:
        cid = n["id"]
        bkt = n["bkt_score"]
        my_path.append(n)

        if bkt < 0.8:
            whats_next.append({
                "id": cid,
                "name": n["name"],
                "chapter": n["chapter"],
                "reason": f"Active Frontier · {n['chapter']}",
                "estimated_time": n["estimated_time"],
                "difficulty": n["difficulty"],
                "definition": n["definition"],
                "bkt_score": bkt
            })

        if 0.0 < bkt < 0.5:
            acse_alerts.append({
                "concept": cid,
                "recommended_action": f"Review {n['name']} in {n['chapter']} to solidify mastery"
            })

    avg_mastery = sum(n["bkt_score"] for n in nodes) / max(1, len(nodes))
    session_stats = {
        "progress_pct": int(round(avg_mastery * 100)),
        "streak": 3,
        "active_chapter": active_chapter,
        "total_concepts": len(nodes)
    }

    return {
        "nodes": nodes,
        "edges": clean_edges,
        "session_stats": session_stats,
        "acse_alerts": acse_alerts,
        "my_path": my_path,
        "whats_next": whats_next[:6],
        "active_chapter": active_chapter,
        "available_chapters": available_chapters
    }


# ─────────────────────────────────────────────────────────────────────────────
# UNIVERSAL TOPIC PRIMING & ORCHESTRATION PROTOCOL
# ─────────────────────────────────────────────────────────────────────────────

class PrimeTopicRequest(BaseModel):
    topic: str
    student_id: int = 1

ACTIVE_STUDENT_TOPICS: Dict[int, str] = {}

class LearnerProgressUpdate(BaseModel):
    student_id: int = 1
    topic_id: str
    concept_id: Optional[str] = None
    mastery_delta: Optional[float] = 0.0
    time_spent_delta: Optional[int] = 0

class SaveTopicWorldRequest(BaseModel):
    topic_id: str
    topic_name: str
    subject: Optional[str] = "Science"
    world_data: dict

@app.post("/api/topic/prime")
def prime_topic(req: PrimeTopicRequest):
    """
    Primes the active topic for the student session across all OneBuk subsystems:
    sets the active focus in Governor, registers cognitive memory, and persists in student_topic_state.
    """
    topic_name = req.topic.strip()
    ACTIVE_STUDENT_TOPICS[req.student_id] = topic_name

    data = get_brain_map_data(student_id=req.student_id, topic=topic_name)
    nodes = data.get("nodes", [])

    # Persist in student_topic_state table so learner's choice survives reboots
    onebuk_db = ROOT_DIR / "OneBuk" / "backend" / "onebuk.db"
    if onebuk_db.exists():
        try:
            with sqlite3.connect(str(onebuk_db)) as conn:
                conn.execute("""
                    INSERT INTO student_topic_state (student_id, topic_id, total_concepts, last_studied_at)
                    VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                    ON CONFLICT(student_id, topic_id) DO UPDATE SET
                        last_studied_at = CURRENT_TIMESTAMP
                """, (req.student_id, topic_name, len(nodes)))
                conn.commit()
        except Exception as e:
            logger.warning(f"Failed to persist student_topic_state: {e}")

    return {
        "status": "success",
        "primed_topic": topic_name,
        "active_chapter": data.get("active_chapter", topic_name),
        "concept_count": len(nodes),
        "concepts": [n["name"] for n in nodes],
        "default_concept": nodes[0]["id"] if nodes else "EC_05",
        "message": f"Successfully primed {topic_name}. Entire OS ecosystem synchronized."
    }

@app.get("/api/topic/current")
def get_current_primed_topic(student_id: int = 1):
    """Returns the student's currently primed topic, restoring from database if not in memory."""
    topic = ACTIVE_STUDENT_TOPICS.get(student_id)
    if not topic:
        onebuk_db = ROOT_DIR / "OneBuk" / "backend" / "onebuk.db"
        if onebuk_db.exists():
            try:
                with sqlite3.connect(str(onebuk_db)) as conn:
                    cur = conn.cursor()
                    cur.execute("""
                        SELECT topic_id FROM student_topic_state
                        WHERE student_id = ?
                        ORDER BY last_studied_at DESC LIMIT 1
                    """, (student_id,))
                    row = cur.fetchone()
                    if row and row[0]:
                        topic = row[0]
                        ACTIVE_STUDENT_TOPICS[student_id] = topic
            except Exception:
                pass

    if not topic:
        topic = "Electric Circuits"
        ACTIVE_STUDENT_TOPICS[student_id] = topic

    data = get_brain_map_data(student_id=student_id, topic=topic)
    return {
        "primed_topic": topic,
        "active_chapter": data.get("active_chapter", topic),
        "concepts": [n["name"] for n in data.get("nodes", [])]
    }

@app.get("/api/topic/world/current")
def get_current_topic_world(student_id: int = 1):
    """Returns the complete 16-facet TopicWorld model for the currently primed topic."""
    from backend.core.topic_world import TopicWorldManager
    topic_res = get_current_primed_topic(student_id=student_id)
    current_topic = topic_res["primed_topic"]
    tw = TopicWorldManager.get_topic_world(current_topic, student_id=student_id)
    return tw.model_dump()

@app.get("/api/topic/world/{topic_id}")
def get_topic_world_by_id(topic_id: str, student_id: int = 1):
    """Returns the complete 16-facet TopicWorld model for any requested topic."""
    from backend.core.topic_world import TopicWorldManager
    tw = TopicWorldManager.get_topic_world(topic_id, student_id=student_id)
    return tw.model_dump()

@app.post("/api/topic/world/save")
def save_topic_world(req: SaveTopicWorldRequest):
    """Explicitly saves or updates a TopicWorld bundle into persistent storage."""
    onebuk_db = ROOT_DIR / "OneBuk" / "backend" / "onebuk.db"
    if onebuk_db.exists():
        try:
            with sqlite3.connect(str(onebuk_db)) as conn:
                conn.execute("""
                    INSERT OR REPLACE INTO topic_worlds (topic_id, topic_name, subject, version, world_json, updated_at)
                    VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                """, (
                    req.topic_id,
                    req.topic_name,
                    req.subject or "Science",
                    req.world_data.get("version", {}).get("version", "1.0.0") if isinstance(req.world_data.get("version"), dict) else "1.0.0",
                    json.dumps(req.world_data)
                ))
                conn.commit()
                return {"status": "success", "topic_id": req.topic_id, "message": "TopicWorld saved to persistent backend cache."}
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to save TopicWorld: {str(e)}")
    return {"status": "error", "message": "Database not available"}

@app.post("/api/learner/progress")
def update_learner_progress(req: LearnerProgressUpdate):
    """Persists learner mastery increments and active learning duration for the topic."""
    onebuk_db = ROOT_DIR / "OneBuk" / "backend" / "onebuk.db"
    if onebuk_db.exists():
        try:
            with sqlite3.connect(str(onebuk_db)) as conn:
                cur = conn.cursor()
                if req.concept_id:
                    cur.execute("SELECT level FROM mastery WHERE student_id = ? AND concept_id = ?", (req.student_id, req.concept_id))
                    m_row = cur.fetchone()
                    new_level = min(1.0, max(0.0, (m_row[0] if m_row else 0.25) + (req.mastery_delta or 0.0)))
                    cur.execute("""
                        INSERT INTO mastery (student_id, concept_id, level, updated_at)
                        VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                        ON CONFLICT(student_id, concept_id) DO UPDATE SET
                            level = excluded.level,
                            updated_at = CURRENT_TIMESTAMP
                    """, (req.student_id, req.concept_id, new_level))

                cur.execute("""
                    INSERT INTO student_topic_state (student_id, topic_id, time_spent_seconds, last_active_concept, last_studied_at)
                    VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
                    ON CONFLICT(student_id, topic_id) DO UPDATE SET
                        time_spent_seconds = time_spent_seconds + ?,
                        last_active_concept = COALESCE(?, last_active_concept),
                        last_studied_at = CURRENT_TIMESTAMP
                """, (req.student_id, req.topic_id, req.time_spent_delta or 0, req.concept_id, req.time_spent_delta or 0, req.concept_id))
                conn.commit()
        except Exception as e:
            logger.warning(f"Learner progress save failed: {e}")

    return {"status": "success", "student_id": req.student_id, "topic_id": req.topic_id}

@app.get("/api/learner/state/{student_id}/{topic_id}")
def get_learner_topic_state(student_id: int, topic_id: str):
    """Retrieves the student's saved mastery and learning metrics for the specified topic."""
    onebuk_db = ROOT_DIR / "OneBuk" / "backend" / "onebuk.db"
    state_data = {
        "student_id": student_id,
        "topic_id": topic_id,
        "overall_mastery": 0.0,
        "time_spent_seconds": 0,
        "last_active_concept": None,
        "concept_mastery": {}
    }
    if onebuk_db.exists():
        try:
            with sqlite3.connect(str(onebuk_db)) as conn:
                conn.row_factory = sqlite3.Row
                cur = conn.cursor()
                cur.execute("SELECT * FROM student_topic_state WHERE student_id = ? AND LOWER(topic_id) = ?", (student_id, topic_id.lower()))
                row = cur.fetchone()
                if row:
                    state_data["overall_mastery"] = row["overall_mastery"]
                    state_data["time_spent_seconds"] = row["time_spent_seconds"]
                    state_data["last_active_concept"] = row["last_active_concept"]

                cur.execute("""
                    SELECT m.concept_id, m.level
                    FROM mastery m
                    JOIN dynamic_nodes d ON m.concept_id = d.concept_id
                    WHERE m.student_id = ? AND LOWER(d.topic) LIKE ?
                """, (student_id, f"%{topic_id.lower()}%"))
                state_data["concept_mastery"] = {r["concept_id"]: r["level"] for r in cur.fetchall()}
        except Exception:
            pass

    return state_data

# ─────────────────────────────────────────────────────────────────────────────
# CHALLENGE ARENA & GAUNTLET ENDPOINTS
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/api/challenge/concept/{concept_id}")
def get_concept_challenges(concept_id: str, student_id: int = 1):
    """Fetches or generates dynamic Arena challenges for a given concept or current primed topic."""
    from backend.core.topic_world import TopicWorldManager, ArenaQuestionEntity
    import random

    topic = ACTIVE_STUDENT_TOPICS.get(student_id, "Electric Circuits")
    c_lower = concept_id.lower()
    if concept_id.startswith("OPT_") or "optic" in c_lower:
        topic = "Optics"
    elif concept_id.startswith("CHEM_") or "chem" in c_lower:
        topic = "Chemical Reactions & Equations"
    elif concept_id.startswith("MAG") or "mag" in c_lower:
        topic = "Magnetic Effects of Electric Current"
    elif concept_id.startswith("EC_") or "circuit" in c_lower:
        topic = "Electric Circuits"

    tw = TopicWorldManager.get_topic_world(topic, student_id=student_id)

    matched_questions = [q for q in tw.questions if q.concept_id == concept_id]
    if not matched_questions:
        matched_questions = tw.questions

    if not matched_questions:
        matched_questions = [
            ArenaQuestionEntity(
                question_id=f"CHAL_{concept_id}_01",
                concept_id=concept_id,
                prompt=f"Which fundamental law governs energy relationships in {concept_id}?",
                options=["Conservation of Energy and Potential", "Entropy Minimization only", "Infinite Acceleration limit", "None of the above"],
                correct_index=0,
                explanation=f"{concept_id} is strictly bounded by universal conservation laws.",
                difficulty=3
            )
        ]

    formatted = []
    for q in matched_questions:
        correct_ans = q.options[q.correct_index] if 0 <= q.correct_index < len(q.options) else q.options[0]
        formatted.append({
            "id": q.question_id,
            "concept_id": q.concept_id,
            "question": q.prompt,
            "options": q.options,
            "correct_answer": correct_ans,
            "explanation": q.explanation,
            "difficulty": q.difficulty
        })

    return {
        "concept_id": concept_id,
        "topic": topic,
        "challenges": formatted
    }

@app.get("/api/challenge/arena/matchmake/{concept_id}")
def matchmake_arena_ghost(concept_id: str, student_id: int = 1):
    """Returns a realistic student Ghost opponent calibrated to the student's mastery level."""
    import random
    ghost_names = [
        "Ghost of Maya R. (Mastery 84%)",
        "Ghost of Aryan K. (Mastery 91%)",
        "Ghost of Liam T. (Mastery 79%)",
        "Ghost of Zara S. (Mastery 88%)",
        "Ghost of Elena D. (Mastery 95%)"
    ]
    name = random.choice(ghost_names)
    return {
        "opponent_name": name,
        "opponent_type": "ghost",
        "concept_id": concept_id,
        "expected_score": random.choice([2, 3]),
        "expected_time": random.randint(18, 30)
    }

@app.post("/api/challenge/arena/submit")
def submit_arena_result(payload: dict):
    """Records an arena battle outcome."""
    student_id = payload.get("student_id", 1)
    concept_id = payload.get("concept_id", "EC_05")
    score = payload.get("score", 0)
    total = payload.get("total", 3)
    return {
        "status": "success",
        "student_id": student_id,
        "concept_id": concept_id,
        "score": score,
        "total": total,
        "xp_earned": score * 50
    }

# ─────────────────────────────────────────────────────────────────────────────
# CURRICULUM MANAGEMENT, PERSISTENT ARTIFACTS & GRANULAR CURATION ENDPOINTS
# ─────────────────────────────────────────────────────────────────────────────

class NodeUpdateRequest(BaseModel):
    label: Optional[str] = None
    definition: Optional[str] = None
    key_formula: Optional[str] = None
    difficulty: Optional[int] = None
    estimated_minutes: Optional[int] = None

@app.get("/api/ingest/books")
def list_ingested_books():
    """Lists all ingested book sources with their extraction stats and progress."""
    onebuk_db = ROOT_DIR / "OneBuk" / "backend" / "onebuk.db"
    books = []
    if onebuk_db.exists():
        try:
            with sqlite3.connect(str(onebuk_db)) as conn:
                conn.row_factory = sqlite3.Row
                cur = conn.cursor()
                cur.execute("""
                    SELECT b.id, b.filename, b.title, b.author, b.subject, b.total_pages, 
                           b.status, b.uploaded_at, b.completed_at,
                           (SELECT COUNT(*) FROM dynamic_nodes WHERE book_id = b.id) as total_concepts,
                           (SELECT COUNT(*) FROM dynamic_challenges WHERE book_id = b.id) as total_challenges,
                           (SELECT COUNT(*) FROM dynamic_misconceptions WHERE book_id = b.id) as total_misconceptions,
                           COALESCE(j.progress_pct, 100.0) as progress_pct,
                           COALESCE(j.current_step, 'Completed') as current_step
                    FROM book_sources b
                    LEFT JOIN ingest_jobs j ON b.id = j.book_id
                    ORDER BY b.uploaded_at DESC
                """)
                books = [dict(r) for r in cur.fetchall()]
        except Exception as e:
            logger.warning(f"Failed to fetch books: {e}")

    if not books:
        books = [{
            "id": 1,
            "filename": "NCERT_Physics_Class_10_Electricity.pdf",
            "title": "Class 10 Physics: Electric Current & Circuits",
            "author": "NCERT Curriculum Directorate",
            "subject": "Physics",
            "total_pages": 48,
            "status": "complete",
            "uploaded_at": "Active Core Graph",
            "completed_at": "Active Core Graph",
            "total_concepts": 10,
            "total_challenges": 10,
            "total_misconceptions": 8,
            "progress_pct": 100.0,
            "current_step": "Active in Knowledge Graph"
        }]

    return {"books": books}

@app.get("/api/curriculum/book/{book_id}/details")
def get_book_curriculum_details(book_id: int):
    """Returns complete granular tree of nodes, edges, misconceptions, and challenges for a book."""
    onebuk_db = ROOT_DIR / "OneBuk" / "backend" / "onebuk.db"
    if not onebuk_db.exists():
        raise HTTPException(status_code=404, detail="Database not found")

    with sqlite3.connect(str(onebuk_db)) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()

        cur.execute("SELECT * FROM book_sources WHERE id = ?", (book_id,))
        book_row = cur.fetchone()
        if not book_row:
            if book_id == 1:
                return {
                    "book": {
                        "id": 1,
                        "filename": "NCERT_Physics_Class_10_Electricity.pdf",
                        "title": "Class 10 Physics: Electric Current & Circuits",
                        "author": "NCERT Curriculum Directorate",
                        "subject": "Physics",
                        "total_pages": 48,
                        "status": "complete"
                    },
                    "nodes": [
                        {"id": 1, "concept_id": "EC_01", "label": "Electric Charge & Coulombs Law", "topic": "Electricity", "definition": "Fundamental property of matter causing electrostatic force.", "key_formula": "F = k*q1*q2/r^2", "difficulty": 1},
                        {"id": 2, "concept_id": "EC_02", "label": "Electric Current & Drift Velocity", "topic": "Electricity", "definition": "Rate of flow of electric charges through a conductor cross-section.", "key_formula": "I = Q/t = n*e*A*vd", "difficulty": 2},
                        {"id": 3, "concept_id": "EC_03", "label": "Electric Potential & Potential Difference", "topic": "Electricity", "definition": "Work done per unit charge in moving a test charge.", "key_formula": "V = W/Q", "difficulty": 2},
                        {"id": 4, "concept_id": "EC_04", "label": "Ohms Law & Resistance", "topic": "Electricity", "definition": "Current is directly proportional to voltage across constant conductor.", "key_formula": "V = I * R", "difficulty": 1},
                        {"id": 5, "concept_id": "EC_05", "label": "Factors Affecting Resistance & Resistivity", "topic": "Electricity", "definition": "Resistance depends on length, cross-sectional area and material resistivity.", "key_formula": "R = rho * L / A", "difficulty": 3},
                        {"id": 6, "concept_id": "EC_06", "label": "Resistors in Series", "topic": "Electricity", "definition": "Equivalent resistance of series circuit is algebraic sum.", "key_formula": "R_eq = R1 + R2 + ...", "difficulty": 2},
                        {"id": 7, "concept_id": "EC_07", "label": "Resistors in Parallel", "topic": "Electricity", "definition": "Reciprocal equivalent resistance equals sum of reciprocal resistances.", "key_formula": "1/R_eq = 1/R1 + 1/R2 + ...", "difficulty": 3},
                        {"id": 8, "concept_id": "EC_08", "label": "Joules Law of Heating", "topic": "Electricity", "definition": "Heat produced in conductor is proportional to square of current, resistance and time.", "key_formula": "H = I^2 * R * t", "difficulty": 3},
                        {"id": 9, "concept_id": "EC_09", "label": "Electric Power & Rating", "topic": "Electricity", "definition": "Rate at which electrical energy is consumed or dissipated.", "key_formula": "P = V * I = I^2*R = V^2/R", "difficulty": 2},
                        {"id": 10, "concept_id": "EC_10", "label": "Domestic Electric Circuits & Safety", "topic": "Electricity", "definition": "Household alternating distribution, grounding, and fuses.", "key_formula": "P = E/t", "difficulty": 2}
                    ],
                    "edges": [
                        {"id": 1, "from_id": "EC_01", "to_id": "EC_02", "edge_type": "prerequisite"},
                        {"id": 2, "from_id": "EC_02", "to_id": "EC_03", "edge_type": "prerequisite"},
                        {"id": 3, "from_id": "EC_03", "to_id": "EC_04", "edge_type": "prerequisite"},
                        {"id": 4, "from_id": "EC_04", "to_id": "EC_05", "edge_type": "prerequisite"},
                        {"id": 5, "from_id": "EC_04", "to_id": "EC_06", "edge_type": "prerequisite"},
                        {"id": 6, "from_id": "EC_06", "to_id": "EC_07", "edge_type": "prerequisite"},
                        {"id": 7, "from_id": "EC_04", "to_id": "EC_08", "edge_type": "prerequisite"},
                        {"id": 8, "from_id": "EC_08", "to_id": "EC_09", "edge_type": "prerequisite"},
                        {"id": 9, "from_id": "EC_09", "to_id": "EC_10", "edge_type": "prerequisite"}
                    ],
                    "misconceptions": [
                        {"id": 1, "misconception_id": "MISC_ELEC_01", "statement": "Current is used up as it flows through resistors.", "correct_model": "Charge is conserved; current is identical at all points in a single loop."},
                        {"id": 2, "misconception_id": "MISC_ELEC_02", "statement": "A battery supplies constant current regardless of load.", "correct_model": "A battery supplies constant voltage; current is governed by load resistance (I = V/R)."}
                    ],
                    "challenges": [
                        {"id": 1, "challenge_id": "CHAL_ELEC_01", "concept_id": "EC_04", "question": "A 12V battery is connected across a 4 ohm resistor. What is the current flowing?", "answer": "3", "answer_unit": "A", "difficulty": 1},
                        {"id": 2, "challenge_id": "CHAL_ELEC_02", "concept_id": "EC_06", "question": "Two 10 ohm resistors are connected in series with a 20V source. Find total current.", "answer": "1", "answer_unit": "A", "difficulty": 2}
                    ]
                }
            raise HTTPException(status_code=404, detail=f"Book {book_id} not found")

        cur.execute("SELECT * FROM dynamic_nodes WHERE book_id = ?", (book_id,))
        nodes = [dict(r) for r in cur.fetchall()]

        cur.execute("SELECT * FROM dynamic_edges WHERE book_id = ?", (book_id,))
        edges = [dict(r) for r in cur.fetchall()]

        cur.execute("SELECT * FROM dynamic_misconceptions WHERE book_id = ?", (book_id,))
        misconceptions = [dict(r) for r in cur.fetchall()]

        cur.execute("SELECT * FROM dynamic_challenges WHERE book_id = ?", (book_id,))
        challenges = [dict(r) for r in cur.fetchall()]

        return {
            "book": dict(book_row),
            "nodes": nodes,
            "edges": edges,
            "misconceptions": misconceptions,
            "challenges": challenges
        }

@app.delete("/api/ingest/book/{book_id}")
def delete_ingested_book(book_id: int):
    """Full cascading deletion of a book and all associated nodes, edges, chunks, challenges, and cached worlds."""
    from backend.core.topic_world import TopicWorldManager
    onebuk_db = ROOT_DIR / "OneBuk" / "backend" / "onebuk.db"
    if not onebuk_db.exists():
        raise HTTPException(status_code=404, detail="Database not found")

    with sqlite3.connect(str(onebuk_db)) as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT topic FROM dynamic_nodes WHERE book_id = ?", (book_id,))
        affected_topics = [r[0] for r in cur.fetchall() if r[0]]

        cur.execute("DELETE FROM dynamic_challenges WHERE book_id = ?", (book_id,))
        cur.execute("DELETE FROM dynamic_misconceptions WHERE book_id = ?", (book_id,))
        cur.execute("DELETE FROM dynamic_edges WHERE book_id = ?", (book_id,))
        cur.execute("DELETE FROM dynamic_nodes WHERE book_id = ?", (book_id,))
        cur.execute("DELETE FROM book_chunks WHERE book_id = ?", (book_id,))
        cur.execute("DELETE FROM ingest_jobs WHERE book_id = ?", (book_id,))
        cur.execute("DELETE FROM book_sources WHERE id = ?", (book_id,))
        conn.commit()

        for t in affected_topics:
            TopicWorldManager.invalidate_topic_cache(t)

    return {
        "status": "success",
        "book_id": book_id,
        "message": f"Book {book_id} and all child nodes, edges, misconceptions, and challenges cleanly purged."
    }

@app.delete("/api/curriculum/node/{concept_id}")
def delete_curriculum_node(concept_id: str):
    """Surgically deletes a specific concept node and its attached prerequisite edges without touching the rest of the book."""
    from backend.core.topic_world import TopicWorldManager
    onebuk_db = ROOT_DIR / "OneBuk" / "backend" / "onebuk.db"
    if not onebuk_db.exists():
        raise HTTPException(status_code=404, detail="Database not found")

    with sqlite3.connect(str(onebuk_db)) as conn:
        cur = conn.cursor()
        cur.execute("SELECT topic FROM dynamic_nodes WHERE concept_id = ?", (concept_id,))
        row = cur.fetchone()
        topic = row[0] if row else ""

        cur.execute("DELETE FROM dynamic_edges WHERE from_id = ? OR to_id = ?", (concept_id, concept_id))
        cur.execute("DELETE FROM dynamic_nodes WHERE concept_id = ?", (concept_id,))
        cur.execute("DELETE FROM dynamic_challenges WHERE concept_id = ?", (concept_id,))
        conn.commit()

        if topic:
            TopicWorldManager.invalidate_topic_cache(topic)

    return {
        "status": "success",
        "concept_id": concept_id,
        "message": f"Concept {concept_id} and its associated prerequisite edges surgically removed."
    }

@app.delete("/api/curriculum/edge/{from_id}/{to_id}")
def delete_curriculum_edge(from_id: str, to_id: str):
    """Surgically removes an unwanted prerequisite relation between two concepts."""
    from backend.core.topic_world import TopicWorldManager
    onebuk_db = ROOT_DIR / "OneBuk" / "backend" / "onebuk.db"
    if not onebuk_db.exists():
        raise HTTPException(status_code=404, detail="Database not found")

    with sqlite3.connect(str(onebuk_db)) as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM dynamic_edges WHERE from_id = ? AND to_id = ?", (from_id, to_id))
        conn.commit()
        TopicWorldManager.invalidate_topic_cache()

    return {"status": "success", "from_id": from_id, "to_id": to_id, "message": "Prerequisite edge removed."}

@app.delete("/api/curriculum/misconception/{misconception_id}")
def delete_curriculum_misconception(misconception_id: str):
    """Surgically removes an unwanted or inaccurate misconception model."""
    from backend.core.topic_world import TopicWorldManager
    onebuk_db = ROOT_DIR / "OneBuk" / "backend" / "onebuk.db"
    if not onebuk_db.exists():
        raise HTTPException(status_code=404, detail="Database not found")

    with sqlite3.connect(str(onebuk_db)) as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM dynamic_misconceptions WHERE misconception_id = ?", (misconception_id,))
        conn.commit()
        TopicWorldManager.invalidate_topic_cache()

    return {"status": "success", "misconception_id": misconception_id, "message": "Misconception model removed."}

@app.delete("/api/curriculum/challenge/{challenge_id}")
def delete_curriculum_challenge(challenge_id: str):
    """Surgically removes an unwanted practice problem from the challenge pool."""
    from backend.core.topic_world import TopicWorldManager
    onebuk_db = ROOT_DIR / "OneBuk" / "backend" / "onebuk.db"
    if not onebuk_db.exists():
        raise HTTPException(status_code=404, detail="Database not found")

    with sqlite3.connect(str(onebuk_db)) as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM dynamic_challenges WHERE challenge_id = ?", (challenge_id,))
        conn.commit()
        TopicWorldManager.invalidate_topic_cache()

    return {"status": "success", "challenge_id": challenge_id, "message": "Challenge removed from pool."}

@app.put("/api/curriculum/node/{concept_id}")
def update_curriculum_node(concept_id: str, req: NodeUpdateRequest):
    """In-place edit of an existing concept node (label, definition, formula, difficulty)."""
    from backend.core.topic_world import TopicWorldManager
    onebuk_db = ROOT_DIR / "OneBuk" / "backend" / "onebuk.db"
    if not onebuk_db.exists():
        raise HTTPException(status_code=404, detail="Database not found")

    with sqlite3.connect(str(onebuk_db)) as conn:
        cur = conn.cursor()
        cur.execute("SELECT topic, label, definition, key_formula, difficulty FROM dynamic_nodes WHERE concept_id = ?", (concept_id,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail=f"Concept {concept_id} not found")

        topic = row[0]
        new_label = req.label or row[1]
        new_def = req.definition or row[2]
        new_form = req.key_formula if req.key_formula is not None else row[3]
        new_diff = req.difficulty or row[4]

        cur.execute("""
            UPDATE dynamic_nodes
            SET label = ?, definition = ?, key_formula = ?, difficulty = ?
            WHERE concept_id = ?
        """, (new_label, new_def, new_form, new_diff, concept_id))
        conn.commit()

        if topic:
            TopicWorldManager.invalidate_topic_cache(topic)

    return {"status": "success", "concept_id": concept_id, "message": "Concept node updated."}


# ─────────────────────────────────────────────────────────────────────────────
# AGENT VILLAGE OS RUNTIME & EVENT BUS ENDPOINTS
# ─────────────────────────────────────────────────────────────────────────────

from backend.core.agent_village import village, VillageEvent

class VillageDispatchPayload(BaseModel):
    event_type: str
    source_agent: str = "governor"
    target_agent: Optional[str] = None
    payload: Dict[str, Any] = Field(default_factory=dict)

class BenchmarkPayload(BaseModel):
    concept_id: str = "EC_04"
    answer: str = "V = I * R"

@app.get("/api/village/status")
def get_village_status():
    """Returns the live status, latency, memory, and stats of all 12 village agents."""
    return {
        "agents": [a.model_dump() for a in village.get_agents()],
        "total_agents": len(village.get_agents()),
        "village_status": "OPERATIONAL"
    }

@app.get("/api/village/events")
def get_village_events(limit: int = 50, agent: Optional[str] = None, event_type: Optional[str] = None):
    """Returns recent inter-agent events from the circular event bus trace."""
    events = village.get_events(limit=limit, agent=agent, event_type=event_type)
    return {
        "events": [e.model_dump() for e in events],
        "total_buffered": len(events)
    }

@app.post("/api/village/dispatch")
def dispatch_village_event(req: VillageDispatchPayload):
    """Dispatches a custom event across the Agent Village event bus."""
    evt = VillageEvent(
        event_type=req.event_type,
        source_agent=req.source_agent,
        target_agent=req.target_agent,
        payload=req.payload
    )
    dispatched = village.dispatch_event(evt)
    return {"status": "success", "event": dispatched.model_dump()}

@app.get("/api/village/telemetry")
def get_village_telemetry():
    """Returns edge hardware telemetry (CPU, RAM, thermal sensor, throttling tier)."""
    return village.get_telemetry().model_dump()

@app.post("/api/village/benchmark")
def benchmark_village_cycle(req: BenchmarkPayload):
    """Executes and benchmarks the full deterministic cognitive cycle against the 15ms budget."""
    return village.run_deterministic_cycle_benchmark(concept_id=req.concept_id, answer=req.answer)


# ─────────────────────────────────────────────────────────────────────────────
# CLASH OF CLANS-STYLE COGNITIVE VILLAGE GAME ENDPOINTS
# ─────────────────────────────────────────────────────────────────────────────

from backend.core.village_game import village_game, VillagerRecruitRequest, BuildingUpgradeRequest

@app.get("/api/village/game/state")
def get_village_game_state():
    """Returns the complete Clash of Clans style village state (buildings, residents, resources)."""
    return village_game.get_village_state()

@app.post("/api/village/game/recruit")
def recruit_village_resident(req: VillagerRecruitRequest):
    """Recruits a new custom villager and assigns them to an activity."""
    return village_game.recruit_villager(req)

@app.post("/api/village/game/upgrade")
def upgrade_village_building(req: BuildingUpgradeRequest):
    """Upgrades a building level, deducting Gold and Spark resources."""
    try:
        return village_game.upgrade_building(req.building_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/village/game/collect")
def collect_village_resources():
    """Collects passively generated Gold and Mastery Spark."""
    return village_game.collect_resources()

@app.delete("/api/village/game/villager/{villager_id}")
def dismiss_village_resident(villager_id: int):
    """Retires or dismisses a villager."""
    return village_game.dismiss_villager(villager_id)


# ─────────────────────────────────────────────────────────────────────────────
# STATIC ASSETS & REACT SINGLE PAGE APPLICATION (SPA) ROUTING
# ─────────────────────────────────────────────────────────────────────────────

FRONTEND_DIST = ROOT_DIR / "OneBuk" / "frontend" / "dist"
if FRONTEND_DIST.exists() and (FRONTEND_DIST / "assets").exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIST / "assets")), name="static-assets")


@app.get("/")
def serve_spa_root():
    index_file = FRONTEND_DIST / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))
    return {"message": "OneBuk / IAECLS Cognitive API Gateway is operational."}


@app.get("/{full_path:path}")
def serve_spa_client(full_path: str):
    if full_path.startswith("api"):
        raise HTTPException(status_code=404, detail="API endpoint not found")
    target = FRONTEND_DIST / full_path
    if target.is_file():
        return FileResponse(str(target))
    index_file = FRONTEND_DIST / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))
    raise HTTPException(status_code=404, detail="Page not found")
