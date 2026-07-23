from fastapi import APIRouter, Depends, HTTPException
import logging

from database import get_db
from routes.auth import get_current_student
from .wonder_generator import WonderGenerator

logger = logging.getLogger("onebuk.features.f20.routes")

router = APIRouter(prefix="/api/curiosity", tags=["F20 Curiosity Corner"])
wonder_generator = WonderGenerator()

@router.get("/wonders/{concept_id}")
async def get_wonders(concept_id: str, db = Depends(get_db), student = Depends(get_current_student)):
    """Retrieves curiosity wonders for the concept."""
    try:
        wonders = await wonder_generator.get_wonders(db, concept_id)
        return {"status": "success", "wonders": wonders}
    except Exception as e:
        logger.error(f"Error fetching curiosity wonders: {e}")
        raise HTTPException(status_code=500, detail=str(e))
