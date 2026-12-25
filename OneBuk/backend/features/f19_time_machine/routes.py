from fastapi import APIRouter, Depends, HTTPException
import logging
from typing import List, Dict, Any

from database import get_db
from routes.auth import get_current_student
from .decay_predictor import DecayPredictor

logger = logging.getLogger("onebuk.features.f19.routes")

router = APIRouter(prefix="/api/timemachine", tags=["F19 Time Machine"])
decay_predictor = DecayPredictor()

@router.get("/today")
async def get_today_rescue(db = Depends(get_db), student = Depends(get_current_student)):
    """Retrieves concepts needing rescue today."""
    try:
        s_id = student['id'] if isinstance(student, dict) else int(student)
        rescue_list = await decay_predictor.get_rescue_list(db, s_id)
        return {"status": "success", "rescue_list": rescue_list}
    except Exception as e:
        logger.error(f"Error fetching rescue list: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/forecast")
async def get_forecast(days: int = 14, db = Depends(get_db), student = Depends(get_current_student)):
    """Retrieves 14-day decay forecast for all student concepts."""
    try:
        s_id = student['id'] if isinstance(student, dict) else int(student)
        forecast = await decay_predictor.get_student_decay_forecast(db, s_id, days_ahead=days)
        return {"status": "success", "forecast": forecast}
    except Exception as e:
        logger.error(f"Error fetching forecast: {e}")
        raise HTTPException(status_code=500, detail=str(e))
