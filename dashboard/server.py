"""
OneBuk Mission Control Dashboard — FastAPI Server
===================================================
Serves the dashboard SPA and REST API for Pi telemetry,
task management, QA tickets, and meeting logs.

Usage:
    python server.py
    # Opens at http://localhost:8501
"""

import sys
import re
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import database as db
import pi_telemetry

# Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
logger = logging.getLogger("dashboard")

# Paths
DASHBOARD_DIR = Path(__file__).parent
STATIC_DIR = DASHBOARD_DIR / "static"
ONEBUK_ROOT = DASHBOARD_DIR.parent
REPORTS_DIR = ONEBUK_ROOT / "docs" / "reports"
REPORT_REGISTRY = REPORTS_DIR / "REPORT_REGISTRY.md"

# ─────────────────────────────────────────────────────────────────────────────
# PYDANTIC MODELS
# ─────────────────────────────────────────────────────────────────────────────

class TaskCreate(BaseModel):
    title: str
    description: str = ""
    assignee: str = "Unassigned"
    status: str = "TODO"
    priority: str = "MEDIUM"
    meeting_id: Optional[int] = None

class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    assignee: Optional[str] = None
    status: Optional[str] = None
    priority: Optional[str] = None
    meeting_id: Optional[int] = None

class TicketCreate(BaseModel):
    title: str
    description: str = ""
    reported_by: str = "QA Team"
    assigned_to: str = ""
    severity: str = "MEDIUM"
    status: str = "OPEN"
    category: str = "BUG"
    resolution: str = ""

class TicketUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    reported_by: Optional[str] = None
    assigned_to: Optional[str] = None
    severity: Optional[str] = None
    status: Optional[str] = None
    category: Optional[str] = None
    resolution: Optional[str] = None

class MeetingCreate(BaseModel):
    title: str
    date: str
    attendees: str = ""
    agenda: str = ""
    decisions: str = ""


# ─────────────────────────────────────────────────────────────────────────────
# APP LIFECYCLE
# ─────────────────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: init DB + start telemetry poller. Shutdown: stop poller."""
    logger.info("Initializing dashboard database...")
    await db.init_db()
    logger.info("Starting Pi telemetry poller...")
    pi_telemetry.start_poller()
    logger.info("Dashboard ready at http://localhost:8501")
    yield
    pi_telemetry.stop_poller()
    logger.info("Dashboard shut down.")


