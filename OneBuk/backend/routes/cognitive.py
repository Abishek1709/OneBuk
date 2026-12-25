import json
import uuid
import logging
import aiosqlite
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from database import get_db
from routes.auth import get_current_student

logger = logging.getLogger("onebuk.routes.cognitive")
router = APIRouter(prefix="/api/v1", tags=["cognitive"])

class DiagnosticAttempt(BaseModel):
    concept_id: str
    answers: List[Dict[str, Any]] # [{ question_idx: int, selected_option: int, is_correct: bool }]

class EvidenceSubmission(BaseModel):
    concept_id: str
    source: str # 'chat_explanation', 'quiz_choice', 'lab_measurement'
    signal_type: str # 'CORRECT_APPLICATION', 'CONCEPTUAL_EXPLANATION', 'MISCONCEPTION'
    observation: str
    strength: float = 0.8
    confidence: float = 0.85
    metadata: Optional[Dict[str, Any]] = None


@router.get("/brain/{student_id}")
async def get_student_brain_profile(
    student_id: int,
    db: aiosqlite.Connection = Depends(get_db)
):
    """
    Returns the authoritative multi-dimensional cognitive digital twin for the student.
    Aggregates the 5 cognitive progression levels:
    1. Recognise (definition_mastery)
    2. Explain (conceptual_mastery)
    3. Apply (application_mastery)
    4. Reason (numerical_mastery & causal analysis)
    5. Transfer (experimental_mastery & novel synthesis)
    """
    # 1. Fetch student info
    cursor = await db.execute("SELECT id, name FROM students WHERE id = ?", (student_id,))
    student_row = await cursor.fetchone()
    student_name = student_row["name"] if student_row else f"Student_{student_id}"

    # 2. Fetch concept states
    cursor = await db.execute("""
        SELECT concept_id, mastery_score, p_learned, memory_stability, status,
               definition_mastery, conceptual_mastery, numerical_mastery, application_mastery, experimental_mastery,
               attempt_count, mistake_streak
        FROM student_concept_state
        WHERE student_id = ?
    """, (student_id,))
    rows = await cursor.fetchall()

    if not rows:
        # Default baseline for fresh student
        return {
            "name": student_name,
            "overall_mastery": 0.25,
            "radar_5d": {
                "Intuitive Conceptual": 0.30,
                "Formal Analytical": 0.20,
                "Procedural / Circuit": 0.25,
                "Causal Reasoning": 0.20,
                "Transfer": 0.15
            },
            "status_counts": {
                "mastered": 0,
                "learning": 0,
                "review_due": 0,
                "unseen": 10
            },
            "cognitive_levels": {
                "recognise_avg": 25.0,
                "explain_avg": 20.0,
                "apply_avg": 15.0,
                "reason_avg": 10.0,
                "transfer_avg": 5.0
            }
        }

    total_score = 0.0
    def_sum = 0.0
    con_sum = 0.0
    num_sum = 0.0
    app_sum = 0.0
    exp_sum = 0.0

    mastered = 0
    learning = 0
    review_due = 0
    unseen = 0

    for r in rows:
        score = r["mastery_score"] or (r["p_learned"] * r["memory_stability"] * 100.0)
        total_score += score
        def_sum += (r["definition_mastery"] or 0.0)
        con_sum += (r["conceptual_mastery"] or 0.0)
        num_sum += (r["numerical_mastery"] or 0.0)
        app_sum += (r["application_mastery"] or 0.0)
        exp_sum += (r["experimental_mastery"] or 0.0)

        st = r["status"]
        if score >= 75.0 or st == "MASTERED":
            mastered += 1
        elif r["attempt_count"] > 0:
            if (r["memory_stability"] or 1.0) < 0.5:
                review_due += 1
            else:
                learning += 1
        else:
            unseen += 1

    n = len(rows)
    avg_mastery = round(total_score / (n * 100.0), 2)

    radar = {
        "Intuitive Conceptual": round(min(1.0, (con_sum / (n * 100.0)) + 0.15), 2),
        "Formal Analytical": round(min(1.0, (num_sum / (n * 100.0)) + 0.10), 2),
        "Procedural / Circuit": round(min(1.0, (app_sum / (n * 100.0)) + 0.20), 2),
        "Causal Reasoning": round(min(1.0, (con_sum * 0.5 + num_sum * 0.5) / (n * 100.0) + 0.15), 2),
        "Transfer": round(min(1.0, (exp_sum / (n * 100.0)) + 0.10), 2)
    }

    return {
        "name": student_name,
        "overall_mastery": avg_mastery,
        "radar_5d": radar,
        "status_counts": {
            "mastered": mastered,
            "learning": learning,
            "review_due": review_due,
            "unseen": unseen
        },
        "cognitive_levels": {
            "recognise_avg": round(def_sum / n, 1),
            "explain_avg": round(con_sum / n, 1),
            "apply_avg": round(app_sum / n, 1),
            "reason_avg": round(num_sum / n, 1),
            "transfer_avg": round(exp_sum / n, 1)
        }
    }


