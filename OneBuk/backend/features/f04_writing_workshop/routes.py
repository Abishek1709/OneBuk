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
    """Grades a student's written answer for a concept and updates BKT mastery."""
    try:
        result = await coach.grade_answer(db, req.concept_id, req.student_answer)
        
        # BKT and Learning Evidence Integration
        try:
            from backend.core.student_brain import StudentBrain
            from backend.core.evidence_engine import EvidenceEngine, LearningEvidence
            from backend.core.agent_village import village, VillageEvent
            import uuid

            sb = StudentBrain(Path("DATABASE/onebuk.db"))
            ee = EvidenceEngine(Path("DATABASE/onebuk.db"))
            total = float(result.get("total", 0))
            max_total = float(result.get("max_total", 20) or 20)
            score_norm = total / max_total
            sig = "CONCEPTUAL_SUCCESS" if score_norm >= 0.70 else ("PARTIAL_UNDERSTANDING" if score_norm >= 0.40 else "ACTIVITY_FAILURE")
            sid = student.get("id", 1) if isinstance(student, dict) else 1

            evidence = LearningEvidence(
                interaction_id=f"write_{uuid.uuid4().hex[:8]}",
                student_id=sid,
                concept_id=req.concept_id,
                signal_type=sig,
                source="writing_workshop",
                strength=1.0,
                confidence=0.85,
                observation=f"Writing Workshop submission for {req.concept_id}: score={total}/{max_total}",
                metadata={"scores": result.get("scores", {}), "score_norm": score_norm}
            )
            bkt_res = sb.apply_evidence(evidence)
            ee._persist(evidence)

            village.dispatch_event(VillageEvent(
                event_type="ACTIVITY_COMPLETED",
                source_agent="writing_workshop",
                target_agent="student_brain",
                payload={
                    "student_id": sid,
                    "concept_id": req.concept_id,
                    "module_id": "f04_writing_workshop",
                    "score": score_norm,
                    "mastery_score": bkt_res.get("mastery_score", 0.0)
                }
            ))
        except Exception as _w_err:
            logger.warning(f"Writing workshop BKT update warning: {_w_err}")

        return {"status": "success", "data": result}
    except Exception as e:
        logger.error(f"Error grading answer: {e}")
        raise HTTPException(status_code=500, detail=str(e))
