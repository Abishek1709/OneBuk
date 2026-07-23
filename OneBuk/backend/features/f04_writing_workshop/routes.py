from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
import logging

from database import get_db
from routes.auth import get_current_student
from .answer_coach import AnswerCoach

logger = logging.getLogger("onebuk.features.f04.routes")

router = APIRouter(prefix="/api/writing", tags=["F04 Writing Workshop"])
coach = AnswerCoach()

class GradeRequest(BaseModel):
    concept_id: str
    student_answer: str

@router.get("/model-answer/{concept_id}")
async def get_model_answer(concept_id: str, db = Depends(get_db), student = Depends(get_current_student)):
    """Generates a model answer for the given concept."""
    try:
        result = await coach.generate_model_answer(db, concept_id)
        return {"status": "success", "data": result}
    except Exception as e:
        logger.error(f"Error generating model answer: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/grade")
async def grade_answer(req: GradeRequest, db = Depends(get_db), student = Depends(get_current_student)):
    """Grades a student's written answer for a concept."""
    try:
        result = await coach.grade_answer(db, req.concept_id, req.student_answer)
        return {"status": "success", "data": result}
    except Exception as e:
        logger.error(f"Error grading answer: {e}")
        raise HTTPException(status_code=500, detail=str(e))
