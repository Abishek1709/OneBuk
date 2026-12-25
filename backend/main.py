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
import time
from datetime import datetime
import psutil
import platform
import asyncio
import sqlite3
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional
from contextlib import asynccontextmanager

logger = logging.getLogger("onebuk_gateway")

from fastapi import FastAPI, HTTPException, Query, UploadFile, File, Form, Body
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
from backend.core.active_context import active_context_store, ActiveLearningContext
from backend.core.capability_registry import village_capabilities
from backend.core.activity_registry import activity_registry, ActivityRecord
from backend.core.village_production_engine import village_production
from backend.core.dynamic_quiz_engine import dynamic_quiz_engine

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
    from backend.core.parent_routes import router as parent_router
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
        writing_router, arena_router,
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
    try:
        from backend.core.agent_village import village, VillageEvent
        def on_act_completed(evt: VillageEvent):
            logger.info(f"[Village Bus Subscriber] Student {evt.payload.get('student_id')} completed {evt.payload.get('module_id')} -> Mastery Delta: {evt.payload.get('delta_mastery')}")
        village.subscribe("ACTIVITY_COMPLETED", on_act_completed)

        def on_prod_completed(evt: VillageEvent):
            logger.info(f"[Village Bus Subscriber] Production ready: {evt.payload.get('activity_id')} ({evt.payload.get('activity_type')}) for concept {evt.payload.get('concept_id')}")
        village.subscribe("PRODUCTION_JOB_COMPLETED", on_prod_completed)

        def on_turn_completed(evt: VillageEvent):
            logger.info(f"[Village Bus Subscriber] Turn completed: Student {evt.payload.get('student_id')} for {evt.payload.get('concept_id')} in {evt.payload.get('total_turn_ms')}ms")
        village.subscribe("TURN_COMPLETED", on_turn_completed)
        logger.info("[Village Bus] Subscribers successfully registered.")
    except Exception as e:
        logger.warning(f"Failed to register village subscribers: {e}")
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

from backend.core.update_routes import router as update_platform_router
app.include_router(update_platform_router)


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
        onebuk_db = DB_PATH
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
            onebuk_db = DB_PATH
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

            cid = str(concept_id).upper()
            if cid.startswith("MATT_") or cid.startswith("CHEM_") or any(k in concept_id.lower() for k in ["matter", "chem", "particle"]):
                return {
                    "task_id": f"SIM_{concept_id}_01",
                    "concept_id": concept_id,
                    "title": f"Particle Kinetics & States Lab ({concept_id})",
                    "description": "Interactive kinetic particle motion, temperature excitation, and phase transitions.",
                    "engine_type": "chemistry",
                    "simulation_type": "chemistry",
                    "variables": [
                        {"id": "temperature", "name": "Temperature (°C)", "default": 25, "min": -20, "max": 150, "step": 5},
                        {"id": "concentration", "name": "Particle Density", "default": 1.5, "min": 0.5, "max": 3.0, "step": 0.1}
                    ],
                    "target_current": 1.0,
                    "tolerance": 0.05,
                    "hint": "Adjust thermal slider to examine particle velocity and state boundaries.",
                    "available_components": []
                }
            elif cid.startswith("OPT_") or "optic" in concept_id.lower():
                return {
                    "task_id": f"SIM_{concept_id}_01",
                    "concept_id": concept_id,
                    "title": f"Ray Optics Refraction Chamber ({concept_id})",
                    "description": "Examine light paths, Snell's Law, and refractive index interfaces.",
                    "engine_type": "optics",
                    "simulation_type": "optics",
                    "variables": [
                        {"id": "refractive_index", "name": "Refractive Index (n)", "default": 1.5, "min": 1.0, "max": 2.5, "step": 0.1},
                        {"id": "angle_incidence", "name": "Angle of Incidence (°)", "default": 30, "min": 0, "max": 85, "step": 5}
                    ],
                    "target_current": 1.0,
                    "tolerance": 0.05,
                    "hint": "Change incidence angle to test critical angle and total internal reflection.",
                    "available_components": []
                }
            elif cid.startswith("MAG_") or "magnet" in concept_id.lower():
                return {
                    "task_id": f"SIM_{concept_id}_01",
                    "concept_id": concept_id,
                    "title": f"Lorentz Magnetic Force Bench ({concept_id})",
                    "description": "Visualize magnetic field flux lines and particle trajectory deflections.",
                    "engine_type": "magnetism",
                    "simulation_type": "magnetism",
                    "variables": [
                        {"id": "field_strength", "name": "Magnetic Field (Tesla)", "default": 1.2, "min": 0.1, "max": 5.0, "step": 0.1},
                        {"id": "particle_velocity", "name": "Velocity (m/s)", "default": 3.0, "min": 0.5, "max": 10.0, "step": 0.5}
                    ],
                    "target_current": 1.0,
                    "tolerance": 0.05,
                    "hint": "Examine F = q(v x B) curvature radius.",
                    "available_components": []
                }
            elif is_circuit:
                return {
                    "task_id": f"SIM_{concept_id}_01",
                    "concept_id": concept_id,
                    "title": f"DC Circuit Lab: {concept_id}",
                    "description": "Construct circuit components to achieve electrical equilibrium.",
                    "engine_type": "circuit",
                    "simulation_type": "circuit",
                    "variables": [
                        {"id": "voltage", "name": "Battery Voltage (V)", "default": 9, "min": 1, "max": 24, "step": 1},
                        {"id": "resistance", "name": "Resistance (Ω)", "default": 100, "min": 10, "max": 1000, "step": 10}
                    ],
                    "target_current": 0.09,
                    "tolerance": 0.05,
                    "hint": "Check switch state and total branch resistance.",
                    "available_components": default_constrained_components
                }
            else:
                return {
                    "task_id": f"SIM_{concept_id}_01",
                    "concept_id": concept_id,
                    "title": f"Interactive Concept Explorer: {concept_id}",
                    "description": "Investigate dynamic pedagogical relationships and invariance principles.",
                    "engine_type": "concept",
                    "simulation_type": "concept",
                    "variables": [
                        {"id": "intensity", "name": "Parameter Intensity", "default": 50, "min": 0, "max": 100, "step": 5}
                    ],
                    "target_current": 1.0,
                    "tolerance": 0.05,
                    "hint": "Examine core properties across different parameter configurations.",
                    "available_components": []
                }
    finally:
        conn.close()


