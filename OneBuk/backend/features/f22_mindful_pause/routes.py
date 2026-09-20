from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
import time
import logging

logger = logging.getLogger("onebuk.features.f22.pause")
router = APIRouter(prefix="/api/pause", tags=["F22 Mindful Pause"])

BREATHING_EXERCISES = [
    {
        "id": "box-breathing",
        "title": "Box Breathing (4-4-4-4)",
        "duration_minutes": 2,
        "purpose": "Navy SEAL cognitive reset for intense exam anxiety and focus recovery.",
        "phases": [
            {"action": "Inhale", "seconds": 4, "instruction": "Breathe in deeply through your nose, expanding your diaphragm."},
            {"action": "Hold", "seconds": 4, "instruction": "Gently hold your breath without tension."},
            {"action": "Exhale", "seconds": 4, "instruction": "Slowly release all air through your mouth."},
            {"action": "Hold", "seconds": 4, "instruction": "Rest empty and calm before the next cycle."}
        ],
        "badge": "🧘 Focus Anchor"
    },
    {
        "id": "4-7-8-relax",
        "title": "4-7-8 Parasympathetic Release",
        "duration_minutes": 3,
        "purpose": "Lowers heart rate and resets neural fatigue after difficult problem sets.",
        "phases": [
            {"action": "Inhale", "seconds": 4, "instruction": "Smooth nasal inhale."},
            {"action": "Hold", "seconds": 7, "instruction": "Allow oxygen to gently saturate your mind."},
            {"action": "Exhale", "seconds": 8, "instruction": "Whoosh exhale through parted lips, letting all shoulder tension drop."}
        ],
        "badge": "🌿 Deep Calming"
    },
    {
        "id": "20-20-20-eye-rest",
        "title": "20-20-20 Vision & Ergonomic Reset",
        "duration_minutes": 1,
        "purpose": "Bramble the Dragon's favorite: relieves screen strain and optical fatigue.",
        "phases": [
            {"action": "Look Away", "seconds": 20, "instruction": "Look at an object at least 20 feet (6 meters) away out a window."},
            {"action": "Roll Shoulders", "seconds": 20, "instruction": "Roll shoulders backward 5 times, then gently tilt neck side-to-side."},
            {"action": "Blink Softly", "seconds": 20, "instruction": "Close eyes completely, taking two deep breaths with Bramble."}
        ],
        "badge": "👁️ Vision Shield"
    }
]

class CompletePauseRequest(BaseModel):
    exercise_id: str
    duration_seconds: int = 120
    reflection: Optional[str] = "Feeling refreshed and ready to learn!"

@router.get("/exercises")
async def get_pause_exercises():
    return {"status": "success", "exercises": BREATHING_EXERCISES}

@router.post("/complete")
async def log_pause_completion(req: CompletePauseRequest):
    logger.info(f"Student completed mindful pause: {req.exercise_id} for {req.duration_seconds}s")
    return {
        "status": "success",
        "exercise_id": req.exercise_id,
        "duration_seconds": req.duration_seconds,
        "completed_at": "Just now",
        "wellness_points": 25,
        "dragon_mood_boost": "+15 Happiness for Bramble!",
        "reflection": req.reflection
    }
