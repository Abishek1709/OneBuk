from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Optional
import time
import logging

logger = logging.getLogger("onebuk.features.f06.stage")
router = APIRouter(prefix="/api/stage", tags=["F06 Talent Stage"])

# In-memory storage with initial student showcase projects
SHOWCASE_PROJECTS = [
    {
        "id": "proj-1",
        "title": "Dual-Loop Parallel Circuit Simulator with LED Safeguards",
        "author": "Elena Rostova",
        "concept_id": "EC_05",
        "category": "Circuit Inventions",
        "description": "Constructed a fail-safe circuit model that prevents resistor thermal runaway using shunt diodes. Tested under simulated 12V transient spikes.",
        "badge": "⚡ Circuit Masterpiece",
        "likes": 24,
        "comments": [
            {"id": "c1", "author": "Arun K.", "text": "The shunt protection logic is super clean! Did you measure the voltage drop across the diode?", "timestamp": "2h ago"},
            {"id": "c2", "author": "Sofia M.", "text": "Loved this in our group lab session today! 👏", "timestamp": "1h ago"}
        ],
        "created_at": "Today, 10:15 AM"
    },
    {
        "id": "proj-2",
        "title": "Visual Intuition for Joule's Law of Electric Heating",
        "author": "Marcus Chen",
        "concept_id": "EC_08",
        "category": "Physics Explanations",
        "description": "A simplified breakdown of why heat scales with the square of current (H = I²Rt). Includes hydraulic flow friction analogies and micro-particle collision graphs.",
        "badge": "🔬 Socratic Insight",
        "likes": 19,
        "comments": [
            {"id": "c3", "author": "Priya S.", "text": "The friction analogy made this click for me before tomorrow's exam.", "timestamp": "3h ago"}
        ],
        "created_at": "Yesterday"
    },
    {
        "id": "proj-3",
        "title": "Why Superconductors Will Transform Renewable Microgrids",
        "author": "Amina Zahra",
        "concept_id": "EC_03",
        "category": "Creative Science Essays",
        "description": "An investigative essay on zero-resistance lattice pinning and how room-temperature superconductors could eliminate high-voltage transmission losses worldwide.",
        "badge": "🌟 Scholarly Essay",
        "likes": 31,
        "comments": [
            {"id": "c4", "author": "Devin R.", "text": "Phenomenal bibliography and critical questions raised at the end.", "timestamp": "5h ago"}
        ],
        "created_at": "2 days ago"
    }
]

class ProjectCreateRequest(BaseModel):
    title: str
    author: Optional[str] = "Elena Rostova"
    concept_id: str = "EC_05"
    category: str = "Circuit Inventions"
    description: str
    badge: Optional[str] = "💡 Student Project"

class CommentCreateRequest(BaseModel):
    author: Optional[str] = "Elena Rostova"
    text: str

@router.get("/projects")
async def list_projects(category: Optional[str] = None, concept_id: Optional[str] = None):
    results = SHOWCASE_PROJECTS
    if category and category != "All":
        results = [p for p in results if p["category"].lower() == category.lower()]
    if concept_id:
        results = [p for p in results if p["concept_id"].lower() == concept_id.lower()]
    return {"status": "success", "projects": results, "total": len(results)}

@router.post("/projects")
async def create_project(req: ProjectCreateRequest):
    if not req.title.strip() or not req.description.strip():
        raise HTTPException(status_code=400, detail="Title and description are required.")
    
    new_proj = {
        "id": f"proj-{int(time.time())}",
        "title": req.title,
        "author": req.author or "Elena Rostova",
        "concept_id": req.concept_id,
        "category": req.category,
        "description": req.description,
        "badge": req.badge or "💡 Student Project",
        "likes": 1,
        "comments": [],
        "created_at": "Just now"
    }
    SHOWCASE_PROJECTS.insert(0, new_proj)
    logger.info(f"New showcase project published: {new_proj['title']} by {new_proj['author']}")
    return {"status": "success", "project": new_proj}

@router.post("/projects/{project_id}/applause")
async def clap_project(project_id: str):
    for p in SHOWCASE_PROJECTS:
        if p["id"] == project_id:
            p["likes"] += 1
            return {"status": "success", "likes": p["likes"]}
    raise HTTPException(status_code=404, detail="Project not found")

@router.post("/projects/{project_id}/comments")
async def add_comment(project_id: str, req: CommentCreateRequest):
    if not req.text.strip():
        raise HTTPException(status_code=400, detail="Comment text cannot be empty.")
    
    for p in SHOWCASE_PROJECTS:
        if p["id"] == project_id:
            comment = {
                "id": f"c-{int(time.time()*1000)}",
                "author": req.author or "Elena Rostova",
                "text": req.text,
                "timestamp": "Just now"
            }
            p["comments"].append(comment)
            return {"status": "success", "comment": comment}
    raise HTTPException(status_code=404, detail="Project not found")
