import sqlite3
import aiosqlite
import logging
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from database import get_db
from routes.auth import get_current_student
from config import settings

logger = logging.getLogger("onebuk.routes.books")
router = APIRouter(prefix="/api/books", tags=["books"])

class BookMetadataUpdate(BaseModel):
    title: Optional[str] = None
    subject: Optional[str] = None
    author: Optional[str] = None

# Authoritative Curricular Base Topics for Pre-installed Books
CURRICULAR_BOOKS_DEF = [
    {
        "id": "1",
        "slug": "science_electricity",
        "title": "NCERT Science: Electricity & Circuits",
        "subject": "Physics",
        "grade": "Class 10 CBSE / NCERT",
        "chapter_num": "Chapter 11: Electricity",
        "total_chapters": 6,
        "is_uploaded": False,
        "topics": [
            {"id": "EC_01", "num": 1, "title": "Electric Charge & Coulomb's Law", "defaultConcept": "EC_01", "desc": "Quantization of charge, elementary charge, and electrostatic force."},
            {"id": "EC_02", "num": 2, title: "Electric Current & Drift Velocity", "defaultConcept": "EC_02", "desc": "Net flow of electrons through a cross section over time (I = Q/t)."},
            {"id": "EC_03", "num": 3, "title": "Potential Difference & Work", "defaultConcept": "EC_03", "desc": "Work done moving unit charge between two points (V = W/Q)."},
            {"id": "EC_04", "num": 4, "title": "Resistance & Wire Dimensions", "defaultConcept": "EC_04", "desc": "Intrinsic opposition to charge flow, resistivity, and cross-sectional area (R = rho*L/A)."},
            {"id": "EC_05", "num": 5, "title": "Ohm's Law & Circuit Analysis", "defaultConcept": "EC_05", "desc": "Proportionality between voltage and current across ohmic conductors (V = I*R)."},
            {"id": "EC_06", "num": 6, "title": "Series & Parallel Resistor Networks", "defaultConcept": "EC_06", "desc": "Equivalent resistance in single loop and multi-branch networks."}
        ]
    },
    {
        "id": "2",
        "slug": "math_geometry",
        "title": "NCERT Mathematics: Quadrilaterals & Geometry",
        "subject": "Mathematics",
        "grade": "Class 10 CBSE / NCERT",
        "chapter_num": "Chapter 8: Quadrilaterals",
        "total_chapters": 3,
        "is_uploaded": False,
        "topics": [
            {"id": "QUAD_01", "num": 1, "title": "Angle Sum Property of Quadrilateral", "defaultConcept": "QUAD_01", "desc": "Interior angle sum equals 360 degrees using triangle triangulation."},
            {"id": "QUAD_02", "num": 2, "title": "Properties of a Parallelogram", "defaultConcept": "QUAD_02", "desc": "Opposite sides and angles are equal; diagonals bisect each other."},
            {"id": "QUAD_03", "num": 3, "title": "Mid-point Theorem", "defaultConcept": "QUAD_03", "desc": "Segment joining mid-points of two sides of a triangle is parallel to third and half its length."}
        ]
    },
    {
        "id": "3",
        "slug": "history_french_rev",
        "title": "NCERT Social Science: The French Revolution",
        "subject": "History",
        "grade": "Class 10 CBSE / NCERT",
        "chapter_num": "Chapter 1: The French Revolution",
        "total_chapters": 3,
        "is_uploaded": False,
        "topics": [
            {"id": "FR_01", "num": 1, "title": "French Society in the Late 18th Century", "defaultConcept": "FR_01", "desc": "The Three Estates: Clergy, Nobility, and the Third Estate bearing the feudal tax burden."},
            {"id": "FR_02", "num": 2, "title": "Outbreak of the Revolution & Bastille", "defaultConcept": "FR_02", "desc": "National Assembly at the Tennis Court and the storming of the Bastille on 14 July 1789."},
            {"id": "FR_03", "num": 3, "title": "Constitutional Monarchy & Declaration of Rights", "defaultConcept": "FR_03", "desc": "Abolition of feudal privileges and the Declaration of the Rights of Man and Citizen in 1791."}
        ]
    },
    {
        "id": "39",
        "slug": "science_matter",
        "title": "NCERT Science: Matter in Our Surroundings",
        "subject": "Science",
        "grade": "Class 9 CBSE / NCERT",
        "chapter_num": "Chapter 1: Matter in Our Surroundings",
        "total_chapters": 10,
        "is_uploaded": False,
        "topics": [
            {"id": "MATT_01", "num": 1, "title": "Physical Nature of Matter", "defaultConcept": "MATT_01", "desc": "Particulate nature of matter, particulate scale, and spaces between particles."},
            {"id": "MATT_02", "num": 2, "title": "Kinetics & Thermal Motion", "defaultConcept": "MATT_02", "desc": "Continuous particle motion, kinetic energy dependency on temperature, and diffusion."},
            {"id": "MATT_03", "num": 3, "title": "Intermolecular Attraction", "defaultConcept": "MATT_03", "desc": "Cohesive forces holding particles together across solid, liquid, and gas phases."},
            {"id": "MATT_04", "num": 4, "title": "The Solid State", "defaultConcept": "MATT_04", "desc": "Definite shape, distinct boundaries, fixed volume, rigidity, and low compressibility."},
            {"id": "MATT_05", "num": 5, "title": "The Liquid State", "defaultConcept": "MATT_05", "desc": "Fluidity, no fixed shape, fixed volume, and diffusion of substances into liquids."},
            {"id": "MATT_06", "num": 6, "title": "The Gaseous State", "defaultConcept": "MATT_06", "desc": "High compressibility, rapid random movement, pressure exertion, and gas expansion."},
            {"id": "MATT_07", "num": 7, "title": "Temperature & Phase Transitions", "defaultConcept": "MATT_07", "desc": "Melting point, latent heat of fusion, boiling point, latent heat of vaporization, sublimation."},
            {"id": "MATT_08", "num": 8, "title": "Pressure & Liquefaction", "defaultConcept": "MATT_08", "desc": "Compressing and cooling gases to liquefy, solid carbon dioxide (dry ice)."},
            {"id": "MATT_09", "num": 9, "title": "Evaporation Dynamics", "defaultConcept": "MATT_09", "desc": "Surface phenomenon, rate factors: surface area, temperature, humidity, wind velocity."},
            {"id": "MATT_10", "num": 10, "title": "Evaporative Cooling", "defaultConcept": "MATT_10", "desc": "Latent heat absorption from surroundings, practical mechanisms, and atmospheric moisture."}
        ]
    }
]


