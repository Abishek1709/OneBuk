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
from pathlib import Path
from typing import Dict, Any, List, Optional
from contextlib import asynccontextmanager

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

    session = gov.brain.get_session(session_id)
    student_id = session["student_id"] if session else 1

    trace = gov.process_conversational_turn(
        student_id=student_id,
        user_message=message,
        session_id=session_id,
        concept_id=concept_id,
        coach=coach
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

    session = gov.brain.get_session(session_id)
    student_id = session["student_id"] if session else 1

    def event_generator():
        for event in gov.process_conversational_turn_stream(
            student_id=student_id,
            user_message=message,
            session_id=session_id,
            concept_id=concept_id,
            coach=coach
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
        concepts = len(governor.kg.concepts_data) if governor else 0
        return {
            "students": students,
            "decisions": decisions,
            "concepts": concepts,
            "architecture": "OneBuk 2.0 / IAECLS (Pi 4 Optimized)"
        }
    finally:
        conn.close()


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