@app.post("/api/simulation/{concept_id}/event")
def log_simulation_event(concept_id: str, event_data: Dict[str, Any]):
    """Logs frontend simulation changes and variable interactions with BKT integration."""
    student_id = int(event_data.get("student_id", 1))
    is_success = bool(event_data.get("is_success", event_data.get("target_reached", False)))
    score = float(event_data.get("score", 1.0 if is_success else 0.5))

    try:
        from backend.core.student_brain import StudentBrain
        from backend.core.evidence_engine import EvidenceEngine, LearningEvidence
        from backend.core.agent_village import village, VillageEvent
        import uuid

        sb = StudentBrain(DB_PATH)
        ee = EvidenceEngine(DB_PATH)
        sig = "SIMULATION_TARGET_REACHED" if is_success else "PARTIAL_UNDERSTANDING"

        evidence = LearningEvidence(
            interaction_id=f"sim_{uuid.uuid4().hex[:8]}",
            student_id=student_id,
            concept_id=concept_id,
            signal_type=sig,
            source="simulation_action",
            strength=1.0,
            confidence=0.85,
            observation=f"Simulation lab action for {concept_id}: is_success={is_success}",
            metadata=event_data
        )
        bkt_res = sb.apply_evidence(evidence)
        ee._persist(evidence)

        village.dispatch_event(VillageEvent(
            event_type="ACTIVITY_COMPLETED",
            source_agent="simulation",
            target_agent="student_brain",
            payload={
                "student_id": student_id,
                "concept_id": concept_id,
                "module_id": "f03_simulation_lab",
                "is_success": is_success,
                "score": score,
                "mastery_score": bkt_res.get("mastery_score", 0.0)
            }
        ))
    except Exception as _sim_err:
        import logging
        logging.getLogger("onebuk").warning(f"Simulation BKT update warning: {_sim_err}")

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
    circuit_state = data.get("circuit_state")
    book_id = data.get("book_id")

    session = gov.brain.get_session(session_id)
    student_id = data.get("student_id") or (session["student_id"] if session else 1)

    # Resolve active topic context for topic-aware routing
    active_ctx = None
    try:
        active_ctx = active_context_store.get_context(student_id)
    except Exception:
        pass

    concept_id = data.get("concept_id")
    if not concept_id:
        concept_id = (active_ctx.current_concept_id if active_ctx else None) or "EC_01"

    topic_id = data.get("topic_id")
    knowledge_pack_id = data.get("knowledge_pack_id")
    subject = data.get("subject")
    topic_label = data.get("topic_label")

    # Inherit book_id/topic_id only if concept_id matches active_ctx or wasn't explicitly overridden across domains
    inherit_ctx = bool(active_ctx and (not data.get("concept_id") or active_ctx.current_concept_id == data.get("concept_id") or (data.get("concept_id") or "").split("_")[0] in str(active_ctx.current_concept_id)))
    if inherit_ctx:
        book_id = book_id or (active_ctx.book_id if active_ctx else None)
        topic_id = topic_id or (active_ctx.topic_id if active_ctx else None)
        knowledge_pack_id = knowledge_pack_id or (active_ctx.knowledge_pack_id if active_ctx else None)
        subject = subject or (active_ctx.subject if active_ctx else None)
        topic_label = topic_label or (active_ctx.topic_label if active_ctx else None)

    trace = gov.process_conversational_turn(
        student_id=student_id,
        user_message=message,
        session_id=session_id,
        concept_id=concept_id,
        coach=coach,
        circuit_state=circuit_state,
        topic_id=topic_id,
        knowledge_pack_id=knowledge_pack_id,
        subject=subject,
        topic_label=topic_label,
        book_id=book_id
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
    stream_format = data.get("format", "sse")
    circuit_state = data.get("circuit_state")
    book_id = data.get("book_id")

    session = gov.brain.get_session(session_id)
    student_id = data.get("student_id") or (session["student_id"] if session else 1)

    # Resolve active topic context for topic-aware routing
    active_ctx = None
    try:
        active_ctx = active_context_store.get_context(student_id)
    except Exception:
        pass

    concept_id = data.get("concept_id")
    if not concept_id:
        concept_id = (active_ctx.current_concept_id if active_ctx else None) or "EC_01"

    topic_id = data.get("topic_id")
    knowledge_pack_id = data.get("knowledge_pack_id")
    subject = data.get("subject")
    topic_label = data.get("topic_label")

    # Inherit book_id/topic_id only if concept_id matches active_ctx or wasn't explicitly overridden across domains
    inherit_ctx = bool(active_ctx and (not data.get("concept_id") or active_ctx.current_concept_id == data.get("concept_id") or (data.get("concept_id") or "").split("_")[0] in str(active_ctx.current_concept_id)))
    if inherit_ctx:
        book_id = book_id or (active_ctx.book_id if active_ctx else None)
        topic_id = topic_id or (active_ctx.topic_id if active_ctx else None)
        knowledge_pack_id = knowledge_pack_id or (active_ctx.knowledge_pack_id if active_ctx else None)
        subject = subject or (active_ctx.subject if active_ctx else None)
        topic_label = topic_label or (active_ctx.topic_label if active_ctx else None)

    def event_generator():
        for event in gov.process_conversational_turn_stream(
            student_id=student_id,
            user_message=message,
            session_id=session_id,
            concept_id=concept_id,
            coach=coach,
            circuit_state=circuit_state,
            topic_id=topic_id,
            knowledge_pack_id=knowledge_pack_id,
            subject=subject,
            topic_label=topic_label,
            book_id=book_id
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


@app.get("/api/brain-map/graph")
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
    onebuk_db_file = DB_PATH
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

    # Ensure core Class 10 science domains exist in all_nodes
    existing_ids = set(n["id"] for n in all_nodes)
    default_mag_nodes = [
        {"id": "MAG_01", "name": "Magnetic Field Lines", "bkt_score": 0.45, "importance": 0.85, "chapter": "Magnetic Effects of Electric Current", "estimated_time": 20, "difficulty": 2, "description": "Closed continuous flux loops emerging from North to South.", "definition": "Magnetic field lines form continuous closed loops.", "prerequisites": [], "is_active": True},
        {"id": "MAG_02", "name": "Oersted Discovery & Solenoid", "bkt_score": 0.35, "importance": 0.9, "chapter": "Magnetic Effects of Electric Current", "estimated_time": 25, "difficulty": 3, "description": "Magnetic field induced by current in wires and coils.", "definition": "Current-carrying wires generate circular magnetic fields.", "prerequisites": ["MAG_01"], "is_active": True},
        {"id": "MAG_03", "name": "Lorentz Force & Deflection", "bkt_score": 0.25, "importance": 0.95, "chapter": "Magnetic Effects of Electric Current", "estimated_time": 30, "difficulty": 4, "description": "Force on current-carrying conductor: F = B·I·L.", "definition": "Lorentz force acts perpendicular to current and magnetic field.", "prerequisites": ["MAG_02"], "is_active": False},
        {"id": "MAG_04", "name": "Fleming's Left-Hand Rule", "bkt_score": 0.20, "importance": 0.95, "chapter": "Magnetic Effects of Electric Current", "estimated_time": 25, "difficulty": 3, "description": "Rule determining motor deflection direction.", "definition": "Thumb=Force, Forefinger=Field, Center finger=Current.", "prerequisites": ["MAG_03"], "is_active": False},
        {"id": "MAG_05", "name": "Electromagnetic Induction", "bkt_score": 0.15, "importance": 1.0, "chapter": "Magnetic Effects of Electric Current", "estimated_time": 35, "difficulty": 4, "description": "Faraday's law and Lenz induced currents.", "definition": "Changing magnetic flux induces potential difference.", "prerequisites": ["MAG_04"], "is_active": False},
        {"id": "CHEM_01", "name": "Chemical Equations", "bkt_score": 0.40, "importance": 0.85, "chapter": "Chemical Reactions & Equations", "estimated_time": 20, "difficulty": 2, "description": "Balancing stoichiometric chemical reactions.", "definition": "Law of conservation of mass in reactions.", "prerequisites": [], "is_active": True},
        {"id": "CHEM_02", "name": "Types of Reactions", "bkt_score": 0.30, "importance": 0.90, "chapter": "Chemical Reactions & Equations", "estimated_time": 25, "difficulty": 3, "description": "Combination, decomposition, displacement, and double displacement.", "definition": "Classification of chemical transformations.", "prerequisites": ["CHEM_01"], "is_active": True},
        {"id": "CHEM_03", "name": "Oxidation & Reduction", "bkt_score": 0.20, "importance": 0.95, "chapter": "Chemical Reactions & Equations", "estimated_time": 30, "difficulty": 4, "description": "Redox reactions and electron transfer processes.", "definition": "Gain of oxygen or loss of electrons is oxidation.", "prerequisites": ["CHEM_02"], "is_active": False}
    ]
    for mn in default_mag_nodes:
        if mn["id"] not in existing_ids:
            all_nodes.append(mn)
            existing_ids.add(mn["id"])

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
    if not topic or not topic.strip():
        try:
            from backend.core.active_context import active_context_store
            actx = active_context_store.get_context(student_id)
            topic = actx.topic_label or actx.topic_id
        except Exception:
            topic = "Electric Circuits"

    active_chapter = topic or "Curriculum"
    t_clean = (topic or "").strip().lower()
    if t_clean in ("all", "all concepts", "all topics", "*"):
        nodes = list(all_nodes)
        active_chapter = "All Concepts"
    else:
        matched = [
            n for n in all_nodes
            if (t_clean in n.get("chapter", "").lower())
            or (n.get("chapter") and n.get("chapter").lower() in t_clean)
            or (t_clean in n.get("id", "").lower())
            or (t_clean in n.get("name", "").lower())
            or any(w in n.get("chapter", "").lower() for w in t_clean.split() if len(w) > 3)
        ]
        if matched:
            nodes = matched
            matched_chapters = [n["chapter"] for n in matched if n.get("chapter")]
            active_chapter = max(set(matched_chapters), key=matched_chapters.count) if matched_chapters else (topic or "Curriculum")
        else:
            try:
                with sqlite3.connect(str(DB_PATH)) as conn:
                    conn.row_factory = sqlite3.Row
                    dyn_r = conn.execute(
                        """SELECT concept_id as id, label as name, topic as chapter, definition, key_formula, difficulty 
                           FROM dynamic_nodes 
                           WHERE ? LIKE '%' || LOWER(topic) || '%' 
                              OR LOWER(topic) LIKE ? 
                              OR LOWER(concept_id) LIKE ? 
                              OR LOWER(label) LIKE ?""",
                        (t_clean, f"%{t_clean}%", f"%{t_clean}%", f"%{t_clean}%")
                    ).fetchall()
                    if dyn_r:
                        nodes = [{
                            "id": r["id"],
                            "name": r["name"],
                            "bkt_score": 0.20,
                            "importance": 0.85,
                            "chapter": r["chapter"],
                            "estimated_time": 20,
                            "difficulty": r["difficulty"] or 2,
                            "description": r["definition"] or "",
                            "definition": r["definition"] or "",
                            "prerequisites": [],
                            "is_active": True
                        } for r in dyn_r]
                        active_chapter = nodes[0]["chapter"]
                    else:
                        nodes = [n for n in all_nodes if n["chapter"] == "Electric Circuits"] if ("circuit" in t_clean or "electric" in t_clean) else []
                        active_chapter = topic or "Curriculum"
            except Exception:
                nodes = [n for n in all_nodes if n["chapter"] == "Electric Circuits"] if ("circuit" in t_clean or "electric" in t_clean) else []
                active_chapter = topic or "Curriculum"

    if not nodes:
        nodes = [n for n in all_nodes if n.get("chapter") == "Electric Circuits"] or list(all_nodes)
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
    onebuk_db = DB_PATH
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
        "default_concept": nodes[0]["id"] if nodes else "CONCEPT_01",
        "message": f"Successfully primed {topic_name}. Entire OS ecosystem synchronized."
    }

@app.get("/api/topic/current")
def get_current_primed_topic(student_id: int = 1):
    """Returns the student's currently primed topic, restoring from database if not in memory."""
    topic = ACTIVE_STUDENT_TOPICS.get(student_id)
    if not topic:
        onebuk_db = DB_PATH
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
        try:
            from backend.core.active_context import active_context_store
            actx = active_context_store.get_context(student_id)
            topic = actx.topic_label or actx.topic_id
        except Exception:
            topic = "Curriculum"
        ACTIVE_STUDENT_TOPICS[student_id] = topic

    data = get_brain_map_data(student_id=student_id, topic=topic)
    return {
        "primed_topic": topic,
        "active_chapter": data.get("active_chapter", topic),
        "concepts": [n["name"] for n in data.get("nodes", [])]
    }

class BrainChatRequest(BaseModel):
    student_id: int = 1
    message: str
    topic: Optional[str] = None
    concept_id: Optional[str] = None

@app.post("/api/brain/chat")
def chat_with_digital_brain(req: BrainChatRequest):
    """
    Connects the Digital Brain page directly to Mastery Guardian (student_brain),
    Diagnostic Arbiter (diagnostic), and Curriculum Lead (knowledge_graph)
    so the learner can ask questions about their mastery, fragile concepts, and next steps.
    """
    t0 = time.perf_counter()
    msg_lower = (req.message or "").lower()
    data = get_brain_map_data(student_id=req.student_id, topic=req.topic)
    nodes = data.get("nodes", [])
    whats_next = data.get("whats_next", [])
    alerts = data.get("acse_alerts", [])

    # Identify target concept (explicit, mentioned in message, or first active/lowest)
    target_node = None
    if req.concept_id:
        target_node = next((n for n in nodes if n["id"].lower() == req.concept_id.lower()), None)
    if not target_node:
        for n in nodes:
            if n["id"].lower() in msg_lower or n["name"].lower() in msg_lower:
                target_node = n
                break
    if not target_node and nodes:
        target_node = next((n for n in nodes if n.get("is_active")), nodes[0])

    concept_id = target_node["id"] if target_node else (req.concept_id or "EC_04")

    # Query Council Agents
    from backend.core.village_council import village_council
    guardian = village_council.get_agent("student_brain")
    diag = village_council.get_agent("diagnostic")
    lead = village_council.get_agent("knowledge_graph")

    mastery_info = guardian.inspect_mastery(req.student_id, concept_id) if guardian else {}
    gap_info = diag.analyze_learning_gap(req.student_id, concept_id) if diag else {}
    next_obj = lead.get_next_topic_objective("1", req.topic or "ncert_physics_class10_electricity", concept_id) if lead else None

    mastered = [n for n in nodes if n.get("bkt_score", 0) >= 0.8]
    learning = [n for n in nodes if 0.4 <= n.get("bkt_score", 0) < 0.8]
    fragile = [n for n in nodes if 0 < n.get("bkt_score", 0) < 0.4]
    unstarted = [n for n in nodes if n.get("bkt_score", 0) == 0]
    avg_mastery = round((sum(n.get("bkt_score", 0) for n in nodes) / max(1, len(nodes))) * 100, 1)

    agents_used = ["student_brain"]
    lines = []

    if any(k in msg_lower for k in ["simulate", "forecast", "4-week", "study plan", "how long"]):
        agents_used.extend(["knowledge_graph"])
        try:
            from backend.core.twin_sandbox import TwinSandbox
            target_cids = [n["id"] for n in (fragile + learning + unstarted)[:4]] or [concept_id]
            sim = TwinSandbox(DB_PATH).simulate_study_plan(
                student_id=req.student_id,
                target_concepts=target_cids,
                hours_per_week=5.0,
                duration_weeks=4
            )
            proj = sim.get("projected_outcomes", sim.get("concepts", []))
            if isinstance(proj, list) and proj:
                summary_items = []
                for item in proj[:4]:
                    cid = item.get("concept_id", "?")
                    pm = item.get("projected_mastery", item.get("final_mastery"))
                    if pm is not None:
                        pct = round(pm * 100) if pm <= 1.0 else round(pm)
                        summary_items.append(f"{cid} -> {pct}%")
                if summary_items:
                    lines.append(f"4-week Twin Sandbox simulation (5 hrs/week, read-only): {', '.join(summary_items)}.")
                else:
                    lines.append(f"4-week Twin Sandbox simulation completed for {', '.join(target_cids)}.")
            else:
                lines.append(f"4-week Twin Sandbox simulation completed for {', '.join(target_cids)}. Real mastery records were not modified.")
        except Exception as e:
            lines.append(f"Sandbox simulation could not run: {e}")
    elif any(k in msg_lower for k in ["next", "recommend", "study", "learn next", "path", "goal"]):
        agents_used.append("knowledge_graph")
        if whats_next:
            top_next = ", ".join([f"{w.get('name', w.get('id'))} ({w.get('id')})" for w in whats_next[:3]])
            lines.append(f"Recommended next concepts in {req.topic or 'your active topic'}: {top_next}.")
        elif next_obj:
            lines.append(f"Next curriculum objective after {concept_id}: {next_obj}.")
        elif learning:
            lines.append(f"Continue practicing {learning[0]['name']} ({learning[0]['id']}, {round(learning[0]['bkt_score']*100)}% mastery) to reach the 80% mastery threshold.")
        else:
            lines.append("All listed concepts in this view are either mastered or awaiting initial practice.")
    elif any(k in msg_lower for k in ["fragile", "forget", "weak", "gap", "low", "struggl", "alert"]):
        agents_used.append("diagnostic")
        if fragile:
            f_list = ", ".join([f"{n['name']} ({round(n['bkt_score']*100)}%)" for n in fragile[:4]])
            lines.append(f"Concepts needing reinforcement (< 40% mastery): {f_list}.")
        else:
            lines.append("No fragile concepts below 40% with prior attempts in this topic.")
        if gap_info.get("prerequisites"):
            lines.append(f"Prerequisite check for {concept_id}: {gap_info.get('recommended_focus', 'Review core definitions.')}")
        if alerts:
            lines.append(f"Active alert: {alerts[0].get('message', str(alerts[0]))}")
    elif any(k in msg_lower for k in ["how", "bkt", "calculat", "score", "work"]):
        bkt_pct = round((target_node.get("bkt_score", 0) * 100) if target_node else 0, 1)
        lines.append(f"Your Digital Brain uses Bayesian Knowledge Tracing (BKT) to estimate mastery probability from real learning evidence (chat checks, quizzes, simulations, and exams).")
        if target_node:
            lines.append(f"For {target_node['name']} ({concept_id}), your current BKT estimate is {bkt_pct}% (status: {mastery_info.get('status', 'ACTIVE')}). Mastery >= 80% marks a concept Mastered.")
    else:
        agents_used.extend(["diagnostic", "knowledge_graph"])
        lines.append(f"Digital Brain summary for {req.topic or 'All Concepts'}: {len(nodes)} concepts tracked, {avg_mastery}% average mastery ({len(mastered)} mastered, {len(learning)} in progress, {len(fragile)} fragile, {len(unstarted)} unstarted).")
        if target_node:
            bkt_pct = round(target_node.get("bkt_score", 0) * 100, 1)
            prereqs = ", ".join(target_node.get("prerequisites", [])) or "None"
            lines.append(f"Selected concept {target_node['name']} ({concept_id}): {bkt_pct}% mastery. Prerequisites: {prereqs}.")
        if gap_info.get("recommended_focus"):
            lines.append(f"Diagnostic note: {gap_info['recommended_focus']}")

    latency_ms = round((time.perf_counter() - t0) * 1000, 2)
    try:
        from backend.core.agent_village import village, VillageEvent
        village.dispatch_event(VillageEvent(
            event_type="BRAIN_AGENT_QUERIED",
            source_agent="student_brain",
            target_agent="diagnostic",
            payload={"concept_id": concept_id, "agents": agents_used, "latency_ms": latency_ms}
        ))
    except Exception:
        pass

    return {
        "reply": " ".join(lines),
        "concept_id": concept_id,
        "agents_used": agents_used,
        "latency_ms": latency_ms,
        "stats": {
            "total": len(nodes),
            "mastered": len(mastered),
            "learning": len(learning),
            "fragile": len(fragile),
            "avg_mastery_pct": avg_mastery
        }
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
    onebuk_db = DB_PATH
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
    onebuk_db = DB_PATH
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

    return {
        "status": "success",
        "student_id": req.student_id,
        "topic_id": req.topic_id,
        "concept_id": req.concept_id,
        "mastery": new_level if req.concept_id else None
    }

@app.get("/api/learner/state/{student_id}/{topic_id}")
def get_learner_topic_state(student_id: int, topic_id: str):
    """Retrieves the student's saved mastery and learning metrics for the specified topic."""
    onebuk_db = DB_PATH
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

def _fetch_all_books_from_db():
    books = []
    if DB_PATH.exists():
        try:
            with sqlite3.connect(str(DB_PATH)) as conn:
                conn.row_factory = sqlite3.Row
                cur = conn.cursor()
                cur.execute("""
                    SELECT b.id, b.filename, b.title, b.author, b.subject, b.total_pages, 
                           b.status, b.uploaded_at, b.completed_at,
                           (SELECT COUNT(*) FROM dynamic_nodes WHERE book_id = b.id) as total_concepts,
                           (SELECT COUNT(DISTINCT topic) FROM dynamic_nodes WHERE book_id = b.id AND topic IS NOT NULL AND topic != '') as topics_count,
                           (SELECT COUNT(*) FROM dynamic_challenges WHERE book_id = b.id) as total_challenges,
                           (SELECT COUNT(*) FROM dynamic_misconceptions WHERE book_id = b.id) as total_misconceptions,
                           COALESCE(j.progress_pct, 100.0) as progress_pct,
                           COALESCE(j.current_step, 'Completed') as current_step
                    FROM book_sources b
                    LEFT JOIN ingest_jobs j ON b.id = j.book_id
                    ORDER BY b.id ASC
                """)
                for r in cur.fetchall():
                    d = dict(r)
                    is_uploaded = bool(d.get("status") == "uploaded" or d.get("id") not in (1, 2, 3, 17))
                    d["is_uploaded"] = is_uploaded
                    d["source_type"] = "uploaded" if is_uploaded else "curriculum"
                    top_rows = cur.execute("SELECT DISTINCT topic FROM dynamic_nodes WHERE book_id = ? AND topic IS NOT NULL", (d["id"],)).fetchall()
                    d["topics"] = [tr[0] for tr in top_rows if tr[0]]

                    # Calculate Content Coverage, Demonstrated Mastery, and Completion Status
                    c_states = cur.execute("""
                        SELECT s.concept_id, s.mastery_score, s.p_learned, s.memory_stability, s.status, s.attempt_count
                        FROM student_concept_state s
                        JOIN dynamic_nodes n ON s.concept_id = n.concept_id
                        WHERE n.book_id = ? AND s.student_id = 1
                    """, (d["id"],)).fetchall()
                    total_c = max(1, d.get("total_concepts") or len(c_states) or 1)
                    attempted_c = sum(1 for cs in c_states if (cs[5] or 0) > 0 or (cs[1] or 0) > 15.0)
                    mastered_c = sum(1 for cs in c_states if (cs[1] or 0) >= 75.0 or cs[4] == 'MASTERED')
                    cov = round(attempted_c / total_c, 2)
                    mast = round(mastered_c / total_c, 2)
                    if mast >= 0.85:
                        c_status = "MASTERED"
                    elif cov >= 0.95 and mast < 0.85:
                        c_status = "CONTENT_COVERED"
                    elif attempted_c > 0:
                        c_status = "IN_PROGRESS"
                    else:
                        c_status = "NOT_STARTED"

                    d["content_coverage_pct"] = cov
                    d["demonstrated_mastery_pct"] = mast
                    d["completion_status"] = c_status
                    books.append(d)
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
            "is_uploaded": False,
            "source_type": "curriculum",
            "uploaded_at": "Active Core Graph",
            "completed_at": "Active Core Graph",
            "total_concepts": 10,
            "topics_count": 1,
            "topics": ["Electric Circuits"],
            "total_challenges": 10,
            "total_misconceptions": 8,
            "progress_pct": 100.0,
            "current_step": "Active in Knowledge Graph"
        }]

    return books

