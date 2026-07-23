from fastapi import APIRouter, Depends, HTTPException
from database import get_db
import aiosqlite

router = APIRouter(prefix="/api/admin", tags=["admin"])

@router.get("/stats")
async def get_system_stats(db: aiosqlite.Connection = Depends(get_db)):
    """Return overview stats for the admin dashboard."""
    cursor = await db.execute("SELECT COUNT(*) FROM students")
    students = (await cursor.fetchone())[0]
    
    cursor = await db.execute("SELECT COUNT(*) FROM book_sources WHERE status='complete'")
    books = (await cursor.fetchone())[0]
    
    cursor = await db.execute("SELECT COUNT(*) FROM sessions")
    sessions = (await cursor.fetchone())[0]
    
    return {
        "total_students": students,
        "total_books": books,
        "total_sessions": sessions,
    }

@router.post("/db/reset")
async def reset_database(db: aiosqlite.Connection = Depends(get_db)):
    """Clear all student data (dangerous!)."""
    # implementation omitted for safety in this version
    return {"message": "Reset not implemented in this build for safety."}
