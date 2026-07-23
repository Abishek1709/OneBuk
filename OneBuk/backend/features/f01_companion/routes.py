from fastapi import APIRouter, Depends, HTTPException, Body
from fastapi.responses import StreamingResponse
from database import get_db
from routes.auth import get_current_student
from features.f01_companion.companion_engine import TutoringCore
from pydantic import BaseModel
import json
import logging
import aiosqlite

router = APIRouter(prefix="/api/chat", tags=["chat"])
tutor = TutoringCore()
logger = logging.getLogger("onebuk.routes.chat")

class ChatRequest(BaseModel):
    session_id: int
    message: str

class SessionStartRequest(BaseModel):
    concept_id: str
    agent: str = "socratic"

@router.post("/session/start")
async def start_session(
    data: SessionStartRequest,
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db)
):
    """Starts a new learning session for a specific concept."""
    # Retrieve textbook context to identify core keywords
    from features.f01_companion.context_composer import ContextComposer
    composer = ContextComposer()
    rag_context = await composer.get_rag_context(db, data.concept_id)
    
    # Extract core keywords using LLM
    from models.llm import generate_response
    keyword_prompt = f"""Based on the textbook context below, identify exactly 4 essential scientific keywords or terms a student MUST understand to master '{data.concept_id.replace('_', ' ')}'.
    
CONTEXT:
{rag_context}

Output ONLY a JSON list of strings, for example: ["term1", "term2", "term3", "term4"]"""
    
    keywords_raw = await generate_response(
        system_prompt="You are a keyword extraction engine. Output only JSON list.",
        history=[],
        user_message=keyword_prompt
    )
    
    try:
        if "```json" in keywords_raw:
            keywords_raw = keywords_raw.split("```json")[1].split("```")[0]
        keyword_list = json.loads(keywords_raw.strip())
        if not isinstance(keyword_list, list) or len(keyword_list) == 0:
            keyword_list = [data.concept_id.replace('_', ' ')]
    except Exception:
        # Fallback keyword
        keyword_list = [data.concept_id.replace('_', ' ').split()[0]]

    # Initialize learner DNA structure containing keywords dict
    initial_dna = {
        "verbal_analytical": 0.5,
        "curiosity_score": 0.5,
        "intuitive_speed": 0.5,
        "keywords": {kw: False for kw in keyword_list[:5]}  # store up to 5 keywords
    }

    # 1. Create the session
    cursor = await db.execute("""
        INSERT INTO sessions (student_id, concept_id, agent, narrative, learner_dna)
        VALUES (?, ?, ?, ?, ?)
    """, (
        student_id, 
        data.concept_id, 
        data.agent, 
        f"Student has started learning about {data.concept_id.replace('_', ' ')}. Activity mode: {data.agent}.",
        json.dumps(initial_dna)
    ))
    session_id = cursor.lastrowid
    
    # 2. Generate opening message based on the chosen activity type
    opening_message = await tutor.generate_opening_probe(db, data.concept_id, student_id, agent=data.agent)
    
    await db.execute("""
        INSERT INTO messages (session_id, role, content)
        VALUES (?, 'assistant', ?)
    """, (session_id, opening_message))
    
    await db.commit()
    return {
        "session_id": session_id,
        "opening_message": opening_message
    }

@router.post("/message/stream")
async def chat_stream(
    data: ChatRequest,
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db)
):
    """Streams a Socratic response and updates the Learner Narrative."""
    
    # Verify session ownership
    cursor = await db.execute(
        "SELECT id FROM sessions WHERE id = ? AND student_id = ?", 
        (data.session_id, student_id)
    )
    if not await cursor.fetchone():
        raise HTTPException(status_code=403, detail="Session not found or access denied")

    async def generate():
        # Re-get DB connection because aiosqlite connections aren't thread-safe 
        # across the stream generator boundary in some ASGI servers
        from database import DB_PATH
        async with aiosqlite.connect(DB_PATH) as stream_db:
            stream_db.row_factory = aiosqlite.Row
            async for chunk in tutor.process_turn_streaming(
                stream_db, 
                data.session_id, 
                student_id, 
                "", # concept_id is fetched inside tutor from session_id
                data.message
            ):
                yield chunk

    return StreamingResponse(generate(), media_type="text/plain")

@router.get("/session/{session_id}/history")
async def get_session_history(
    session_id: int,
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db)
):
    """Returns the message history for a session."""
    cursor = await db.execute("""
        SELECT role, content, created_at 
        FROM messages 
        WHERE session_id = ? 
        ORDER BY id ASC
    """, (session_id,))
    return {"messages": [dict(r) for r in await cursor.fetchall()]}

class MoodRequest(BaseModel):
    mood: str

@router.post("/session/{session_id}/mood")
async def update_session_mood(
    session_id: int,
    data: MoodRequest,
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db)
):
    """Updates the mood check-in for the current session."""
    # Verify session ownership
    cursor = await db.execute("SELECT id FROM sessions WHERE id = ? AND student_id = ?", (session_id, student_id))
    if not await cursor.fetchone():
        raise HTTPException(status_code=403, detail="Session not found or access denied")
        
    await db.execute("UPDATE sessions SET current_mood = ? WHERE id = ?", (data.mood, session_id))
    await db.commit()
    return {"status": "success", "mood": data.mood}

@router.get("/session/{session_id}/status")
async def get_session_status(
    session_id: int,
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db)
):
    """Returns the current Learner Narrative, readiness score, active misconceptions, mood, and learner DNA."""
    cursor = await db.execute("""
        SELECT narrative, readiness, misconceptions, last_signals, current_mood, learner_dna
        FROM sessions 
        WHERE id = ? AND student_id = ?
    """, (session_id, student_id))
    row = await cursor.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Session not found")
        
    return {
        "narrative": row["narrative"],
        "readiness": row["readiness"],
        "active_misconceptions": json.loads(row["misconceptions"] or "[]"),
        "last_signals": json.loads(row["last_signals"] or "{}"),
        "current_mood": row["current_mood"] or "",
        "learner_dna": json.loads(row["learner_dna"] or "{}")
    }

class AgentTransitionRequest(BaseModel):
    agent: str  # The new agent type to transition to

@router.post("/session/{session_id}/transition")
async def transition_session_agent(
    session_id: int,
    data: AgentTransitionRequest,
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db)
):
    """Transitions a session's agent type mid-conversation (e.g., discovery → story)."""
    valid_agents = {"socratic", "story", "problem_solving", "debate", "discovery"}
    if data.agent not in valid_agents:
        raise HTTPException(status_code=400, detail=f"Invalid agent type. Must be one of: {valid_agents}")
    
    # Verify session ownership
    cursor = await db.execute("SELECT id, agent FROM sessions WHERE id = ? AND student_id = ?", (session_id, student_id))
    session = await cursor.fetchone()
    if not session:
        raise HTTPException(status_code=403, detail="Session not found or access denied")
    
    old_agent = session["agent"] if hasattr(session, "__getitem__") else "unknown"
    
    await db.execute("UPDATE sessions SET agent = ? WHERE id = ?", (data.agent, session_id))
    await db.commit()
    
    logger.info(f"Session {session_id} agent transition: {old_agent} → {data.agent}")
    return {"status": "success", "old_agent": old_agent, "new_agent": data.agent}

