from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
import time
import logging

logger = logging.getLogger("onebuk.features.f12.parent")
router = APIRouter(prefix="/api/parent", tags=["F12 Parent Window"])

CHEER_NOTES = [
    {
        "id": "cheer-1",
        "parent_name": "Mom & Dad",
        "message": "So proud of your determination on that physics circuit lab yesterday! Keep shining! 🌟",
        "timestamp": "Yesterday at 7:30 PM",
        "icon": "💖"
    }
]

class CheerRequest(BaseModel):
    parent_name: Optional[str] = "Parent / Guardian"
    message: str
    icon: Optional[str] = "💌"

@router.get("/{student_id}/digest")
async def get_parent_digest(student_id: str):
    return {
        "status": "success",
        "student_name": "Elena Rostova",
        "grade_level": "Class 10 Physics",
        "period": "Week of September 15 - September 21",
        "metrics": {
            "total_active_hours": 6.4,
            "concepts_mastered": 5,
            "mastery_growth_pct": 18,
            "streak_days": 14,
            "resilience_score": 88
        },
        "highlights": [
            {
                "topic": "Ohm's Law & Circuit Analysis",
                "status": "Conquered with Confidence",
                "summary": "Elena solved all series-parallel branch problems on her first attempt and created a custom simulation project in Sim Lab."
            },
            {
                "topic": "Joule's Law of Electrical Heating",
                "status": "Growing Steadily",
                "summary": "She worked through two initial misconceptions about current vs. resistance and successfully derived the heating formula."
            }
        ],
        "conversation_starters": [
            {
                "question": "Ask Elena: 'If we plug in a toaster and a kettle into the same kitchen outlet, why does the room's wiring need a circuit breaker?'",
                "context": "This connects directly to her recent parallel current draw experiments."
            },
            {
                "question": "Ask Elena: 'How does water rushing through a narrow garden hose compare to electricity flowing through a thin wire?'",
                "context": "She mastered this hydraulic resistance analogy this week."
            },
            {
                "question": "Ask Elena about her companion dragon Bramble: 'What did Bramble teach you about taking eye-rest breaks today?'",
                "context": "Reinforces her healthy ergonomic screen-time habits."
            }
        ],
        "recent_cheers": CHEER_NOTES
    }

@router.post("/{student_id}/cheer")
async def send_parent_cheer(student_id: str, req: CheerRequest):
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="Cheer message cannot be empty.")
    
    cheer = {
        "id": f"cheer-{int(time.time())}",
        "parent_name": req.parent_name or "Parent / Guardian",
        "message": req.message,
        "timestamp": "Just now",
        "icon": req.icon or "💌"
    }
    CHEER_NOTES.insert(0, cheer)
    logger.info(f"Parent cheer sent to student {student_id}: {req.message[:30]}...")
    return {"status": "success", "cheer": cheer}
