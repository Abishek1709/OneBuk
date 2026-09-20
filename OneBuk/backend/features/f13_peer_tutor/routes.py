from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
import time
import logging

logger = logging.getLogger("onebuk.features.f13.peertutor")
router = APIRouter(prefix="/api/peer-tutor", tags=["F13 Peer Tutor"])

PEER_MATCHES = [
    {
        "id": "match-1",
        "peer_name": "Arun Kumar",
        "avatar": "👨‍🎓",
        "status": "Online Now",
        "synergy_score": 94,
        "they_teach_you": "Electric Potential & Voltage Sources (EC_02)",
        "you_teach_them": "Parallel Circuit Resistance Networks (EC_05)",
        "bio": "Strong in theoretical derivations. Looking for help with circuit lab schematics!"
    },
    {
        "id": "match-2",
        "peer_name": "Priya Sharma",
        "avatar": "👩‍🔬",
        "status": "Active 15m ago",
        "synergy_score": 89,
        "they_teach_you": "Electromotive Force & Battery Internal Resistance (EC_04)",
        "you_teach_them": "Ohm's Law Verification Lab Experiments (EC_05)",
        "bio": "Loves solving past paper numerical questions. Fast-paced study style."
    },
    {
        "id": "match-3",
        "peer_name": "Devin Reed",
        "avatar": "🧑‍💻",
        "status": "In Lab Session",
        "synergy_score": 82,
        "they_teach_you": "Thermal Dissipation in Complex Grids (EC_08)",
        "you_teach_them": "Kirchhoff's Junction & Loop Laws (EC_06)",
        "bio": "Enjoys building physical breadboards. Happy to explain loop analysis step-by-step."
    }
]

PEER_GUIDES = {
    "EC_05": {
        "concept_id": "EC_05",
        "title": "Peer Teaching Guide: Ohm's Law (V = IR)",
        "warmup_question": "Ask your partner: 'Before writing the math formula, imagine pushing water through a pipe. What creates the pressure, and what slows it down?'",
        "socratic_steps": [
            "Step 1: Ask them to define what 'Voltage' represents physically without using the word volts.",
            "Step 2: Have them predict what happens to current if we keep the voltage at 9V but double the resistance from 3 ohms to 6 ohms.",
            "Step 3: Point out the trap: students often confuse series current with parallel current. Remind them that current splits only at junctions!"
        ],
        "common_pitfalls_to_check": [
            "Watch out if they think current gets 'used up' by resistors. Remind them charge is conserved!",
            "Ensure they understand that slope on a V-I graph equals resistance, not conductance."
        ]
    }
}

class SessionRequest(BaseModel):
    peer_id: str
    concept_id: str
    proposed_time: Optional[str] = "Today, 4:00 PM"
    topic: Optional[str] = "Joint Circuit Study Session"

@router.get("/matches/{student_id}")
async def get_peer_matches(student_id: str):
    return {"status": "success", "matches": PEER_MATCHES, "student_id": student_id}

@router.get("/guide/{concept_id}")
async def get_peer_guide(concept_id: str):
    cid = concept_id.upper()
    guide = PEER_GUIDES.get(cid, PEER_GUIDES["EC_05"])
    return {"status": "success", "guide": guide}

@router.post("/session")
async def request_peer_session(req: SessionRequest):
    logger.info(f"Peer study session requested with {req.peer_id} on {req.concept_id}")
    return {
        "status": "success",
        "session_id": f"sess-peer-{int(time.time())}",
        "message": f"Invitation dispatched to your peer for {req.proposed_time}! You will receive an alert once accepted.",
        "details": req.dict()
    }
