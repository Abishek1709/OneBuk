from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from database import get_db
from routes.auth import get_current_student
from models.misconception_engine import MisconceptionEngine
import json, aiosqlite

router = APIRouter(prefix="/api/diagnostic", tags=["diagnostic"])
engine = MisconceptionEngine()

class DiagnosticSubmit(BaseModel):
    answers: dict[str, str]   # {misconception_id: option_letter}


@router.get("/questions")
async def get_questions():
    """Return the 20 diagnostic questions (no answers included)."""
    return {"questions": engine.get_diagnostic_questions()}


@router.post("/submit")
async def submit_diagnostic(
    req: DiagnosticSubmit,
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db),
):
    belief_map = engine.evaluate_diagnostic(req.answers)

    # Store diagnostic run
    await db.execute(
        "INSERT INTO diagnostic_runs (student_id, answers) VALUES (?, ?)",
        (student_id, json.dumps(req.answers))
    )

    # Upsert belief map
    for mid, strength in belief_map.items():
        await db.execute("""
            INSERT INTO belief_map (student_id, misconception_id, belief_strength)
            VALUES (?, ?, ?)
            ON CONFLICT(student_id, misconception_id)
            DO UPDATE SET belief_strength = excluded.belief_strength
        """, (student_id, mid, strength))

    await db.commit()

    active = engine.get_active_misconceptions(belief_map)
    return {
        "belief_map": belief_map,
        "active_misconceptions": len(active),
        "misconception_summary": [
            {"id": m["id"], "statement": m["statement"], "topic": m["topic"]}
            for m in active
        ],
    }


@router.get("/belief-map")
async def get_belief_map(
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db),
):
    cursor = await db.execute(
        "SELECT misconception_id, belief_strength FROM belief_map WHERE student_id = ?",
        (student_id,)
    )
    rows = await cursor.fetchall()
    if not rows:
        return {"belief_map": {}, "has_diagnostic": False}

    belief_map = {r["misconception_id"]: r["belief_strength"] for r in rows}
    active = engine.get_active_misconceptions(belief_map)
    return {
        "belief_map": belief_map,
        "has_diagnostic": True,
        "active_misconceptions": active,
    }