app = FastAPI(
    title="OneBuk Mission Control",
    description="Real-time dashboard for the OneBuk / IAECLS Agent Village",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─────────────────────────────────────────────────────────────────────────────
# PI TELEMETRY ENDPOINTS
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/api/pi/status")
async def pi_status():
    """Quick Pi connection status check."""
    return pi_telemetry.get_cached_status()


@app.get("/api/pi/telemetry")
async def pi_telemetry_endpoint():
    """Full Pi hardware telemetry (cached, updated every 15s)."""
    return pi_telemetry.get_cached_telemetry()


@app.post("/api/pi/refresh")
async def pi_refresh():
    """Force an immediate telemetry poll."""
    result = await pi_telemetry.poll_once()
    return result.to_dict()


# ─────────────────────────────────────────────────────────────────────────────
# TASK ENDPOINTS
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/api/tasks")
async def list_tasks(
    status: Optional[str] = Query(None),
    assignee: Optional[str] = Query(None),
    priority: Optional[str] = Query(None),
):
    """List tasks with optional filters."""
    return await db.get_tasks(status=status, assignee=assignee, priority=priority)


@app.post("/api/tasks")
async def create_task(task: TaskCreate):
    """Create a new task."""
    return await db.create_task(task.model_dump())


@app.put("/api/tasks/{task_id}")
async def update_task(task_id: int, task: TaskUpdate):
    """Update an existing task."""
    data = {k: v for k, v in task.model_dump().items() if v is not None}
    result = await db.update_task(task_id, data)
    if result is None:
        raise HTTPException(status_code=404, detail=f"Task {task_id} not found")
    return result


@app.delete("/api/tasks/{task_id}")
async def delete_task(task_id: int):
    """Delete a task."""
    success = await db.delete_task(task_id)
    if not success:
        raise HTTPException(status_code=404, detail=f"Task {task_id} not found")
    return {"deleted": True, "id": task_id}


# ─────────────────────────────────────────────────────────────────────────────
# TICKET ENDPOINTS
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/api/tickets")
async def list_tickets(
    status: Optional[str] = Query(None),
    severity: Optional[str] = Query(None),
):
    """List QA tickets with optional filters."""
    return await db.get_tickets(status=status, severity=severity)


@app.post("/api/tickets")
async def create_ticket(ticket: TicketCreate):
    """Create a new QA ticket."""
    return await db.create_ticket(ticket.model_dump())


@app.put("/api/tickets/{ticket_id}")
async def update_ticket(ticket_id: int, ticket: TicketUpdate):
    """Update an existing QA ticket."""
    data = {k: v for k, v in ticket.model_dump().items() if v is not None}
    result = await db.update_ticket(ticket_id, data)
    if result is None:
        raise HTTPException(status_code=404, detail=f"Ticket {ticket_id} not found")
    return result


@app.delete("/api/tickets/{ticket_id}")
async def delete_ticket(ticket_id: int):
    """Delete a QA ticket."""
    success = await db.delete_ticket(ticket_id)
    if not success:
        raise HTTPException(status_code=404, detail=f"Ticket {ticket_id} not found")
    return {"deleted": True, "id": ticket_id}


# ─────────────────────────────────────────────────────────────────────────────
# MEETING ENDPOINTS
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/api/meetings")
async def list_meetings():
    """List all meetings."""
    return await db.get_meetings()


@app.post("/api/meetings")
async def create_meeting(meeting: MeetingCreate):
    """Log a new meeting."""
    return await db.create_meeting(meeting.model_dump())


# ─────────────────────────────────────────────────────────────────────────────
# ENGINEERING REPORTS (parsed from REPORT_REGISTRY.md)
# ─────────────────────────────────────────────────────────────────────────────

def _parse_report_registry() -> List[Dict[str, str]]:
    """Parse the Master Report Index table from REPORT_REGISTRY.md."""
    if not REPORT_REGISTRY.exists():
        return []

    content = REPORT_REGISTRY.read_text(encoding="utf-8")
    reports = []

    # Find table rows (skip header and separator)
    in_table = False
    header_seen = False
    for line in content.splitlines():
        stripped = line.strip()
        if stripped.startswith("| Report ID"):
            in_table = True
            header_seen = False
            continue
        if in_table and stripped.startswith("|---"):
            header_seen = True
            continue
        if in_table and header_seen and stripped.startswith("|"):
            cells = [c.strip() for c in stripped.split("|")]
            cells = [c for c in cells if c]  # remove empty from leading/trailing |
            if len(cells) >= 6:
                # Strip markdown formatting
                verdict = cells[5]
                # Remove ** and emoji
                verdict = re.sub(r"\*\*", "", verdict)
                verdict = verdict.strip()

                reports.append({
                    "report_id": cells[0].strip("`"),
                    "date": cells[1],
                    "title": cells[2],
                    "author": cells[3],
                    "category": cells[4],
                    "verdict": verdict,
                })
        elif in_table and header_seen and not stripped.startswith("|"):
            in_table = False

    return reports


@app.get("/api/reports")
async def list_reports():
    """List engineering reports from REPORT_REGISTRY.md."""
    return _parse_report_registry()


# ─────────────────────────────────────────────────────────────────────────────
# AGENT VILLAGE TEAMS (static reference data)
# ─────────────────────────────────────────────────────────────────────────────

AGENT_TEAMS = [
    {"id": "governor", "name": "Governor", "color": "#e74c3c"},
    {"id": "evidence_engine", "name": "Evidence Engine", "color": "#3498db"},
    {"id": "student_brain", "name": "Student Brain", "color": "#9b59b6"},
    {"id": "knowledge_graph", "name": "Knowledge Graph", "color": "#2ecc71"},
    {"id": "diagnostic", "name": "Diagnostic", "color": "#e67e22"},
    {"id": "pedagogy", "name": "Pedagogy", "color": "#1abc9c"},
    {"id": "coach", "name": "Coach", "color": "#f39c12"},
    {"id": "simulation", "name": "Simulation", "color": "#00bcd4"},
    {"id": "hardware_bridge", "name": "Hardware Bridge", "color": "#795548"},
    {"id": "resource_monitor", "name": "Resource Monitor", "color": "#607d8b"},
    {"id": "documentation", "name": "Documentation & Compliance", "color": "#ff5722"},
    {"id": "qa", "name": "QA Team", "color": "#c0392b"},
]


@app.get("/api/teams")
async def list_teams():
    """List Agent Village teams (for assignment dropdowns)."""
    return AGENT_TEAMS


# ─────────────────────────────────────────────────────────────────────────────
# STATIC FILES & SPA ROUTING
# ─────────────────────────────────────────────────────────────────────────────

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
async def serve_root():
    """Serve the dashboard SPA."""
    index = STATIC_DIR / "index.html"
    if index.exists():
        return FileResponse(str(index))
    return {"message": "OneBuk Mission Control — static/index.html not found"}


# ─────────────────────────────────────────────────────────────────────────────
# MAIN ENTRY POINT
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    port = 8501
    logger.info(f"Starting OneBuk Mission Control Dashboard on port {port}...")
    uvicorn.run(
        "server:app",
        host="0.0.0.0",
        port=port,
        reload=False,
        log_level="info",
    )
