from fastapi import APIRouter, Depends, HTTPException
from database import get_db
from routes.auth import get_current_student
import aiosqlite
import json
import logging
from features.f03_simulation_lab.sim_generator import SimGenerator

router = APIRouter(prefix="/api/simulation", tags=["simulation"])
logger = logging.getLogger("onebuk.features.f03.routes")
generator = SimGenerator()

@router.get("/{concept_id}")
async def get_simulation_schema(
    concept_id: str, 
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db)
):
    """
    Returns the simulation schema for a concept. 
    In a full implementation, we'd cache this in the DB.
    For now, we generate it on-the-fly or return a saved one if we had a table.
    """
    # Check if we already generated it (assuming we add a column or table later)
    # For now, just generate it on demand.
    logger.info(f"Generating simulation for concept: {concept_id}")
    schema = await generator.generate_schema(db, concept_id)
    return schema

@router.post("/{concept_id}/event")
async def record_sim_event(
    concept_id: str, 
    event_data: dict, 
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db)
):
    """
    Record an interaction event in a simulation (e.g., student changed gravity).
    This maps to the mastery tracker.
    """
    logger.info(f"Student {student_id} interacted with {concept_id}: {event_data}")
    # Later: Update Learner Narrative or Mastery based on successful experiments
    return {"status": "recorded"}
