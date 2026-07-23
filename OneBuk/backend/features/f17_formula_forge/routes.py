from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
import logging
from typing import List, Dict, Any

from database import get_db
from routes.auth import get_current_student
from .forge_engine import ForgeEngine
from .drill_generator import DrillGenerator

logger = logging.getLogger("onebuk.features.f17.routes")

router = APIRouter(prefix="/api/formulas", tags=["F17 Formula Forge"])
forge_engine = ForgeEngine()
drill_generator = DrillGenerator()

@router.get("/book/{book_id}")
async def get_book_formulas(book_id: int, db = Depends(get_db), student = Depends(get_current_student)):
    """Retrieves all formulas for a given book."""
    try:
        formulas = await forge_engine.get_formulas_for_book(db, book_id)
        return {"status": "success", "formulas": formulas}
    except Exception as e:
        logger.error(f"Error fetching formulas: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/context")
async def get_formula_context(req: dict, db = Depends(get_db), student = Depends(get_current_student)):
    """Generates context (when/how to use) for a specific formula."""
    concept_id = req.get("concept_id")
    formula_str = req.get("formula")
    if not concept_id or not formula_str:
        raise HTTPException(status_code=400, detail="concept_id and formula required")
        
    try:
        context = await forge_engine.get_formula_context(concept_id, formula_str)
        return {"status": "success", "context": context}
    except Exception as e:
        logger.error(f"Error generating formula context: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/drill")
async def generate_drill(req: dict, db = Depends(get_db), student = Depends(get_current_student)):
    """Generates a 'which formula to use' drill."""
    book_id = req.get("book_id", 1) # Default to 1 for now
    topic = req.get("topic")
    
    try:
        drill = await drill_generator.generate_drill(db, book_id, topic)
        return {"status": "success", "drill": drill}
    except Exception as e:
        logger.error(f"Error generating drill: {e}")
        raise HTTPException(status_code=500, detail=str(e))