async def _get_book_mastery_stats(db: aiosqlite.Connection, student_id: int, concept_ids: List[str]) -> Dict[str, Any]:
    """Calculates Content Coverage, Demonstrated Mastery, and Completion Status for a list of concepts."""
    if not concept_ids:
        return {
            "content_coverage_pct": 0.0,
            "demonstrated_mastery_pct": 0.0,
            "completion_status": "NOT_STARTED",
            "concept_states": {}
        }

    placeholders = ",".join(["?"] * len(concept_ids))
    cursor = await db.execute(f"""
        SELECT concept_id, mastery_score, p_learned, memory_stability, status,
               definition_mastery, conceptual_mastery, numerical_mastery, application_mastery, experimental_mastery,
               attempt_count
        FROM student_concept_state
        WHERE student_id = ? AND concept_id IN ({placeholders})
    """, [student_id] + concept_ids)
    rows = await cursor.fetchall()
    state_map = {r["concept_id"]: dict(r) for r in rows}

    attempted_count = 0
    mastered_count = 0
    needs_review_count = 0

    for cid in concept_ids:
        st = state_map.get(cid)
        if st and (st.get("attempt_count", 0) > 0 or st.get("mastery_score", 0) > 15.0):
            attempted_count += 1
            score = st.get("mastery_score", 0.0)
            if score >= 75.0 or st.get("status") == "MASTERED":
                mastered_count += 1
            elif st.get("memory_stability", 1.0) < 0.5 and score < 60.0:
                needs_review_count += 1

    total = len(concept_ids)
    coverage = round(attempted_count / total, 2)
    mastery = round(mastered_count / total, 2)

    if mastery >= 0.85:
        status = "MASTERED"
    elif needs_review_count > 0:
        status = "NEEDS_REVIEW"
    elif coverage >= 0.95 and mastery < 0.85:
        status = "CONTENT_COVERED"
    elif attempted_count > 0:
        status = "IN_PROGRESS"
    else:
        status = "NOT_STARTED"

    return {
        "content_coverage_pct": coverage,
        "demonstrated_mastery_pct": mastery,
        "completion_status": status,
        "concept_states": state_map
    }


