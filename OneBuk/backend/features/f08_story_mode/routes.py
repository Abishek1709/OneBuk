from fastapi import APIRouter, Depends, HTTPException
import logging

from database import get_db
from routes.auth import get_current_student
from .narrator import StoryNarrator

logger = logging.getLogger("onebuk.features.f08.routes")

router = APIRouter(prefix="/api/story", tags=["F08 Story Mode"])
narrator = StoryNarrator()

@router.get("/library")
async def get_story_library(db = Depends(get_db), student = Depends(get_current_student)):
    """Retrieves all concepts that can have stories."""
    try:
        library = await narrator.get_stories_list(db)
        return {"status": "success", "library": library}
    except Exception as e:
        logger.error(f"Error fetching story library: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/generate/{concept_id}")
async def generate_story(concept_id: str, db = Depends(get_db), student = Depends(get_current_student)):
    """Generates an interactive story for the concept."""
    try:
        story = await narrator.generate_story(db, concept_id)
        return {"status": "success", "story": story}
    except Exception as e:
        logger.error(f"Error generating story: {e}")
        raise HTTPException(status_code=500, detail=str(e))