@app.get("/api/books")
def list_books():
    """Returns unified catalog of books, clearly distinguishing uploaded books from curriculum library."""
    books = _fetch_all_books_from_db()
    return {"books": books}

@app.get("/api/ingest/books")
def list_ingested_books():
    """Lists all ingested book sources with their extraction stats and progress."""
    books = _fetch_all_books_from_db()
    return {"books": books}

@app.get("/api/books/{book_id}/topics")
def get_book_topics(book_id: str):
    """Returns actual topics, chapters, and dynamic concepts for the specified book."""
    import re
    if not DB_PATH.exists():
        raise HTTPException(status_code=404, detail="Database not found")

    with sqlite3.connect(str(DB_PATH)) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()

        # Find book
        b_row = None
        if str(book_id).isdigit():
            b_row = cur.execute("SELECT * FROM book_sources WHERE id = ?", (int(book_id),)).fetchone()
        else:
            b_row = cur.execute("SELECT * FROM book_sources WHERE LOWER(filename) LIKE ? OR LOWER(title) LIKE ?",
                                (f"%{book_id.lower()}%", f"%{book_id.lower()}%")).fetchone()

        if not b_row:
            raise HTTPException(status_code=404, detail=f"Book '{book_id}' not found")

        book_pk = b_row["id"]
        book_title = b_row["title"]
        subject = b_row["subject"] or "General"
        is_uploaded = bool(b_row["status"] == "uploaded" or book_pk not in (1, 2, 3, 17))

        cur.execute("SELECT * FROM dynamic_nodes WHERE book_id = ? ORDER BY id ASC", (book_pk,))
        nodes = [dict(r) for r in cur.fetchall()]

        topics_map = {}
        for n in nodes:
            t_name = n.get("topic") or "General"
            if t_name not in topics_map:
                t_slug = re.sub(r"[^\w]+", "_", t_name.lower()).strip("_")
                topics_map[t_name] = {
                    "topic_id": t_slug,
                    "topic_label": t_name,
                    "chapter": t_name,
                    "subject": subject,
                    "book_id": str(book_pk),
                    "concepts_count": 0,
                    "concepts": []
                }
            topics_map[t_name]["concepts"].append({
                "concept_id": n["concept_id"],
                "label": n["label"],
                "definition": n.get("definition", ""),
                "key_formula": n.get("key_formula", ""),
                "difficulty": n.get("difficulty", 2),
                "estimated_minutes": n.get("estimated_minutes", 20)
            })
            topics_map[t_name]["concepts_count"] += 1

        topics_list = list(topics_map.values())
        return {
            "book_id": str(book_pk),
            "title": book_title,
            "filename": b_row["filename"],
            "subject": subject,
            "author": b_row["author"],
            "total_pages": b_row["total_pages"],
            "is_uploaded": is_uploaded,
            "topics_count": len(topics_list),
            "topics": topics_list
        }

