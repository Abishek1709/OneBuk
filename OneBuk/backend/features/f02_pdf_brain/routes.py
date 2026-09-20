import os
import shutil
import uuid
import logging
import aiosqlite
from typing import Optional
from pydantic import BaseModel
from fastapi import APIRouter, UploadFile, File, BackgroundTasks, Depends, HTTPException
from database import get_db
from routes.auth import get_current_student
from features.f02_pdf_brain.ingest_orchestrator import IngestOrchestrator
from features.f02_pdf_brain.topic_flow_builder import topic_flow_builder
from config import settings

router = APIRouter(prefix="/api/ingest", tags=["ingest"])
orchestrator = IngestOrchestrator()
logger = logging.getLogger("onebuk.routes.ingest")

class TopicFlowRequest(BaseModel):
    topic_name: str
    subject: str = "Science"
    custom_prompt: Optional[str] = None


UPLOAD_DIR = os.path.join(settings.BASE_DIR, "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/upload")
async def upload_book(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db)
):
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    file_id = str(uuid.uuid4())
    file_path = os.path.join(UPLOAD_DIR, f"{file_id}.pdf")

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # 1. Create book source entry
    cursor = await db.execute("""
        INSERT INTO book_sources (filename, status, uploaded_by)
        VALUES (?, 'pending', ?)
    """, (file.filename, student_id))
    book_id = cursor.lastrowid
    
    # 2. Create ingest job
    cursor = await db.execute("""
        INSERT INTO ingest_jobs (book_id, status)
        VALUES (?, 'queued')
    """, (book_id,))
    job_id = cursor.lastrowid
    
    await db.commit()

    # 3. Trigger background processing
    background_tasks.add_task(orchestrator.run, book_id, file_path, job_id)
    
    return {
        "book_id": book_id,
        "job_id": job_id,
        "status": "queued",
        "message": "Upload successful. Processing started in background."
    }

@router.get("/status/{job_id}")
async def get_job_status(
    job_id: int,
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db)
):
    cursor = await db.execute("""
        SELECT status, progress_pct, current_step, error, started_at, completed_at
        FROM ingest_jobs WHERE id = ?
    """, (job_id,))
    row = await cursor.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Job not found.")
    
    return dict(row)
 
@router.post("/build-topic-flow")
async def build_topic_flow(
    req: TopicFlowRequest,
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db)
):
    """
    Synthesizes the complete learning ecosystem for a topic:
    dynamic nodes, prerequisite edges, simulation schemas, misconceptions, challenges,
    and returns immediate launchpad URLs.
    """
    result = await topic_flow_builder.build_flow(
        topic_name=req.topic_name,
        subject=req.subject,
        student_id=student_id,
        custom_prompt=req.custom_prompt
    )
    return result

@router.get("/books")
async def list_books(
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db)
):
    cursor = await db.execute("""
        SELECT b.id, b.filename, b.title, b.author, b.total_pages, b.status, 
               b.uploaded_at, b.total_concepts,
               j.progress_pct, j.current_step
        FROM book_sources b
        LEFT JOIN ingest_jobs j ON b.id = j.book_id
        ORDER BY b.uploaded_at DESC
    """)
    return {"books": [dict(r) for r in await cursor.fetchall()]}

@router.delete("/book/{book_id}")
async def delete_book(
    book_id: int,
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db)
):
    # Delete from all tables
    await db.execute("DELETE FROM dynamic_challenges WHERE book_id = ?", (book_id,))
    await db.execute("DELETE FROM dynamic_misconceptions WHERE book_id = ?", (book_id,))
    await db.execute("DELETE FROM dynamic_edges WHERE book_id = ?", (book_id,))
    await db.execute("DELETE FROM dynamic_nodes WHERE book_id = ?", (book_id,))
    await db.execute("DELETE FROM book_chunks WHERE book_id = ?", (book_id,))
    await db.execute("DELETE FROM ingest_jobs WHERE book_id = ?", (book_id,))
    await db.execute("DELETE FROM book_sources WHERE id = ?", (book_id,))
    
    await db.commit()
    return {"message": f"Book {book_id} and all associated data deleted."}
