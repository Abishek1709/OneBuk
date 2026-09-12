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
import psutil
import platform
import asyncio
from pathlib import Path
from typing import Dict, Any, List, Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

# Ensure root is in python path
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.core.governor import Governor
from backend.core.coach_service import CoachService
from backend.core.pedagogy_engine import PedagogicalDirective
from backend.core.hardware_bridge import default_bridge, HardwareBridge

DB_PATH = ROOT_DIR / "DATABASE" / "onebuk.db"

governor: Optional[Governor] = None
coach_service: Optional[CoachService] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global governor, coach_service
    governor = Governor(db_path=DB_PATH)
    coach_service = CoachService()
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
        target_current=req.target_current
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
        student_answer="simulation_canvas"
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
    across all concepts in the knowledge graph.
    """
    global governor
    if not governor:
        governor = Governor(db_path=DB_PATH)

    all_concepts = governor.kg.get_all_concepts()
    brain_state = {}

    for cid in all_concepts:
        state = governor.brain.get_concept_state(student_id, cid)
        state["micro_skills"] = governor.brain.get_micro_skills(student_id, cid)
        brain_state[cid] = state

    return {
        "student_id": student_id,
        "concepts": brain_state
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
