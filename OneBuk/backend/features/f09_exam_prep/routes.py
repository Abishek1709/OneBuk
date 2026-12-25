from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel
import logging
from typing import List, Dict, Any

from database import get_db
from routes.auth import get_current_student
from .paper_generator import PaperGenerator
from .evaluator import ExamEvaluator

logger = logging.getLogger("onebuk.features.f09.routes")

router = APIRouter(prefix="/api/exam", tags=["F09 Exam Prep"])
generator = PaperGenerator()
evaluator = ExamEvaluator()

class GeneratePaperRequest(BaseModel):
    book_id: int
    paper_type: str = "quick_10"
    concept_ids: List[str] = []

class AnswerItem(BaseModel):
    id: int # The dynamic_challenges ID
    challenge_id: str
    concept_id: str
    answer: str
    time_spent_sec: int = 0

class SubmitAttemptRequest(BaseModel):
    paper_id: int
    time_taken_sec: int
    answers: List[AnswerItem]

@router.post("/generate")
async def generate_exam(req: GeneratePaperRequest, db = Depends(get_db), student = Depends(get_current_student)):
    """Generates a new exam paper based on type and book."""
    try:
        paper = await generator.generate_paper(
            db=db,
            student_id=student['id'] if isinstance(student, dict) else int(student) if isinstance(student, dict) else int(student),
            book_id=req.book_id,
            paper_type=req.paper_type,
            concept_ids=req.concept_ids
        )
        return {"status": "success", "paper": paper}
    except Exception as e:
        logger.error(f"Error generating paper: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/paper/{paper_id}")
async def get_paper(paper_id: int, db = Depends(get_db), student = Depends(get_current_student)):
    """Retrieves a previously generated exam paper."""
    paper = await generator.get_paper(db, paper_id)
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    student_id = student['id'] if isinstance(student, dict) else int(student)
    if paper['student_id'] != student_id:
        raise HTTPException(status_code=403, detail="Not authorized to view this paper")
    return {"status": "success", "paper": paper}

@router.post("/submit")
async def submit_exam(req: SubmitAttemptRequest, db = Depends(get_db), student = Depends(get_current_student)):
    """Submits an exam attempt for evaluation."""
    try:
        # Convert Pydantic models to dicts for the evaluator
        attempt_data = req.model_dump()
        result = await evaluator.evaluate_attempt(
            db=db,
            attempt_data=attempt_data,
            student_id=student['id'] if isinstance(student, dict) else int(student)
        )
        return {"status": "success", "result": result}
    except Exception as e:
        logger.error(f"Error evaluating exam: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/results/{attempt_id}")
async def get_exam_results(attempt_id: int, db = Depends(get_db), student = Depends(get_current_student)):
    """Retrieves the results of a specific exam attempt."""
    attempt = await evaluator.get_attempt(db, attempt_id)
    if not attempt:
        raise HTTPException(status_code=404, detail="Attempt not found")
    if attempt['student_id'] != student['id']:
        raise HTTPException(status_code=403, detail="Not authorized to view these results")
    return {"status": "success", "results": attempt}
