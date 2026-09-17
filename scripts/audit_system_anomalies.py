"""
OneBuk / IAECLS — Administrative Anomaly & Friction Auditor (Phase 6.4)
======================================================================
Scans SQLite database for:
1. Persistent misconception loops (learner stuck on same misconception >= 3 times).
2. Stagnant mastery streaks (>= 5 attempts with negligible mastery gain).
3. Abandoned or lingering learning sessions (> 24 hours open).
Emits formal machine-readable proposals into improvement_proposals table.
Usage:
    python scripts/audit_system_anomalies.py [--db DATABASE/onebuk.db]
"""

import sys
import json
import uuid
import sqlite3
import argparse
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, List

# Ensure UTF-8 output on Windows
if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

DB_PATH = PROJECT_ROOT / "DATABASE" / "onebuk.db"


def audit_anomalies(db_path: Path) -> Dict[str, Any]:
    print(f"🔍 Auditing system database at: {db_path}")
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row

    anomalies_detected = []
    proposals_created = 0

    # 1. Audit Persistent Misconception Loops
    cursor = conn.cursor()
    cursor.execute("""
        SELECT student_id, concept_id, metadata_json, count(*) as count
        FROM learning_evidence
        WHERE signal_type = 'SYSTEMATIC_MISCONCEPTION'
        GROUP BY student_id, concept_id
        HAVING count >= 3;
    """)
    misc_loops = cursor.fetchall()

    for row in misc_loops:
        student_id = row["student_id"]
        concept_id = row["concept_id"]
        count = row["count"]
        anomaly = {
            "type": "PERSISTENT_MISCONCEPTION_LOOP",
            "student_id": student_id,
            "concept_id": concept_id,
            "occurrence_count": count,
            "description": f"Student {student_id} triggered misconception in {concept_id} {count} times without resolution."
        }
        anomalies_detected.append(anomaly)

        # Propose intervention in improvement_proposals table
        prop_id = f"prop_{uuid.uuid4().hex[:12]}"
        cursor.execute("""
            INSERT INTO improvement_proposals 
            (proposal_id, proposing_agent, proposal_type, proposal_payload, evaluation_score, status, human_approved)
            VALUES (?, 'SYSTEM_ANOMALY_AUDITOR', 'SCAFFOLDING_REVISION', ?, 0.85, 'PENDING', 0)
        """, (
            prop_id,
            json.dumps({
                "student_id": student_id,
                "concept_id": concept_id,
                "rationale": f"Persistent misconception loop detected ({count} occurrences). Suggest deeper analogical breakdown or hardware continuity bridge."
            })
        ))
        proposals_created += 1

    # 2. Audit Stagnant Mastery Streaks (attempt_count >= 5, mastery < 40)
    cursor.execute("""
        SELECT student_id, concept_id, attempt_count, mastery_score, status
        FROM student_concept_state
        WHERE attempt_count >= 5 AND mastery_score < 40.0;
    """)
    stagnant = cursor.fetchall()
    for row in stagnant:
        anomaly = {
            "type": "STAGNANT_MASTERY",
            "student_id": row["student_id"],
            "concept_id": row["concept_id"],
            "attempts": row["attempt_count"],
            "mastery": row["mastery_score"],
            "description": f"Student {row['student_id']} has {row['attempt_count']} attempts on {row['concept_id']} but mastery is only {row['mastery_score']:.1f}%."
        }
        anomalies_detected.append(anomaly)

    # 3. Audit Lingering Unclosed Sessions (> 24 hours open)
    cutoff = (datetime.now() - timedelta(hours=24)).isoformat()
    cursor.execute("""
        SELECT session_id, student_id, started_at
        FROM learning_sessions
        WHERE ended_at IS NULL AND started_at < ?;
    """, (cutoff,))
    lingering = cursor.fetchall()
    for row in lingering:
        anomaly = {
            "type": "LINGERING_SESSION",
            "session_id": row["session_id"],
            "student_id": row["student_id"],
            "started_at": row["started_at"],
            "description": f"Session {row['session_id']} has been unclosed for > 24 hours."
        }
        anomalies_detected.append(anomaly)
        # Auto-close abandoned session
        cursor.execute("""
            UPDATE learning_sessions 
            SET ended_at = ?, summary_json = json_object('status', 'AUTO_CLOSED_DORMANT')
            WHERE session_id = ?;
        """, (datetime.now().isoformat(), row["session_id"]))

    conn.commit()
    conn.close()

    print(f"✅ Audit completed:")
    print(f"   - Total Anomalies Detected: {len(anomalies_detected)}")
    print(f"   - Misconception Loops: {len(misc_loops)}")
    print(f"   - Stagnant Concepts: {len(stagnant)}")
    print(f"   - Lingering Sessions Resolved: {len(lingering)}")
    print(f"   - Improvement Proposals Created: {proposals_created}")

    return {
        "anomalies_count": len(anomalies_detected),
        "proposals_created": proposals_created,
        "anomalies": anomalies_detected
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Audit OneBuk database for learning friction and system anomalies")
    parser.add_argument("--db", type=str, default=str(DB_PATH), help="Path to onebuk.db")
    args = parser.parse_args()
    audit_anomalies(Path(args.db))
