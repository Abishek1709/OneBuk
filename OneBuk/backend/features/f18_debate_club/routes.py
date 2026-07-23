from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
import logging
from typing import List

from database import get_db
from routes.auth import get_current_student
from .debate_engine import DebateEngine

logger = logging.getLogger("onebuk.features.f18.routes")

router = APIRouter(prefix="/api/debate", tags=["F18 Debate Club"])
debate_engine = DebateEngine()

class StartDebateRequest(BaseModel):
    concept_id: str

class RespondDebateRequest(BaseModel):
    ai_argument: str
    win_criteria: List[str]
    student_argument: str

@router.post("/start")
async def start_debate(req: StartDebateRequest, db = Depends(get_db), student = Depends(get_current_student)):
    """Starts a debate session for a concept."""
    try:
        debate = await debate_engine.start_debate(db, req.concept_id)
        return {"status": "success", "debate": debate}
    except Exception as e:
        logger.error(f"Error starting debate: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/respond")
async def respond_debate(req: RespondDebateRequest, db = Depends(get_db), student = Depends(get_current_student)):
    """Submits student response for AI evaluation."""
    try:
        evaluation = await debate_engine.evaluate_argument(
            req.ai_argument,
            req.win_criteria,
            req.student_argument
        )
        return {"status": "success", "evaluation": evaluation}
    except Exception as e:
        logger.error(f"Error evaluating debate: {e}")
        raise HTTPException(status_code=500, detail=str(e))
