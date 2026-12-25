from fastapi import APIRouter, Depends, HTTPException
import logging

from database import get_db
from routes.auth import get_current_student
from .game_factory import GameFactory

logger = logging.getLogger("onebuk.features.f16.routes")

router = APIRouter(prefix="/api/games", tags=["F16 Game Library"])
game_factory = GameFactory()

@router.get("/match")
async def get_match_game(db = Depends(get_db), student = Depends(get_current_student)):
    """Retrieves match pairs game configuration."""
    try:
        game_data = await game_factory.get_match_game(db)
        return {"status": "success", "game": game_data}
    except Exception as e:
        logger.error(f"Error fetching match game: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/sort")
async def get_sort_game(db = Depends(get_db), student = Depends(get_current_student)):
    """Retrieves sort sequence game configuration."""
    try:
        game_data = await game_factory.get_sort_game(db)
        return {"status": "success", "game": game_data}
    except Exception as e:
        logger.error(f"Error fetching sort game: {e}")
        raise HTTPException(status_code=500, detail=str(e))

from pydantic import BaseModel
from pathlib import Path

class GameCompleteRequest(BaseModel):
    concept_id: str
    game_type: str = "match"
    score: float = 1.0
    time_taken_sec: int = 30

@router.post("/complete")
async def complete_game(req: GameCompleteRequest, student = Depends(get_current_student)):
    """Records game completion evidence and updates BKT mastery."""
    try:
        from backend.core.student_brain import StudentBrain
        from backend.core.evidence_engine import EvidenceEngine, LearningEvidence
        from backend.core.agent_village import village, VillageEvent
        import uuid

        sb = StudentBrain(Path("DATABASE/onebuk.db"))
        ee = EvidenceEngine(Path("DATABASE/onebuk.db"))
        sid = student.get("id", 1) if isinstance(student, dict) else 1

        from datetime import datetime, timezone
        evidence = LearningEvidence(
            evidence_id=f"evi_game_{uuid.uuid4().hex[:10]}",
            skill_id=req.concept_id,
            timestamp=datetime.now(timezone.utc).isoformat(),
            interaction_id=f"game_{uuid.uuid4().hex[:8]}",
            student_id=sid,
            concept_id=req.concept_id,
            signal_type="ACTIVITY_SUCCESS" if req.score >= 0.7 else "PARTIAL_UNDERSTANDING",
            source="game_library",
            strength=0.8,
            confidence=0.80,
            observation=f"Game Library ({req.game_type}) completed for {req.concept_id} with score {req.score}",
            metadata={"game_type": req.game_type, "score": req.score, "time_taken": req.time_taken_sec}
        )
        bkt_res = sb.apply_evidence(evidence)
        ee._persist(evidence)

        village.dispatch_event(VillageEvent(
            event_type="ACTIVITY_COMPLETED",
            source_agent="game_library",
            target_agent="student_brain",
            payload={
                "student_id": sid,
                "concept_id": req.concept_id,
                "module_id": "f16_game_library",
                "game_type": req.game_type,
                "score": req.score,
                "mastery_score": bkt_res.get("mastery_score", 0.0)
            }
        ))
        return {"status": "success", "bkt_state": bkt_res}
    except Exception as e:
        logger.error(f"Error recording game completion: {e}")
        return {"status": "error", "detail": str(e)}
