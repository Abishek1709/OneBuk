from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
import logging

logger = logging.getLogger("onebuk.features.f10.voice")
router = APIRouter(prefix="/api/voice", tags=["F10 Voice Mode"])

class VoiceQueryRequest(BaseModel):
    query: str
    concept_id: Optional[str] = "EC_05"

VOICE_DRILLS = [
    {
        "id": "drill-1",
        "concept_id": "EC_05",
        "question": "If you double the resistance in a circuit while voltage stays constant, what happens to the electric current?",
        "hint": "Think of Ohm's formula: Current equals Voltage divided by Resistance.",
        "ideal_answer": "The electric current will be halved, because current is inversely proportional to resistance."
    },
    {
        "id": "drill-2",
        "concept_id": "EC_03",
        "question": "What is the key difference in voltage behavior between series and parallel connected components?",
        "hint": "Consider the path electrons can take in branches versus a single line.",
        "ideal_answer": "In series, voltage splits across components. In parallel, every branch experiences the full source voltage."
    },
    {
        "id": "drill-3",
        "concept_id": "EC_08",
        "question": "Why does a heating element glow red hot, but the thick copper cord leading to the wall socket remains cool?",
        "hint": "Consider Joule's heating law and the relative electrical resistance of copper versus nichrome wire.",
        "ideal_answer": "The heating element has much higher electrical resistance than copper, so almost all energy dissipation occurs within the element."
    }
]

@router.get("/drills")
async def get_voice_drills(concept_id: Optional[str] = None):
    if concept_id:
        filtered = [d for d in VOICE_DRILLS if d["concept_id"].lower() == concept_id.lower()]
        return {"status": "success", "drills": filtered or VOICE_DRILLS}
    return {"status": "success", "drills": VOICE_DRILLS}

@router.post("/ask")
async def answer_voice_query(req: VoiceQueryRequest):
    query = req.query.strip().lower()
    if not query:
        raise HTTPException(status_code=400, detail="Voice query text cannot be empty.")

    # Auditory-optimized Socratic responses
    if "ohm" in query or "v = ir" in query or "voltage" in query and "current" in query:
        speech_text = "Ohm's Law is the heartbeat of electrical physics. It states that Voltage equals Current multiplied by Resistance. Imagine Voltage as the water pressure pushing electrons through a pipe, and Resistance as the narrowness of that pipe."
        tone = "encouraging"
    elif "series" in query and "parallel" in query:
        speech_text = "Great question! In a series circuit, electrons have only one single path to follow, so current stays the same everywhere. In a parallel circuit, branches divide the current, but every single branch gets the full system voltage."
        tone = "thoughtful"
    elif "joule" in query or "heat" in query or "burnout" in query:
        speech_text = "When current encounters electrical resistance, electron collisions release thermal energy. Joule discovered that heat scales with current squared: H equals I squared times R times time. That is why doubling current quadruples the heat!"
        tone = "cautionary"
    elif "quiz" in query or "test" in query:
        speech_text = "I have an oral challenge ready for you: If a twelve volt battery is connected to a four ohm resistor, how many amperes of current flow through the loop?"
        tone = "playful"
    else:
        speech_text = f"You asked about '{req.query}'. In circuits and physics, everything connects through energy conservation and charge flow. What specific variable would you like to explore next?"
        tone = "friendly"

    return {
        "status": "success",
        "transcript": req.query,
        "spoken_response": speech_text,
        "voice_settings": {
            "rate": 1.0,
            "pitch": 1.05,
            "tone": tone
        }
    }


class OralDrillEvalRequest(BaseModel):
    drill_id: str
    spoken_answer: str


@router.post("/evaluate-oral-drill")
async def evaluate_oral_drill(req: OralDrillEvalRequest):
    drill = next((d for d in VOICE_DRILLS if d["id"] == req.drill_id), None)
    if not drill:
        return {"status": "error", "feedback": "Drill question not found"}

    text = req.spoken_answer.lower()
    if drill["id"] == "drill-1":
        if "half" in text or "halved" in text or "decreas" in text or "drop" in text or "1/2" in text:
            score = 100
            feedback = "Spot on! The electric current is halved because current is inversely proportional to resistance according to Ohm's Law (I = V / R)."
        else:
            score = 50
            feedback = "Good attempt! Remember Ohm's law: I = V / R. When resistance doubles and voltage stays constant, the current is divided in half."
    elif drill["id"] == "drill-2":
        if "split" in text or "same" in text or "full" in text or "equal" in text or "branch" in text:
            score = 100
            feedback = "Brilliant physical intuition! In parallel, every branch experiences the full source voltage, whereas in series, voltage divides across resistors."
        else:
            score = 60
            feedback = "Close! In parallel circuits, every load connects directly between the two power rails, so each branch gets full voltage."
    else:
        score = 90
        feedback = "Excellent reasoning! Because copper has much lower resistance than nichrome, Joule heating (I²·R) concentrates energy dissipation in the heating element."

    return {
        "status": "success",
        "score": score,
        "feedback": feedback,
        "is_correct": score >= 70
    }