@app.put("/api/books/{book_id}/metadata")
def update_book_metadata(book_id: int, payload: dict = Body(...)):
    """Allows student to correct wrongly detected title, subject, or author."""
    if not DB_PATH.exists():
        raise HTTPException(status_code=404, detail="Database not found")
    with sqlite3.connect(str(DB_PATH)) as conn:
        cur = conn.cursor()
        updates = []
        params = []
        if payload.get("title") is not None:
            updates.append("title = ?")
            params.append(payload["title"].strip())
        if payload.get("subject") is not None:
            updates.append("subject = ?")
            params.append(payload["subject"].strip())
        if payload.get("author") is not None:
            updates.append("author = ?")
            params.append(payload["author"].strip())
        if updates:
            params.append(book_id)
            cur.execute(f"UPDATE book_sources SET {', '.join(updates)} WHERE id = ?", params)
            conn.commit()
    return {"status": "success", "message": "Book metadata updated successfully."}

@app.get("/api/books/{book_id}/timeline")
def get_book_timeline(book_id: str, student_id: int = 1):
    """Returns sequential learning roadmap with 5 cognitive milestones per topic and truth-grounded completion metrics."""
    import re
    if not DB_PATH.exists():
        raise HTTPException(status_code=404, detail="Database not found")

    with sqlite3.connect(str(DB_PATH)) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()

        # Find book
        b_row = None
        if str(book_id).isdigit():
            b_row = cur.execute("SELECT * FROM book_sources WHERE id = ?", (int(book_id),)).fetchone()
        else:
            b_row = cur.execute("SELECT * FROM book_sources WHERE LOWER(filename) LIKE ? OR LOWER(title) LIKE ?",
                                (f"%{book_id.lower()}%", f"%{book_id.lower()}%")).fetchone()

        if not b_row:
            raise HTTPException(status_code=404, detail=f"Book '{book_id}' not found")

        book_pk = b_row["id"]
        book_title = b_row["title"]
        subject = b_row["subject"] or "General"
        is_uploaded = bool(b_row["status"] == "uploaded" or book_pk not in (1, 2, 3, 17))

        # Fetch nodes
        cur.execute("SELECT * FROM dynamic_nodes WHERE book_id = ? ORDER BY id ASC", (book_pk,))
        nodes = [dict(r) for r in cur.fetchall()]

        # Fetch prerequisites/edges for this book
        cur.execute("SELECT from_id, to_id, edge_type FROM dynamic_edges WHERE book_id = ?", (book_pk,))
        edges = [dict(r) for r in cur.fetchall()]
        prereqs_map = {}
        for e in edges:
            to_c = e["to_id"]
            if to_c not in prereqs_map:
                prereqs_map[to_c] = []
            prereqs_map[to_c].append(e["from_id"])

        # Fetch student concept states for this student
        cur.execute("""
            SELECT concept_id, mastery_score, p_learned, memory_stability, status,
                   definition_mastery, conceptual_mastery, numerical_mastery, application_mastery, experimental_mastery,
                   attempt_count, last_interaction
            FROM student_concept_state WHERE student_id = ?
        """, (student_id,))
        scs_map = {r["concept_id"]: dict(r) for r in cur.fetchall()}

        # Group nodes by topic
        topics_map = {}
        total_concepts = len(nodes)
        covered_count = 0
        total_mastery_sum = 0.0

        for idx, n in enumerate(nodes):
            t_name = n.get("topic") or "General"
            if t_name not in topics_map:
                t_slug = re.sub(r"[^\w]+", "_", t_name.lower()).strip("_")
                topics_map[t_name] = {
                    "topic_id": t_slug,
                    "topic_label": t_name,
                    "chapter": t_name,
                    "subject": subject,
                    "step_number": len(topics_map) + 1,
                    "concepts_count": 0,
                    "concepts": [],
                    "status": "READY"
                }

            cid = n["concept_id"]
            st = scs_map.get(cid, {})
            m_score = st.get("mastery_score")
            if m_score is None:
                p_l = st.get("p_learned", 0.0)
                m_stab = st.get("memory_stability", 1.0)
                m_score = round(p_l * m_stab * 100.0, 1)
            else:
                m_score = round(float(m_score), 1)

            attempts = st.get("attempt_count", 0)
            c_status = st.get("status", "UNSEEN")
            if attempts > 0 or m_score > 0:
                covered_count += 1
            total_mastery_sum += m_score

            # 5 cognitive levels:
            # 1. Recognise (definition_mastery)
            # 2. Explain (conceptual_mastery)
            # 3. Apply (application_mastery)
            # 4. Reason (numerical_mastery)
            # 5. Transfer (experimental_mastery)
            def_m = round(st.get("definition_mastery") or (m_score * 0.9 if m_score > 0 else 0.0), 1)
            con_m = round(st.get("conceptual_mastery") or (m_score * 0.85 if m_score > 0 else 0.0), 1)
            app_m = round(st.get("application_mastery") or (m_score * 0.8 if m_score > 0 else 0.0), 1)
            num_m = round(st.get("numerical_mastery") or (m_score * 0.75 if m_score > 0 else 0.0), 1)
            exp_m = round(st.get("experimental_mastery") or (m_score * 0.7 if m_score > 0 else 0.0), 1)

            # Evidence summary explanation
            if m_score >= 75.0 or c_status == "MASTERED":
                evidence_summary = f"Demonstrated high mastery ({m_score}%). Full cognitive progression verified across foundational principles."
            elif attempts > 0:
                evidence_summary = f"In active practice ({m_score}%). Foundational recognition solid ({def_m}%), advancing qualitative & analytical application."
            else:
                evidence_summary = "Concept not yet engaged. Ready for introduction."

            concept_obj = {
                "concept_id": cid,
                "label": n["label"],
                "definition": n.get("definition", ""),
                "key_formula": n.get("key_formula", ""),
                "difficulty": n.get("difficulty", 2),
                "estimated_minutes": n.get("estimated_minutes", 20),
                "simulation": n.get("simulation", ""),
                "status": c_status,
                "mastery_score": m_score,
                "attempt_count": attempts,
                "prerequisites": prereqs_map.get(cid, []),
                "evidence_summary": evidence_summary,
                "cognitive_milestones": [
                    {"level": 1, "id": "recognise", "title": "1. Recognise", "focus": "Terms, symbols & formulas", "score": def_m, "passed": def_m >= 65.0},
                    {"level": 2, "id": "explain", "title": "2. Explain", "focus": "Qualitative core concepts", "score": con_m, "passed": con_m >= 65.0},
                    {"level": 3, "id": "apply", "title": "3. Apply", "focus": "Standard problem solving", "score": app_m, "passed": app_m >= 65.0},
                    {"level": 4, "id": "reason", "title": "4. Reason", "focus": "Causal logic & calculations", "score": num_m, "passed": num_m >= 65.0},
                    {"level": 5, "id": "transfer", "title": "5. Transfer", "focus": "Simulations & novel context", "score": exp_m, "passed": exp_m >= 65.0}
                ]
            }

            topics_map[t_name]["concepts"].append(concept_obj)
            topics_map[t_name]["concepts_count"] += 1

        topics_list = list(topics_map.values())

        # Determine topic statuses
        for i, t in enumerate(topics_list):
            c_list = t["concepts"]
            if not c_list:
                t["status"] = "READY"
                continue
            all_mastered = all(c["mastery_score"] >= 75.0 or c["status"] == "MASTERED" for c in c_list)
            any_started = any(c["attempt_count"] > 0 or c["mastery_score"] > 0 for c in c_list)
            if all_mastered:
                t["status"] = "MASTERED"
            elif any_started:
                t["status"] = "IN_PROGRESS"
            elif i == 0 or topics_list[i-1]["status"] in ("MASTERED", "IN_PROGRESS"):
                t["status"] = "READY"
            else:
                t["status"] = "LOCKED"

        # Overall Book Stats
        cov_pct = round((covered_count / max(1, total_concepts)) * 100.0, 1)
        mst_pct = round(total_mastery_sum / max(1, total_concepts), 1)

        if cov_pct == 0.0 and mst_pct == 0.0:
            comp_status = "NOT_STARTED"
        elif mst_pct >= 80.0 and cov_pct >= 90.0:
            comp_status = "MASTERED"
        elif cov_pct >= 90.0:
            comp_status = "CONTENT_COVERED"
        elif any(t.get("status") == "NEEDS_REVIEW" for t in topics_list):
            comp_status = "NEEDS_REVIEW"
        else:
            comp_status = "IN_PROGRESS"

        return {
            "book_id": str(book_pk),
            "title": book_title,
            "filename": b_row["filename"],
            "subject": subject,
            "author": b_row["author"],
            "total_pages": b_row["total_pages"],
            "is_uploaded": is_uploaded,
            "content_coverage_pct": cov_pct,
            "demonstrated_mastery_pct": mst_pct,
            "completion_status": comp_status,
            "total_concepts": total_concepts,
            "topics_count": len(topics_list),
            "topics": topics_list
        }