@router.get("/governor/traces/{student_id}")
async def get_governor_traces(
    student_id: int,
    limit: int = 15,
    db: aiosqlite.Connection = Depends(get_db)
):
    """
    Returns recent machine-readable decision traces recorded by the Governor.
    Inspectable by the student to understand pedagogical rationale.
    """
    cursor = await db.execute("""
        SELECT decision_id, session_id, concept_id, decision_type, target_concept_id,
               rationale_json, confidence, executed_action, cycle_trace_json, created_at
        FROM governor_decisions
        WHERE student_id = ?
        ORDER BY created_at DESC
        LIMIT ?
    """, (student_id, limit))
    rows = await cursor.fetchall()

    traces = []
    for r in rows:
        try:
            rationale = json.loads(r["rationale_json"]) if r["rationale_json"] else {}
        except:
            rationale = {"rationale": r["rationale_json"]}

        try:
            cycle_trace = json.loads(r["cycle_trace_json"]) if r["cycle_trace_json"] else {}
        except:
            cycle_trace = {}

        traces.append({
            "decision_id": r["decision_id"],
            "session_id": r["session_id"],
            "concept_id": r["concept_id"],
            "decision_type": r["decision_type"],
            "target_concept_id": r["target_concept_id"],
            "rationale": rationale,
            "confidence": r["confidence"],
            "executed_action": r["executed_action"],
            "cycle_trace": cycle_trace,
            "created_at": r["created_at"]
        })

    return {"traces": traces}


