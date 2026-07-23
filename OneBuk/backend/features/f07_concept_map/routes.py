from fastapi import APIRouter, Depends
from database import get_db
from routes.auth import get_current_student
from models.concept_graph import ConceptGraph
import aiosqlite
import logging

logger = logging.getLogger("onebuk.routes.graph")

router = APIRouter(prefix="/api/graph", tags=["graph"])
_static_graph = ConceptGraph()
_graph_builder = None   # lazy-loaded to avoid import errors before pipeline is ready


def _get_graph_builder():
    global _graph_builder
    if _graph_builder is None:
        from features.f02_pdf_brain.graph_builder import GraphBuilder
        _graph_builder = GraphBuilder()
    return _graph_builder


async def get_student_mastery(student_id: int, db: aiosqlite.Connection) -> dict:
    cursor = await db.execute(
        "SELECT concept_id, level FROM mastery WHERE student_id = ?", (student_id,)
    )
    return {r["concept_id"]: r["level"] for r in await cursor.fetchall()}


@router.get("")
async def get_graph(
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db),
):
    mastery = await get_student_mastery(student_id, db)

    # Check for completed dynamic books
    cursor = await db.execute(
        "SELECT COUNT(*) as n FROM book_sources WHERE status = 'complete'"
    )
    row = await cursor.fetchone()
    has_dynamic = row["n"] > 0 if row else False

    if has_dynamic:
        try:
            builder = _get_graph_builder()
            graph_data = await builder.get_unified_graph(db, mastery, student_id)
        except Exception as e:
            logger.error(f"Graph builder failed: {e}", exc_info=True)
            # Fallback to static if builder fails
            graph_data = _static_graph.get_graph_for_student(mastery)
    else:
        graph_data = _static_graph.get_graph_for_student(mastery)

    recommended = _static_graph.get_recommended_next(mastery)
    return {**graph_data, "recommended": recommended}


@router.get("/node/{concept_id}")
async def get_node(
    concept_id: str,
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db),
):
    from fastapi import HTTPException

    mastery = await get_student_mastery(student_id, db)

    # Check static graph first
    node = _static_graph.get_node(concept_id)

    # Check dynamic nodes if not found in static
    if not node:
        cursor = await db.execute(
            """SELECT concept_id as id, label, topic, definition as description,
                      difficulty, estimated_minutes, color, key_formula
               FROM dynamic_nodes WHERE concept_id = ?""",
            (concept_id,)
        )
        row = await cursor.fetchone()
        if row:
            node = dict(row)
        else:
            raise HTTPException(status_code=404, detail="Concept not found")

    prereqs = _static_graph.get_prerequisites(concept_id)
    # Also check dynamic edges
    cursor = await db.execute(
        "SELECT from_id FROM dynamic_edges WHERE to_id = ? AND edge_type = 'prerequisite'",
        (concept_id,)
    )
    dynamic_prereqs = [r["from_id"] for r in await cursor.fetchall()]
    all_prereqs = list(set(prereqs + dynamic_prereqs))

    return {
        **node,
        "mastery": mastery.get(concept_id, 0.0),
        "unlocked": not all_prereqs or all(mastery.get(p, 0.0) >= 0.6 for p in all_prereqs),
        "prerequisites": all_prereqs,
    }