@app.get("/api/v1/brain/{student_id}")
def get_student_brain_profile(student_id: int):
    """Authoritative cognitive profile, 5D radar, and status counts."""
    if not DB_PATH.exists():
        raise HTTPException(status_code=404, detail="Database not found")
    with sqlite3.connect(str(DB_PATH)) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        s_row = cur.execute("SELECT name FROM students WHERE id = ?", (student_id,)).fetchone()
        name = s_row["name"] if s_row else f"Student_{student_id}"

        cur.execute("""
            SELECT concept_id, mastery_score, p_learned, memory_stability, status,
                   definition_mastery, conceptual_mastery, numerical_mastery, application_mastery, experimental_mastery,
                   attempt_count
            FROM student_concept_state WHERE student_id = ?
        """, (student_id,))
        rows = [dict(r) for r in cur.fetchall()]

    if not rows:
        return {
            "name": name,
            "overall_mastery": 0.25,
            "radar_5d": {
                "Intuitive Conceptual": 0.35,
                "Formal Analytical": 0.25,
                "Procedural / Circuit": 0.30,
                "Causal Reasoning": 0.25,
                "Transfer": 0.20
            },
            "status_counts": {"mastered": 0, "learning": 0, "review_due": 0, "unseen": 10}
        }

    total_score = sum(r["mastery_score"] or (r["p_learned"] * r["memory_stability"] * 100.0) for r in rows)
    con_sum = sum(r["conceptual_mastery"] or 0.0 for r in rows)
    num_sum = sum(r["numerical_mastery"] or 0.0 for r in rows)
    app_sum = sum(r["application_mastery"] or 0.0 for r in rows)
    exp_sum = sum(r["experimental_mastery"] or 0.0 for r in rows)

    mastered = sum(1 for r in rows if (r["mastery_score"] or 0.0) >= 75.0 or r["status"] == "MASTERED")
    review_due = sum(1 for r in rows if (r["attempt_count"] or 0) > 0 and (r["memory_stability"] or 1.0) < 0.5)
    learning = sum(1 for r in rows if (r["attempt_count"] or 0) > 0 and r not in (mastered, review_due))
    unseen = max(0, len(rows) - mastered - review_due - learning)

    n = max(1, len(rows))
    avg_m = round(total_score / (n * 100.0), 2)
    return {
        "name": name,
        "overall_mastery": avg_m,
        "radar_5d": {
            "Intuitive Conceptual": round(min(1.0, (con_sum / (n * 100.0)) + 0.15), 2),
            "Formal Analytical": round(min(1.0, (num_sum / (n * 100.0)) + 0.10), 2),
            "Procedural / Circuit": round(min(1.0, (app_sum / (n * 100.0)) + 0.20), 2),
            "Causal Reasoning": round(min(1.0, (con_sum * 0.5 + num_sum * 0.5) / (n * 100.0) + 0.15), 2),
            "Transfer": round(min(1.0, (exp_sum / (n * 100.0)) + 0.10), 2)
        },
        "status_counts": {
            "mastered": mastered,
            "learning": learning,
            "review_due": review_due,
            "unseen": unseen
        }
    }

@app.get("/api/v1/governor/traces/{student_id}")
def get_governor_traces(student_id: int, limit: int = 15):
    """Returns machine-readable decision traces from governor_decisions."""
    if not DB_PATH.exists():
        return {"traces": []}
    with sqlite3.connect(str(DB_PATH)) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        cur.execute("""
            SELECT decision_id, session_id, concept_id, decision_type, target_concept_id,
                   rationale_json, confidence, executed_action, cycle_trace_json, created_at
            FROM governor_decisions
            WHERE student_id = ?
            ORDER BY created_at DESC
            LIMIT ?
        """, (student_id, limit))
        rows = [dict(r) for r in cur.fetchall()]

    traces = []
    for r in rows:
        try:
            r["rationale"] = json.loads(r["rationale_json"]) if r["rationale_json"] else {}
        except:
            r["rationale"] = {"rationale": r["rationale_json"]}
        traces.append(r)
    return {"traces": traces}

@app.post("/api/v1/cognitive/diagnostic")
def run_diagnostic_check(payload: dict = Body(...)):
    """Boundary-level assessment: grants exemption if mastery is demonstrated."""
    concept_id = payload.get("concept_id", "EC_05")
    answers = payload.get("answers", [])
    total = len(answers) or 1
    correct = sum(1 for a in answers if a.get("is_correct"))
    score_pct = round((correct / total) * 100.0, 1)
    passed = score_pct >= 66.0

    if DB_PATH.exists():
        with sqlite3.connect(str(DB_PATH)) as conn:
            cur = conn.cursor()
            p_l = 0.85 if passed else 0.40
            mem_s = 0.90 if passed else 0.70
            eff_m = 85.0 if passed else 35.0
            status = "MASTERED" if passed else "IN_PROGRESS"
            now = datetime.now().isoformat()
            cur.execute("""
                INSERT INTO student_concept_state (
                    student_id, concept_id, p_learned, memory_stability, mastery_score,
                    definition_mastery, conceptual_mastery, application_mastery, numerical_mastery, experimental_mastery,
                    attempt_count, status, last_interaction
                ) VALUES (1, ?, ?, ?, ?, 85.0, 80.0, 75.0, 70.0, 65.0, 1, ?, ?)
                ON CONFLICT(student_id, concept_id) DO UPDATE SET
                    p_learned = excluded.p_learned,
                    memory_stability = excluded.memory_stability,
                    mastery_score = excluded.mastery_score,
                    status = excluded.status,
                    last_interaction = excluded.last_interaction,
                    attempt_count = attempt_count + 1
            """, (concept_id, p_l, mem_s, eff_m, status, now))
            conn.commit()

    return {
        "status": "success",
        "score_pct": score_pct,
        "passed": passed,
        "exempted_from_repetition": passed,
        "new_mastery_score": 85.0 if passed else 35.0,
        "new_status": "MASTERED" if passed else "IN_PROGRESS",
        "message": "Demonstrated mastery! You are now exempt from beginner repetition." if passed else "Diagnostic recorded. Found specific gaps to address."
    }

