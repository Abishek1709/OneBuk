from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
import time
import logging

logger = logging.getLogger("onebuk.features.f23.radio")
router = APIRouter(prefix="/api/radio", tags=["F23 Class Radio"])

RADIO_STATIONS = [
    {
        "id": "station-science",
        "frequency": "98.4 MHz",
        "name": "Morning Science Dispatch",
        "tagline": "Daily deep dives into the laws of nature and circuit physics.",
        "genre": "Curriculum Podcasts",
        "icon": "🔬",
        "active_show": "The Voltage Paradox: Why Current Splits in Parallel",
        "host": "Dr. Aris Thorne"
    },
    {
        "id": "station-campus",
        "frequency": "102.1 MHz",
        "name": "OneBuk Campus Network",
        "tagline": "School-wide announcements, challenge leaderboard recaps, and teacher alerts.",
        "genre": "Campus Bulletin",
        "icon": "📢",
        "active_show": "Mid-Term Exam Prep Assembly & Challenge Arena Highlights",
        "host": "Principal Vance"
    },
    {
        "id": "station-lofi",
        "frequency": "107.5 MHz",
        "name": "Bramble's Ambient Lo-Fi Beats",
        "tagline": "Binaural alpha waves, gentle moss chimes, and calming study soundscapes.",
        "genre": "Focus Audio",
        "icon": "🎧",
        "active_show": "Deep Flow: 60Hz Alpha Waves for Circuit Derivations",
        "host": "Bramble the Drake"
    }
]

RADIO_BROADCASTS = [
    {
        "id": "bc-1",
        "station_id": "station-science",
        "frequency": "98.4 MHz",
        "title": "Concept of the Day: Electric Current as Drift Velocity",
        "author": "Department of Physics",
        "timestamp": "Today, 8:00 AM",
        "priority": "Curriculum Focus",
        "transcript": "Good morning scholars! Today remember: electrons in copper move surprisingly slowly—less than a millimeter per second! Yet electric energy travels near the speed of light because the electric field propagates instantly through the conductor. When building your circuits today, watch how voltage drives that field!",
        "audio_duration": "1m 45s",
        "concept_id": "EC_01"
    },
    {
        "id": "bc-2",
        "station_id": "station-campus",
        "frequency": "102.1 MHz",
        "title": "Arena Challenge Cup Finals Announced",
        "author": "Teacher Command",
        "timestamp": "Yesterday",
        "priority": "School Event",
        "transcript": "Attention all Class 10 students: The Challenge Arena inter-school tournament begins this Friday. Ensure your concept masteries on Resistance and Joule Heating are refreshed in your Brain Map before qualifying begins!",
        "audio_duration": "45s",
        "concept_id": "EC_05"
    }
]

class CreateBroadcastRequest(BaseModel):
    station_id: str = "station-campus"
    title: str
    transcript: str
    author: Optional[str] = "Teacher Console"
    concept_id: Optional[str] = "EC_05"
    priority: Optional[str] = "Class Announcement"

@router.get("/stations")
async def get_stations():
    return {"status": "success", "stations": RADIO_STATIONS}

@router.get("/broadcasts")
async def get_broadcasts(station_id: Optional[str] = None):
    if station_id:
        filtered = [b for b in RADIO_BROADCASTS if b["station_id"] == station_id]
        return {"status": "success", "broadcasts": filtered}
    return {"status": "success", "broadcasts": RADIO_BROADCASTS}

@router.post("/broadcast")
async def create_broadcast(req: CreateBroadcastRequest):
    if not req.title.strip() or not req.transcript.strip():
        raise HTTPException(status_code=400, detail="Title and transcript are required.")
    
    station = next((s for s in RADIO_STATIONS if s["id"] == req.station_id), RADIO_STATIONS[1])
    
    new_bc = {
        "id": f"bc-{int(time.time())}",
        "station_id": req.station_id,
        "frequency": station["frequency"],
        "title": req.title,
        "author": req.author or "Teacher Console",
        "timestamp": "Just now",
        "priority": req.priority or "Class Announcement",
        "transcript": req.transcript,
        "audio_duration": "1m 10s",
        "concept_id": req.concept_id or "EC_05"
    }
    RADIO_BROADCASTS.insert(0, new_bc)
    logger.info(f"Broadcast sent on {station['frequency']}: {new_bc['title']}")
    return {"status": "success", "broadcast": new_bc}
