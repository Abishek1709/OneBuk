from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from database import get_db
from routes.auth import get_current_student
from features.f05_challenge_arena.challenge_evaluator import ChallengeEvaluator
from features.f05_challenge_arena.question_generator import QuestionGenerator
from features.f05_challenge_arena.arena_engine import ArenaEngine
import aiosqlite

router = APIRouter(prefix="/api/challenge", tags=["challenge"])
evaluator = ChallengeEvaluator()
q_generator = QuestionGenerator()
arena = ArenaEngine()

class ChallengeSubmit(BaseModel):
    challenge_id: str
    answer: str

@router.get("/concept/{concept_id}")
async def get_challenges(
    concept_id: str,
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db),
):
    """Return challenges for a concept, including dynamic ones if they exist."""
    # 1. Get static challenges
    challenges = evaluator.get_challenges_for_concept(concept_id)
    
    # 2. Add dynamic challenges from ingested books
    cursor = await db.execute("""
        SELECT challenge_id as id, concept_id, question, answer_unit, difficulty, challenge_type as type
        FROM dynamic_challenges WHERE concept_id = ?
    """, (concept_id,))
    dynamic = [dict(r) for r in await cursor.fetchall()]
    
    dynamic = [dict(r) for r in await cursor.fetchall()]
    
    all_challenges = challenges + dynamic
    
    # 3. If still empty, use AI Question Generator
    if not all_challenges:
        generated = await q_generator.generate_questions(db, concept_id)
        # In a real app we'd save these to the database here
        all_challenges = generated
        
    return {"challenges": all_challenges}

@router.get("/arena/matchmake/{concept_id}")
async def matchmake(
    concept_id: str,
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db),
):
    """Finds a ghost opponent for the arena battle."""
    return await arena.find_match(db, concept_id, student_id)

@router.get("/arena/leaderboard")
async def get_leaderboard(
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db),
):
    """Returns the top players in the Arena."""
    return await arena.get_leaderboard(db)

@router.post("/evaluate")
async def evaluate_challenge(
    req: ChallengeSubmit,
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db),
):
    """Evaluate an answer and update student mastery."""
    # Check if it's a dynamic challenge
    cursor = await db.execute("SELECT * FROM dynamic_challenges WHERE challenge_id = ?", (req.challenge_id,))
    dynamic_row = await cursor.fetchone()
    
    if dynamic_row:
        # Simple evaluation for dynamic challenges (exact match for now)
        is_correct = req.answer.strip().lower() == str(dynamic_row["answer"]).strip().lower()
        result = {
            "challenge_id": req.challenge_id,
            "is_correct": is_correct,
            "score": 1.0 if is_correct else 0.0,
            "explanation": dynamic_row["explanation"],
            "correct_answer": dynamic_row["answer"]
        }
        concept_id = dynamic_row["concept_id"]
    else:
        result = evaluator.evaluate(req.challenge_id, req.answer)
        if "error" in result:
            raise HTTPException(status_code=404, detail=result["error"])
        chal = evaluator.by_id[req.challenge_id]
        concept_id = chal["concept_id"]

    # Save attempt
    await db.execute("""
        INSERT INTO challenge_attempts (student_id, challenge_id, concept_id, answer_given, is_correct, score)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (student_id, req.challenge_id, concept_id, req.answer, 1 if result["is_correct"] else 0, result["score"]))

    # Update mastery (simplistic: average of last 3 attempts)
    cursor = await db.execute("""
        SELECT score FROM challenge_attempts 
        WHERE student_id = ? AND concept_id = ? 
        ORDER BY attempted_at DESC LIMIT 3
    """, (student_id, concept_id))
    scores = [r[0] for r in await cursor.fetchall()]
    new_mastery = sum(scores) / len(scores) if scores else 0.0

    await db.execute("""
        INSERT INTO mastery (student_id, concept_id, level)
        VALUES (?, ?, ?)
        ON CONFLICT(student_id, concept_id)
        DO UPDATE SET level = excluded.level, updated_at = datetime('now')
    """, (student_id, concept_id, new_mastery))
    
    # NEW: Arena Engine Scoring (Record as Ghost and calculate Points)
    # Note: In a full implementation, we'd wait for all questions in the battle 
    # to finish before calculating this, but for simplicity here we calculate per answer
    points_earned = await arena.record_performance(
        db, 
        student_id, 
        concept_id, 
        1 if result["is_correct"] else 0, 
        10, # mock time taken
        result["is_correct"]
    )
    result["points_earned"] = points_earned

    await db.commit()
    return result