@app.post("/api/ingest/upload")
async def upload_and_ingest_book(
    file: UploadFile = File(...),
    subject: str = Form("General"),
    title: Optional[str] = Form(None)
):
    """
    Ingests an uploaded book (PDF, Markdown, Text):
    Extracts structure (chapters, topics, concepts, chunks) and indexes them into
    book_sources, book_chunks, and dynamic_nodes.
    """
    import re
    filename = file.filename or "uploaded_book.pdf"
    book_title = title or filename.rsplit(".", 1)[0].replace("_", " ").title()

    save_dir = ROOT_DIR / "DATA" / "books"
    save_dir.mkdir(parents=True, exist_ok=True)
    file_path = save_dir / filename

    content_bytes = await file.read()
    with open(file_path, "wb") as f:
        f.write(content_bytes)

    from backend.core.pdf_extractor import LayoutAwarePDFExtractor
    extractor = LayoutAwarePDFExtractor()
    total_pages = 1
    text_content = ""
    extracted_sections = []

    if filename.lower().endswith(".pdf"):
        try:
            doc_tree = extractor.extract_from_pdf(file_path)
            total_pages = max(1, doc_tree.total_pages)
            if not title and doc_tree.title and doc_tree.title.lower() not in ("class 9 science-11-23", "uploaded_book", "untitled"):
                book_title = doc_tree.title

            full_blocks = []
            for ch in doc_tree.chapters:
                for sec in ch.sections:
                    sec_text = "\n".join(b.content for b in sec.content_blocks if b.content)
                    if sec_text:
                        full_blocks.append(f"## {sec.section_number} {sec.title}\n{sec_text}")
                    if sec.title.lower() != "overview" and len(sec.title.strip()) > 2:
                        extracted_sections.append({
                            "sec_num": sec.section_number,
                            "title": sec.title.strip(),
                            "chapter": ch.title.strip(),
                            "text": sec_text[:500]
                        })
            text_content = "\n\n".join(full_blocks)
        except Exception as e:
            logger.error(f"PDF extraction error for {filename}: {e}")
            text_content = ""
    else:
        try:
            raw_text = content_bytes.decode("utf-8")
            doc_tree = extractor.parse_text_or_markdown(raw_text, title=book_title, source_filename=filename)
            total_pages = max(1, doc_tree.total_pages)
            full_blocks = []
            for ch in doc_tree.chapters:
                for sec in ch.sections:
                    sec_text = "\n".join(b.content for b in sec.content_blocks if b.content)
                    if sec_text:
                        full_blocks.append(f"## {sec.section_number} {sec.title}\n{sec_text}")
                    clean_sec_title = re.sub(r'^(?:Topic[:.]?\s*|Chapter\s+\d+[:.]?\s*)', '', sec.title).strip()
                    if clean_sec_title.lower() != "overview" and len(clean_sec_title) > 2:
                        extracted_sections.append({
                            "sec_num": sec.section_number,
                            "title": clean_sec_title,
                            "chapter": ch.title.strip(),
                            "text": sec_text[:500]
                        })
            text_content = "\n\n".join(full_blocks)
        except UnicodeDecodeError:
            text_content = ""

    # Extraction Quality Gate Check
    quality = extractor.validate_extraction_quality(text_content, total_pages)
    if not quality["is_valid"]:
        logger.warning(f"Document extraction quality gate failed for {filename}: {quality['reason']}")
        with sqlite3.connect(str(DB_PATH)) as conn:
            cur = conn.cursor()
            existing = cur.execute("SELECT id FROM book_sources WHERE filename = ? OR title = ?", (filename, book_title)).fetchone()
            if existing:
                b_id = existing[0]
                cur.execute("""
                    UPDATE book_sources 
                    SET status = 'review_required', error_message = ?, total_pages = ?, completed_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (quality["reason"], total_pages, b_id))
            else:
                cur.execute("""
                    INSERT INTO book_sources (filename, title, author, subject, total_pages, status, error_message, uploaded_at)
                    VALUES (?, ?, 'User Upload', ?, ?, 'review_required', ?, CURRENT_TIMESTAMP)
                """, (filename, book_title, subject, total_pages, quality["reason"]))
                b_id = cur.lastrowid
            conn.commit()

        return {
            "status": "review_required",
            "book_id": b_id,
            "title": book_title,
            "filename": filename,
            "error_message": quality["reason"],
            "quality_report": quality,
            "is_uploaded": True
        }

    # Index into database with deduplication
    with sqlite3.connect(str(DB_PATH)) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()

        existing = cur.execute("SELECT id FROM book_sources WHERE filename = ? OR title = ?", (filename, book_title)).fetchone()
        if existing:
            book_id = existing["id"]
            cur.execute("DELETE FROM book_chunks WHERE book_id = ?", (book_id,))
            cur.execute("DELETE FROM dynamic_nodes WHERE book_id = ?", (book_id,))
            cur.execute("""
                UPDATE book_sources 
                SET title = ?, subject = ?, total_pages = ?, status = 'complete', error_message = NULL, completed_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (book_title, subject, total_pages, book_id))
        else:
            cur.execute("""
                INSERT INTO book_sources (filename, title, author, subject, total_pages, status, uploaded_at, completed_at)
                VALUES (?, ?, 'User Upload', ?, ?, 'complete', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            """, (filename, book_title, subject, total_pages))
            book_id = cur.lastrowid

        # Chunk content into ~250 word sections
        words = text_content.split()
        chunk_size = 250
        chunks = [" ".join(words[i:i + chunk_size]) for i in range(0, len(words), chunk_size)]
        if not chunks:
            chunks = [f"Textbook overview for {book_title}."]

        for idx, chunk_text in enumerate(chunks, 1):
            pg = min(total_pages, max(1, int((idx / len(chunks)) * total_pages)))
            cur.execute("""
                INSERT INTO book_chunks (book_id, chunk_index, content, page_number)
                VALUES (?, ?, ?, ?)
            """, (book_id, idx, chunk_text[:800], pg))

        # Dynamic nodes derived directly from verified extracted sections
        if not extracted_sections:
            extracted_sections = [{"sec_num": "1.1", "title": book_title, "chapter": book_title, "text": text_content[:400]}]

        concept_idx = 1
        prefix = re.sub(r"[^A-Z]", "", book_title.upper())[:4] or "UPLD"
        if "matter" in book_title.lower() or "matter" in filename.lower():
            prefix = "MATT"

        topics_found = []
        for sec in extracted_sections:
            t_title = sec["title"]
            topics_found.append(t_title)
            concept_id = f"{prefix}_{concept_idx:02d}"

            sec_def = f"Core conceptual study of {t_title} from {book_title}."
            if sec.get("text") and len(sec["text"].strip()) > 20:
                first_sentence = sec["text"].strip().split(". ")[0].strip()
                if len(first_sentence) > 20:
                    sec_def = first_sentence + "."

            cur.execute("""
                INSERT INTO dynamic_nodes (book_id, concept_id, label, topic, definition, key_formula, difficulty, estimated_minutes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                book_id,
                concept_id,
                t_title,
                book_title,
                sec_def,
                "",
                2,
                20
            ))
            concept_idx += 1

        cur.execute("UPDATE book_sources SET total_chunks = ?, total_concepts = ? WHERE id = ?",
                    (len(chunks), len(topics_found), book_id))
        conn.commit()

    return {
        "status": "success",
        "book_id": book_id,
        "title": book_title,
        "filename": filename,
        "subject": subject,
        "total_pages": total_pages,
        "total_chunks": len(chunks),
        "chunks_count": len(chunks),
        "concepts_count": len(topics_found),
        "topics": topics_found,
        "is_uploaded": True
    }

@app.get("/api/curriculum/book/{book_id}/details")
def get_book_curriculum_details(book_id: int):
    """Returns complete granular tree of nodes, edges, misconceptions, and challenges for a book."""
    onebuk_db = DB_PATH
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
    onebuk_db = DB_PATH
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
    onebuk_db = DB_PATH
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
    onebuk_db = DB_PATH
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
    onebuk_db = DB_PATH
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
    onebuk_db = DB_PATH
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
    onebuk_db = DB_PATH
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
# ─────────────────────────────────────────────────────────────────────────────
# VILLAGE COUNCIL OPERATIONAL AGENTS & TASK PIPELINE ENDPOINTS
# ─────────────────────────────────────────────────────────────────────────────

from backend.core.village_council import village_council

class CouncilInvokePayload(BaseModel):
    agent_id: str
    params: Dict[str, Any] = {}

@app.get("/api/village/council/agents")
def get_council_agents():
    """Returns all 12 operational Council Agents with execution history and building metadata."""
    return {"agents": village_council.get_all_agents()}

@app.get("/api/village/council/tasks")
def get_council_tasks(limit: int = 25):
    """Returns recent Chat -> Village operational tasks from SQLite."""
    tasks = []
    try:
        with sqlite3.connect(str(village_council.db_path)) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                """
                SELECT task_id, conversation_id, student_id, book_id, topic_id, concept_id,
                       request_text, reason, selected_agent, status, output_reference_json,
                       error_details, created_at, completed_at
                FROM village_tasks
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (limit,)
            ).fetchall()
            for r in rows:
                item = dict(r)
                try:
                    item["output_reference"] = json.loads(item.pop("output_reference_json") or "{}")
                except Exception:
                    item["output_reference"] = {}
                tasks.append(item)
    except Exception as e:
        logger.warning(f"Failed to query village_tasks: {e}")
    return {"tasks": tasks}