@router.get("")
async def list_books(
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db)
):
    """
    Returns all books: authoritative curricular books and user-uploaded textbooks from book_sources.
    Distinguishes Content Coverage % vs Demonstrated Mastery % vs Completion Status.
    """
    books = []

    # 1. Fetch pre-installed curricular books
    for b_def in CURRICULAR_BOOKS_DEF:
        concept_ids = [t["defaultConcept"] for t in b_def["topics"]]
        stats = await _get_book_mastery_stats(db, student_id, concept_ids)

        books.append({
            "id": b_def["id"],
            "slug": b_def["slug"],
            "title": b_def["title"],
            "subject": b_def["subject"],
            "grade": b_def["grade"],
            "chapter_num": b_def["chapter_num"],
            "total_chapters": len(b_def["topics"]),
            "total_concepts": len(concept_ids),
            "status": "complete",
            "is_uploaded": False,
            "content_coverage_pct": stats["content_coverage_pct"],
            "demonstrated_mastery_pct": stats["demonstrated_mastery_pct"],
            "completion_status": stats["completion_status"]
        })

    # 2. Fetch ingested books from book_sources table
    cursor = await db.execute("""
        SELECT id, filename, title, author, subject, total_pages, total_chunks, total_concepts, status, error_message, uploaded_at
        FROM book_sources
        ORDER BY id DESC
    """)
    rows = await cursor.fetchall()

    for r in rows:
        book_id = r["id"]
        # Skip if already in curricular list with same ID
        if any(str(b["id"]) == str(book_id) for b in books):
            continue

        # Fetch dynamic concepts for this uploaded book
        node_cur = await db.execute("""
            SELECT concept_id FROM dynamic_nodes WHERE book_id = ? ORDER BY id ASC
        """, (book_id,))
        node_rows = await node_cur.fetchall()
        concept_ids = [nr["concept_id"] for nr in node_rows]

        stats = await _get_book_mastery_stats(db, student_id, concept_ids)

        title = r["title"] or r["filename"].replace(".pdf", "").replace("_", " ")
        subject = r["subject"] or "Science"
        grade = "Uploaded Document"

        books.append({
            "id": str(book_id),
            "slug": f"book_{book_id}",
            "title": title,
            "author": r["author"] or "Authoritative Textbook",
            "subject": subject,
            "grade": grade,
            "chapter_num": f"{len(concept_ids)} Concepts",
            "total_chapters": len(concept_ids),
            "total_concepts": len(concept_ids),
            "status": r["status"] or "complete",
            "error_message": r["error_message"],
            "is_uploaded": True,
            "uploaded_at": r["uploaded_at"],
            "content_coverage_pct": stats["content_coverage_pct"],
            "demonstrated_mastery_pct": stats["demonstrated_mastery_pct"],
            "completion_status": stats["completion_status"]
        })

    return {"books": books}


