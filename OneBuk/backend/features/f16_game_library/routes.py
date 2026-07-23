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