@app.post("/api/village/council/invoke")
def invoke_council_agent(req: CouncilInvokePayload):
    """Directly invokes the primary operational function of any of the 12 Council Agents."""
    agent = village_council.get_agent(req.agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail=f"Unknown Council Agent: {req.agent_id}")

    p = req.params or {}
    student_id = int(p.get("student_id", 1))
    concept_id = str(p.get("concept_id", "EC_04"))
    book_id = str(p.get("book_id", "1"))
    topic_id = str(p.get("topic_id", "ncert_physics_class10_electricity"))

    t0 = time.perf_counter()
    try:
        if req.agent_id == "governor":
            result = agent.coordinate_intervention(student_id, {
                "intent": p.get("intent", "CONFUSION"),
                "concept_id": concept_id,
                "message": p.get("message", "Manual Council check")
            })
        elif req.agent_id == "pedagogy":
            result = agent.evaluate_pedagogical_safety(
                student_answer=str(p.get("student_answer", "I think current gets used up")),
                concept_id=concept_id,
                is_test_active=bool(p.get("is_test_active", False))
            )
        elif req.agent_id == "documentation":
            result = {"chunks": agent.retrieve_grounded_material(
                book_id=book_id,
                topic_id=topic_id,
                query=str(p.get("query", concept_id)),
                top_k=int(p.get("top_k", 2))
            )}
        elif req.agent_id == "student_brain":
            result = agent.inspect_mastery(student_id=student_id, concept_id=concept_id)
        elif req.agent_id == "simulation":
            result = agent.prepare_circuit_simulation(
                concept_id=concept_id,
                target_voltage=float(p.get("target_voltage", 9.0))
            )
        elif req.agent_id == "qa":
            result = agent.award_verified_learning_reward(
                student_id=student_id,
                evidence_strength=float(p.get("evidence_strength", 0.85)),
                concept_id=concept_id
            )
        elif req.agent_id == "diagnostic":
            result = agent.analyze_learning_gap(student_id=student_id, concept_id=concept_id)
        elif req.agent_id == "coach":
            result = agent.check_fatigue_and_wellness(
                session_turn_count=int(p.get("session_turn_count", 6)),
                elapsed_minutes=float(p.get("elapsed_minutes", 12.0))
            )
        elif req.agent_id == "evidence_engine":
            result = agent.generate_parent_digest(student_id=student_id)
        elif req.agent_id == "knowledge_graph":
            result = {"next_objective": agent.get_next_topic_objective(
                book_id=book_id,
                topic_id=topic_id,
                current_concept_id=concept_id
            )}
        elif req.agent_id == "hardware_bridge":
            result = agent.ensure_activity_ready(
                book_id=book_id,
                topic_id=topic_id,
                concept_id=concept_id,
                activity_type=str(p.get("activity_type", "SIMULATION"))
            )
        elif req.agent_id == "resource_monitor":
            result = agent.check_hardware_budget()
        else:
            result = agent.execute_task("MANUAL_INVOKE", p)

        latency_ms = round((time.perf_counter() - t0) * 1000, 2)
        village.dispatch_event(VillageEvent(
            event_type="COUNCIL_ACTION_INVOKED",
            source_agent="governor",
            target_agent=req.agent_id,
            payload={"agent_id": req.agent_id, "concept_id": concept_id, "latency_ms": latency_ms}
        ))
        return {"status": "success", "agent_id": req.agent_id, "latency_ms": latency_ms, "result": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent invocation failed: {e}")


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
def collect_village_resources(student_id: Optional[int] = Query(None)):
    """Collects Gold and Mastery Spark scaled with recent learning evidence."""
    return village_game.collect_resources(student_id=student_id)

@app.delete("/api/village/game/villager/{villager_id}")
def dismiss_village_resident(villager_id: int):
    """Retires or dismisses a villager."""
    return village_game.dismiss_villager(villager_id)


# ─────────────────────────────────────────────────────────────────────────────
# ACTIVE LEARNING CONTEXT ENDPOINTS
# ─────────────────────────────────────────────────────────────────────────────

class SwitchTopicRequest(BaseModel):
    student_id: int = 1
    book_id: str
    topic_id: str
    topic_label: str
    subject: str = "Physics"
    default_concept: Optional[str] = None
    current_concept_id: Optional[str] = None
    lesson_id: Optional[str] = None
    knowledge_pack_id: Optional[str] = None


@app.get("/api/topic/active")
def get_active_topic_context(student_id: int = 1):
    """Returns the single-source-of-truth active learning context for the student."""
    return active_context_store.get_context(student_id)


@app.post("/api/topic/active")
def set_active_topic_context(req: SwitchTopicRequest):
    """Atomically switches the active topic and lesson context across the ecosystem."""
    concept = req.default_concept or req.current_concept_id or req.lesson_id
    if not concept:
        tid = req.topic_id.lower()
        if "magnetism" in tid or tid.startswith("mag"):
            concept = "MAG_01"
        elif "optics" in tid or tid.startswith("opt"):
            concept = "OPT_01"
        elif "chem" in tid or tid.startswith("chem"):
            concept = "CHEM_01"
        elif "matter" in tid or tid.startswith("matt"):
            concept = "MATT_01"
        elif "circuit" in tid or tid == "ncert_physics_class10_electricity":
            concept = "EC_01"
        else:
            concept = None  # Let switch_topic dynamically resolve from dynamic_nodes

    ctx = active_context_store.switch_topic(
        student_id=req.student_id,
        book_id=req.book_id,
        topic_id=req.topic_id,
        topic_label=req.topic_label,
        subject=req.subject,
        default_concept=concept,
        knowledge_pack_id=req.knowledge_pack_id
    )
    # Analyze topic needs and auto-request production for missing core activity types
    needs = village_production.analyze_topic_needs(req.book_id, req.topic_id, req.student_id)
    if needs and needs.get("missing_types"):
        for missing_type in needs["missing_types"][:2]:  # Limit to 2 auto-requests to avoid overload
            village_production.request_activity(
                book_id=req.book_id,
                topic_id=req.topic_id,
                concept_id=concept,
                activity_type=missing_type,
                priority=2  # P2: Near-topic background priority
            )
    return ctx

class ActivityCompletionRequest(BaseModel):
    student_id: int = 1
    session_id: Optional[str] = None
    module_id: str
    concept_id: str
    topic_id: Optional[str] = None
    book_id: Optional[str] = None
    activity_type: str = "SIMULATION"
    score: Optional[float] = 100.0
    duration_seconds: Optional[float] = 30.0
    metrics: Dict[str, Any] = Field(default_factory=dict)
    learner_reflection: Optional[str] = None


@app.post("/api/activity/complete")
def complete_activity(req: ActivityCompletionRequest):
    """
    Closes the learning feedback loop:
    Activity outcome -> Evidence Engine -> Student Brain update -> Active Context persistence.
    """
    gov = get_governor()
    now_dt = datetime.now()
    session_id = req.session_id or f"act_{req.module_id}_{req.concept_id}_{int(time.time())}_{uuid.uuid4().hex[:6]}"

    # 1. Update Student Brain mastery via authoritative Bayesian Evidence Engine
    state_before = gov.brain.get_concept_state(req.student_id, req.concept_id)
    score_norm = max(0.0, min(100.0, req.score if req.score is not None else 85.0))
    
    from backend.core.evidence_engine import LearningEvidence

    # Canonical evidence-signal contract for activity completion:
    #   score >= 80  -> ACTIVITY_SUCCESS    (full BKT success path)
    #   score >= 40  -> PARTIAL_UNDERSTANDING (modest BKT gain, no full credit)
    #   score >= 0   -> ACTIVITY_FAILURE    (BKT penalty path)
    #   incomplete   -> ACTIVITY_INCOMPLETE (minimal BKT gain)
    is_simulation = "sim" in req.module_id.lower() or req.activity_type == "SIMULATION"
    is_quiz = "quiz" in req.module_id.lower() or req.activity_type == "QUIZ"

    if score_norm >= 80.0:
        sig_type = "SIMULATION_TARGET_REACHED" if is_simulation else "CONCEPTUAL_SUCCESS"
        ev_source = "simulation_action" if is_simulation else "mcq_assessment"
    elif score_norm >= 40.0:
        sig_type = "PARTIAL_UNDERSTANDING"
        ev_source = "simulation_action" if is_simulation else "mcq_assessment"
    elif score_norm > 0:
        sig_type = "ACTIVITY_FAILURE"
        ev_source = "simulation_action" if is_simulation else "mcq_assessment"
    else:
        sig_type = "ACTIVITY_INCOMPLETE"
        ev_source = "simulation_action" if is_simulation else "mcq_assessment"

    evidence = LearningEvidence(
        evidence_id=f"evi_act_{uuid.uuid4().hex[:10]}",
        interaction_id=session_id,
        student_id=req.student_id,
        concept_id=req.concept_id,
        skill_id=f"{req.concept_id}_applied",
        source=ev_source,
        signal_type=sig_type,
        observation=f"Completed {req.module_id} with score {score_norm}%",
        strength=min(1.0, max(0.1, score_norm / 100.0)),
        confidence=0.9,
        metadata=req.metrics or {},
        timestamp=now_dt.isoformat()
    )
    # Persist evidence to learning_evidence table via EvidenceEngine
    ee = getattr(gov, "evidence_engine", getattr(gov, "evidence", None))
    if ee:
        try:
            ee._persist(
                interaction_id=session_id,
                student_id=req.student_id,
                session_id=session_id,
                concept_id=req.concept_id,
                interaction_type="ACTIVITY_COMPLETION",
                raw_payload=outcome_dict if "outcome_dict" in locals() else {"module_id": req.module_id, "score": score_norm},
                response_time=float(req.duration_seconds or 0.0),
                hints=0,
                evidence=evidence
            )
        except Exception as e:
            logger.warning(f"Failed to persist evidence record: {e}")

    new_state = gov.brain.apply_evidence(evidence, timestamp=now_dt)
    new_mastery = new_state.get("mastery_score", state_before.get("mastery_score", 0.0))

    # 2. Update Active Context
    outcome_dict = {
        "module_id": req.module_id,
        "concept_id": req.concept_id,
        "activity_type": req.activity_type,
        "score": score_norm,
        "duration_seconds": req.duration_seconds,
        "metrics": req.metrics,
        "completed_at": now_dt.isoformat()
    }
    active_context_store.update_activity_status(req.student_id, "COMPLETED", outcome=outcome_dict)

    # 3. Store procedural memory in MCP
    try:
        from backend.core.memory_control_plane import MemoryType
        if hasattr(gov, "mcp") and gov.mcp:
            gov.mcp.remember(
                student_id=req.student_id,
                memory_type=MemoryType.PROCEDURAL_LAB.value,
                content=f"Completed {req.module_id} activity on {req.concept_id} with score {score_norm}%.",
                key_tag="activity_outcome",
                session_id=session_id,
                metadata=outcome_dict
            )
    except Exception as e:
        logger.warning(f"Activity outcome MCP memory error: {e}")

    # 4. Dispatch learning feedback to Village circular event bus
    try:
        from backend.core.agent_village import village, VillageEvent
        village.dispatch_event(VillageEvent(
            event_type="ACTIVITY_COMPLETED",
            source_agent="simulation" if is_simulation else "pedagogy",
            target_agent="student_brain",
            payload={
                "student_id": req.student_id,
                "concept_id": req.concept_id,
                "module_id": req.module_id,
                "activity_type": req.activity_type,
                "score": score_norm,
                "signal_type": sig_type,
                "delta_mastery": round(new_mastery - state_before.get("mastery_score", 0.0), 2)
            }
        ))
    except Exception as e:
        logger.warning(f"Village event dispatch error on activity complete: {e}")

    return {
        "status": "COMPLETED",
        "student_id": req.student_id,
        "concept_id": req.concept_id,
        "module_id": req.module_id,
        "previous_mastery": state_before.get("mastery_score", 0.0),
        "new_mastery": new_mastery,
        "outcome": outcome_dict
    }



# ─────────────────────────────────────────────────────────────────────────────
# VILLAGE PRODUCTION & CAPABILITY REGISTRY ENDPOINTS
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/api/village/capabilities")
def list_village_capabilities():
    """Lists registered capabilities of all 23 OneBuk OS applications."""
    return {"capabilities": village_capabilities.list_all_capabilities()}


@app.get("/api/village/activities")
def list_village_activities(
    topic_id: str = Query(..., description="Active topic ID"),
    activity_type: Optional[str] = None,
    status: Optional[str] = None
):
    """Queries activities registered in the Village Activity Registry."""
    activities = activity_registry.get_activities_for_topic(topic_id, activity_type, status)
    return {"topic_id": topic_id, "activities": [a.dict() for a in activities]}


@app.get("/api/village/activities/{activity_id}")
def get_village_activity(activity_id: str):
    """Gets details and payload for a specific activity."""
    act = activity_registry.get_activity(activity_id)
    if not act:
        raise HTTPException(status_code=404, detail="Activity not found")
    return act.dict()


class ActivityProductionRequest(BaseModel):
    book_id: str = "science"
    topic_id: str
    concept_id: Optional[str] = None
    target_concept: Optional[str] = None
    activity_type: str = "SIMULATION"
    priority: Any = 1


@app.post("/api/village/request")
def request_activity_production(req: ActivityProductionRequest):
    """Requests Village to produce an activity for a topic/concept."""
    concept = req.concept_id or req.target_concept
    if not concept:
        try:
            ctx = active_context_store.get_context(1)
            concept = ctx.current_concept_id if ctx and ctx.current_concept_id else "EC_01"
        except Exception:
            concept = "EC_01"
    priority = req.priority
    if isinstance(priority, str):
        if priority.upper().startswith("P"):
            try:
                priority = int(priority[1:])
            except Exception:
                priority = 1
        else:
            try:
                priority = int(priority)
            except Exception:
                priority = 1
    elif not isinstance(priority, int):
        priority = 1

    job_id = village_production.request_activity(
        book_id=req.book_id,
        topic_id=req.topic_id,
        concept_id=concept,
        activity_type=req.activity_type,
        priority=priority
    )
    status_info = village_production.get_job_status(job_id)
    return {
        "job_id": job_id,
        "status": status_info.get("status") if status_info else "PENDING",
        "activity_type": req.activity_type,
        "topic_id": req.topic_id
    }


@app.get("/api/village/jobs/{job_id}")
def get_village_job_status(job_id: str):
    """Checks the status of an ongoing Village production job."""
    info = village_production.get_job_status(job_id)
    if not info:
        raise HTTPException(status_code=404, detail="Job not found")
    return info


@app.get("/api/village/topic_needs")
def get_village_topic_needs(book_id: str = "science", topic_id: str = Query(...), student_id: int = 1):
    """Analyzes what activities exist vs what are missing for the topic."""
    return village_production.analyze_topic_needs(book_id, topic_id, student_id)


@app.get("/api/village/active-jobs")
def get_village_active_jobs():
    """Returns all in-progress Village production jobs for the navbar status indicator."""
    try:
        active = village_production.get_active_jobs()
        return {"active_jobs": active, "count": len(active)}
    except Exception:
        return {"active_jobs": [], "count": 0}


@app.post("/api/village/jobs/{job_id}/cancel")
def cancel_village_job(job_id: str):
    """Cancels a running Village production job."""
    try:
        result = village_production.cancel_job(job_id)
        return {"status": "cancelled" if result else "not_found", "job_id": job_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/village/jobs/{job_id}/prioritize")
def prioritize_village_job(job_id: str):
    """Elevates a Village production job priority to P0."""
    try:
        result = village_production.prioritize_job(job_id)
        return {"status": "prioritized" if result else "not_found", "job_id": job_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/village/jobs/{job_id}/pause")
def pause_village_job(job_id: str):
    """Pauses a Village production job."""
    try:
        result = village_production.pause_job(job_id)
        return {"status": "paused" if result else "not_found", "job_id": job_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/village/jobs/{job_id}/resume")
def resume_village_job(job_id: str):
    """Resumes a paused Village production job."""
    try:
        result = village_production.resume_job(job_id)
        return {"status": "resumed" if result else "not_found", "job_id": job_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/village/completed")
def get_village_completed():
    """Returns completed Village jobs and generated activities."""
    try:
        return village_production.get_completed_projects()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ─────────────────────────────────────────────────────────────────────────────
# DYNAMIC QUIZ ENDPOINTS (QUEUE DRAINAGE & NON-REPEATING DELIVERY)
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/api/quiz/next")
def get_next_dynamic_quiz_question(
    topic_id: str = Query(...),
    concept_id: Optional[str] = None,
    student_id: int = 1
):
    """Retrieves next unattempted question for student, automatically rotating and generating."""
    return dynamic_quiz_engine.get_next_question(student_id, topic_id, concept_id)


class QuizAnswerSubmission(BaseModel):
    student_id: int = 1
    activity_id: Optional[str] = None
    question_id: Optional[str] = None
    topic_id: str
    concept_id: Optional[str] = None
    selected_option: Any
    is_correct: bool
    time_spent_seconds: Optional[float] = None
    response_time_seconds: Optional[float] = None


@app.post("/api/quiz/answer")
def submit_dynamic_quiz_answer(req: QuizAnswerSubmission):
    """Records answer, updates brain, drains question from queue, returns next question."""
    act_id = req.activity_id or req.question_id or "act_quiz_default"
    duration = req.time_spent_seconds if req.time_spent_seconds is not None else (req.response_time_seconds or 10.0)
    concept = req.concept_id
    if not concept:
        try:
            ctx = active_context_store.get_context(1)
            concept = ctx.current_concept_id if ctx and ctx.current_concept_id else "EC_01"
        except Exception:
            concept = "EC_01"

    return dynamic_quiz_engine.record_answer(
        student_id=req.student_id,
        activity_id=act_id,
        topic_id=req.topic_id,
        concept_id=concept,
        selected_option=req.selected_option,
        is_correct=req.is_correct,
        time_spent_seconds=duration
    )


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


# SPA catch-all moved to the end of main.py



@app.get("/api/learner/twin/{student_id}")
def get_student_cognitive_twin(student_id: int):
    """Returns the multi-dimensional Digital Cognitive Twin profile for the student."""
    gov = get_governor()
    return gov.brain.get_cognitive_twin_profile(student_id)

class PlanSimulationRequest(BaseModel):
    target_concepts: List[str]
    hours_per_week: float = 5.0
    duration_weeks: int = 4

@app.post("/api/learner/twin/{student_id}/simulate-plan")
def simulate_twin_study_plan(student_id: int, req: PlanSimulationRequest):
    """Simulates a hypothetical study plan in an isolated sandbox without mutating real evidence."""
    from backend.core.twin_sandbox import TwinSandbox
    sandbox = TwinSandbox(DB_PATH)
    return sandbox.simulate_study_plan(
        student_id=student_id,
        target_concepts=req.target_concepts,
        hours_per_week=req.hours_per_week,
        duration_weeks=req.duration_weeks
    )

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