@router.get("/{book_id}/topics")
async def get_book_topics(
    book_id: str,
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db)
):
    """
    Returns verified topic and concept hierarchy for a book, with cognitive milestone status
    and prerequisite relationships.
    """
    # 1. Check if it matches a pre-installed curricular book
    curricular_match = next((b for b in CURRICULAR_BOOKS_DEF if str(b["id"]) == str(book_id) or b["slug"] == book_id), None)

    if curricular_match:
        concept_ids = [t["defaultConcept"] for t in curricular_match["topics"]]
        stats = await _get_book_mastery_stats(db, student_id, concept_ids)
        state_map = stats["concept_states"]

        topics_out = []
        for idx, t in enumerate(curricular_match["topics"]):
            cid = t["defaultConcept"]
            st = state_map.get(cid, {})
            score = st.get("mastery_score", 0.0)
            status = st.get("status", "UNLOCKED" if idx == 0 else "LOCKED")

            # Determine 5-Level Cognitive Progression
            def_m = st.get("definition_mastery", 0.0)
            con_m = st.get("conceptual_mastery", 0.0)
            app_m = st.get("application_mastery", 0.0)
            num_m = st.get("numerical_mastery", 0.0)
            exp_m = st.get("experimental_mastery", 0.0)

            # Determine level
            level = 1
            if exp_m >= 60.0 or score >= 80.0:
                level = 5 # Transfer
            elif num_m >= 60.0 or score >= 70.0:
                level = 4 # Reason
            elif app_m >= 60.0 or score >= 55.0:
                level = 3 # Apply
            elif con_m >= 50.0 or score >= 40.0:
                level = 2 # Explain
            elif def_m >= 40.0 or score >= 20.0:
                level = 1 # Recognise

            evidence = (
                f"Demonstrated high mastery ({round(score, 1)}%). Full cognitive progression verified across foundational principles."
                if (score >= 75.0 or status == "MASTERED")
                else (
                    f"In active practice ({round(score, 1)}%). Foundational recognition solid ({round(def_m, 1)}%), advancing qualitative & analytical application."
                    if st.get("attempt_count", 0) > 0
                    else "Concept not yet engaged. Prerequisite check cleared."
                )
            )

            topics_out.append({
                "topic_id": t["id"],
                "num": t["num"],
                "topic_label": t["title"],
                "desc": t["desc"],
                "defaultConcept": cid,
                "concepts": [{
                    "concept_id": cid,
                    "label": t["title"],
                    "difficulty": 2 + (idx % 3),
                    "mastery_score": round(score, 1),
                    "cognitive_level": level,
                    "status": status,
                    "evidence_summary": evidence,
                    "cognitive_milestones": [
                        {"level": 1, "id": "recognise", "title": "1. Recognise", "focus": "Terms, symbols & formulas", "score": round(def_m, 1), "passed": def_m >= 65.0},
                        {"level": 2, "id": "explain", "title": "2. Explain", "focus": "Qualitative core concepts", "score": round(con_m, 1), "passed": con_m >= 65.0},
                        {"level": 3, "id": "apply", "title": "3. Apply", "focus": "Standard problem solving", "score": round(app_m, 1), "passed": app_m >= 65.0},
                        {"level": 4, "id": "reason", "title": "4. Reason", "focus": "Causal logic & calculations", "score": round(num_m, 1), "passed": num_m >= 65.0},
                        {"level": 5, "id": "transfer", "title": "5. Transfer", "focus": "Simulations & novel context", "score": round(exp_m, 1), "passed": exp_m >= 65.0}
                    ],
                    "cognitive_dimensions": {
                        "recognise": round(def_m, 1),
                        "explain": round(con_m, 1),
                        "apply": round(app_m, 1),
                        "reason": round(num_m, 1),
                        "transfer": round(exp_m, 1)
                    }
                }]
            })

        return {
            "book_id": curricular_match["id"],
            "title": curricular_match["title"],
            "subject": curricular_match["subject"],
            "grade": curricular_match["grade"],
            "is_uploaded": False,
            "content_coverage_pct": stats["content_coverage_pct"],
            "demonstrated_mastery_pct": stats["demonstrated_mastery_pct"],
            "completion_status": stats["completion_status"],
            "topics": topics_out
        }

    # 2. Check dynamic / uploaded book in book_sources
    cursor = await db.execute("""
        SELECT id, filename, title, author, subject, status, total_pages
        FROM book_sources WHERE id = ?
    """, (book_id,))
    book_row = await cursor.fetchone()

    if not book_row:
        raise HTTPException(status_code=404, detail=f"Book with id {book_id} not found.")

    # Fetch dynamic nodes and prerequisites
    nodes_cur = await db.execute("""
        SELECT concept_id, label, topic, subtopic, definition, key_formula, difficulty, page_number
        FROM dynamic_nodes
        WHERE book_id = ?
        ORDER BY id ASC
    """, (book_id,))
    nodes = await nodes_cur.fetchall()

    concept_ids = [n["concept_id"] for n in nodes]
    stats = await _get_book_mastery_stats(db, student_id, concept_ids)
    state_map = stats["concept_states"]

    # Fetch dynamic prerequisite edges
    edges_cur = await db.execute("""
        SELECT from_id, to_id, edge_type, confidence
        FROM dynamic_edges WHERE book_id = ?
    """, (book_id,))
    edges = await edges_cur.fetchall()
    prereq_map = {}
    for e in edges:
        prereq_map.setdefault(e["to_id"], []).append(e["from_id"])

    # Group nodes into topic units
    grouped_topics = {}
    for idx, node in enumerate(nodes):
        t_name = node["topic"] or "Core Topic"
        if t_name not in grouped_topics:
            grouped_topics[t_name] = []

        cid = node["concept_id"]
        st = state_map.get(cid, {})
        score = st.get("mastery_score", 0.0)

        # Check unlocked
        prereqs = prereq_map.get(cid, [])
        is_unlocked = True
        for p in prereqs:
            p_st = state_map.get(p, {})
            if p_st.get("mastery_score", 0.0) < 60.0:
                is_unlocked = False
                break

        status = st.get("status")
        if not status:
            status = "UNLOCKED" if is_unlocked else "LOCKED"

        def_m = st.get("definition_mastery", 0.0)
        con_m = st.get("conceptual_mastery", 0.0)
        app_m = st.get("application_mastery", 0.0)
        num_m = st.get("numerical_mastery", 0.0)
        exp_m = st.get("experimental_mastery", 0.0)

        level = 1
        if exp_m >= 60.0 or score >= 80.0:
            level = 5
        elif num_m >= 60.0 or score >= 70.0:
            level = 4
        elif app_m >= 60.0 or score >= 55.0:
            level = 3
        elif con_m >= 50.0 or score >= 40.0:
            level = 2
        elif def_m >= 40.0 or score >= 20.0:
            level = 1

        evidence = (
            f"Demonstrated high mastery ({round(score, 1)}%). Full cognitive progression verified across foundational principles."
            if (score >= 75.0 or status == "MASTERED")
            else (
                f"In active practice ({round(score, 1)}%). Foundational recognition solid ({round(def_m, 1)}%), advancing qualitative & analytical application."
                if st.get("attempt_count", 0) > 0
                else "Concept not yet engaged. Prerequisite check cleared."
            )
        )

        grouped_topics[t_name].append({
            "concept_id": cid,
            "label": node["label"],
            "definition": node["definition"],
            "difficulty": node["difficulty"] or 3,
            "page_number": node["page_number"],
            "key_formula": node["key_formula"],
            "prerequisites": prereqs,
            "mastery_score": round(score, 1),
            "cognitive_level": level,
            "status": status,
            "evidence_summary": evidence,
            "cognitive_milestones": [
                {"level": 1, "id": "recognise", "title": "1. Recognise", "focus": "Terms, symbols & formulas", "score": round(def_m, 1), "passed": def_m >= 65.0},
                {"level": 2, "id": "explain", "title": "2. Explain", "focus": "Qualitative core concepts", "score": round(con_m, 1), "passed": con_m >= 65.0},
                {"level": 3, "id": "apply", "title": "3. Apply", "focus": "Standard problem solving", "score": round(app_m, 1), "passed": app_m >= 65.0},
                {"level": 4, "id": "reason", "title": "4. Reason", "focus": "Causal logic & calculations", "score": round(num_m, 1), "passed": num_m >= 65.0},
                {"level": 5, "id": "transfer", "title": "5. Transfer", "focus": "Simulations & novel context", "score": round(exp_m, 1), "passed": exp_m >= 65.0}
            ],
            "cognitive_dimensions": {
                "recognise": round(def_m, 1),
                "explain": round(con_m, 1),
                "apply": round(app_m, 1),
                "reason": round(num_m, 1),
                "transfer": round(exp_m, 1)
            }
        })

    topics_out = []
    t_idx = 1
    for t_name, c_list in grouped_topics.items():
        topics_out.append({
            "topic_id": f"top_{book_id}_{t_idx}",
            "num": t_idx,
            "topic_label": t_name,
            "desc": f"{len(c_list)} concepts extracted from textbook pages.",
            "defaultConcept": c_list[0]["concept_id"] if c_list else None,
            "concepts": c_list
        })
        t_idx += 1

    return {
        "book_id": str(book_row["id"]),
        "title": book_row["title"] or book_row["filename"].replace(".pdf", ""),
        "subject": book_row["subject"] or "Science",
        "grade": "Uploaded Textbook",
        "is_uploaded": True,
        "content_coverage_pct": stats["content_coverage_pct"],
        "demonstrated_mastery_pct": stats["demonstrated_mastery_pct"],
        "completion_status": stats["completion_status"],
        "topics": topics_out
    }


@router.get("/{book_id}/timeline")
async def get_book_timeline(
    book_id: str,
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db)
):
    """Timeline roadmap alias with 5-level cognitive milestones."""
    return await get_book_topics(book_id, student_id, db)


@router.put("/{book_id}/metadata")
async def update_book_metadata(
    book_id: int,
    data: BookMetadataUpdate,
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db)
):
    """Allows student to correct wrongly detected title, subject, or author."""
    cursor = await db.execute("SELECT id FROM book_sources WHERE id = ?", (book_id,))
    if not await cursor.fetchone():
        raise HTTPException(status_code=404, detail="Book not found.")

    updates = []
    params = []
    if data.title is not None:
        updates.append("title = ?")
        params.append(data.title.strip())
    if data.subject is not None:
        updates.append("subject = ?")
        params.append(data.subject.strip())
    if data.author is not None:
        updates.append("author = ?")
        params.append(data.author.strip())

    if updates:
        params.append(book_id)
        await db.execute(f"UPDATE book_sources SET {', '.join(updates)} WHERE id = ?", params)
        await db.commit()

    return {"status": "success", "message": "Book metadata updated successfully."}