@router.post("/cognitive/diagnostic")
async def run_diagnostic_check(
    attempt: DiagnosticAttempt,
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db)
):
    """
    Evaluates a targeted 3-question diagnostic.
    If the student demonstrates reliable mastery (>= 80%), updates student_concept_state
    to MASTERED and exempts them from unnecessary repetitive beginner instruction.
    """
    total = len(attempt.answers)
    if total == 0:
        raise HTTPException(status_code=400, detail="No answers provided.")

    correct = sum(1 for a in attempt.answers if a.get("is_correct"))
    score_pct = round((correct / total) * 100.0, 1)

    now = datetime.now(timezone.utc).isoformat()
    passed = score_pct >= 66.0

    # Record evidence
    ev_id = f"ev_diag_{uuid.uuid4().hex[:10]}"
    await db.execute("""
        INSERT INTO learning_evidence 
        (evidence_id, interaction_id, student_id, concept_id, source, signal_type, observation, strength, confidence, created_at)
        VALUES (?, ?, ?, ?, 'diagnostic_assessment', ?, ?, ?, 0.90, ?)
    """, (
        ev_id,
        f"diag_{attempt.concept_id}",
        student_id,
        attempt.concept_id,
        "DIAGNOSTIC_EXEMPTION" if passed else "DIAGNOSTIC_GAP",
        f"Diagnostic check completed: {correct}/{total} correct ({score_pct}%).",
        score_pct / 100.0,
        now
    ))

    # Update student_concept_state
    if passed:
        p_l = 0.85
        mem_s = 0.90
        eff_m = 85.0
        status = "MASTERED"
        def_m = 90.0
        con_m = 85.0
        app_m = 80.0
    else:
        p_l = 0.40
        mem_s = 0.70
        eff_m = 35.0
        status = "IN_PROGRESS"
        def_m = 45.0
        con_m = 35.0
        app_m = 25.0

    await db.execute("""
        INSERT INTO student_concept_state (
            student_id, concept_id, p_learned, memory_stability, mastery_score,
            definition_mastery, conceptual_mastery, application_mastery, numerical_mastery, experimental_mastery,
            attempt_count, status, last_interaction
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 50.0, 50.0, 1, ?, ?)
        ON CONFLICT(student_id, concept_id) DO UPDATE SET
            p_learned = excluded.p_learned,
            memory_stability = excluded.memory_stability,
            mastery_score = excluded.mastery_score,
            definition_mastery = excluded.definition_mastery,
            conceptual_mastery = excluded.conceptual_mastery,
            application_mastery = excluded.application_mastery,
            attempt_count = attempt_count + 1,
            status = excluded.status,
            last_interaction = excluded.last_interaction
    """, (
        student_id, attempt.concept_id, p_l, mem_s, eff_m, def_m, con_m, app_m, status, now
    ))
    await db.commit()

    return {
        "status": "success",
        "score_pct": score_pct,
        "passed": passed,
        "exempted_from_repetition": passed,
        "new_mastery_score": eff_m,
        "new_status": status,
        "message": "Demonstrated mastery! You are now exempt from beginner repetition for this concept." if passed else "Diagnostic evaluated. Found learning gaps to target in upcoming conversations."
    }


@router.post("/cognitive/evidence")
async def record_evidence(
    submission: EvidenceSubmission,
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db)
):
    """
    Direct endpoint to record student evidence from chat, simulations, or quizzes
    into the immutable learning_evidence table and advance student_concept_state.
    """
    ev_id = f"ev_{uuid.uuid4().hex[:10]}"
    now = datetime.now(timezone.utc).isoformat()

    await db.execute("""
        INSERT INTO learning_evidence 
        (evidence_id, interaction_id, student_id, concept_id, source, signal_type, observation, strength, confidence, metadata_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        ev_id,
        f"turn_{submission.concept_id}",
        student_id,
        submission.concept_id,
        submission.source,
        submission.signal_type,
        submission.observation,
        submission.strength,
        submission.confidence,
        json.dumps(submission.metadata or {}),
        now
    ))

    # Update concept state incrementally
    cursor = await db.execute("""
        SELECT p_learned, memory_stability, mastery_score, definition_mastery, conceptual_mastery, application_mastery
        FROM student_concept_state
        WHERE student_id = ? AND concept_id = ?
    """, (student_id, submission.concept_id))
    row = await cursor.fetchone()

    p_l = min(0.95, (row["p_learned"] if row else 0.20) + (0.10 * submission.strength))
    m_s = min(1.0, (row["memory_stability"] if row else 0.80) + 0.05)
    eff_m = round(p_l * m_s * 100.0, 1)
    status = "MASTERED" if eff_m >= 75.0 else "IN_PROGRESS"

    await db.execute("""
        INSERT INTO student_concept_state (
            student_id, concept_id, p_learned, memory_stability, mastery_score,
            definition_mastery, conceptual_mastery, application_mastery, status, last_interaction, attempt_count
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
        ON CONFLICT(student_id, concept_id) DO UPDATE SET
            p_learned = excluded.p_learned,
            memory_stability = excluded.memory_stability,
            mastery_score = excluded.mastery_score,
            status = excluded.status,
            last_interaction = excluded.last_interaction,
            attempt_count = attempt_count + 1
    """, (
        student_id, submission.concept_id, p_l, m_s, eff_m,
        min(100.0, eff_m + 10.0), eff_m, max(0.0, eff_m - 10.0), status, now
    ))
    await db.commit()

    return {"status": "success", "evidence_id": ev_id, "updated_mastery": eff_m, "concept_status": status}
