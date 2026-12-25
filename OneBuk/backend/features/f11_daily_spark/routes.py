from fastapi import APIRouter, Depends, HTTPException
import logging

from database import get_db
from routes.auth import get_current_student
from .spark_generator import SparkGenerator

logger = logging.getLogger("onebuk.features.f11.routes")

router = APIRouter(prefix="/api/spark", tags=["F11 Daily Spark"])
spark_generator = SparkGenerator()

@router.get("/today")
async def get_today_spark(db = Depends(get_db), student = Depends(get_current_student)):
    """Retrieves today's personalized daily spark."""
    try:
        student_id = student["id"] if isinstance(student, dict) else int(student)
        spark = await spark_generator.get_daily_spark(db, student_id)
        return {"status": "success", "spark": spark}
    except Exception as e:
        logger.error(f"Error fetching daily spark: {e}")
        raise HTTPException(status_code=500, detail=str(e))
