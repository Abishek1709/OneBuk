"""
OneBuk / IAECLS — Evidence-Grounded Parent Reporting Engine
Gathers genuine learner mastery, evidence records, and session history from DATABASE/onebuk.db.
Strictly read-only with respect to student cognitive state.
"""

import sqlite3
import json
import uuid
import contextlib
from pathlib import Path
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Any, List

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DB_PATH = ROOT_DIR / "DATABASE" / "onebuk.db"


class ParentReportingEngine:
    """Computes real, evidence-backed progress metrics and learning reports for parents."""

    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = db_path
        self._ensure_cheers_table()

    @contextlib.contextmanager
    def _db_connection(self):
        """Yields an SQLite connection and guarantees clean closing."""
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _ensure_cheers_table(self):
        """Ensures parent_cheers table exists for motivational messages."""
        if not self.db_path.exists():
            return
        try:
            with self._db_connection() as conn:
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS parent_cheers (
                        cheer_id TEXT PRIMARY KEY,
                        parent_id INTEGER,
                        student_id INTEGER NOT NULL,
                        parent_name TEXT DEFAULT 'Parent / Guardian',
                        message TEXT NOT NULL,
                        icon TEXT DEFAULT '💖',
                        delivered BOOLEAN DEFAULT 0,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                    );
                """)
        except Exception as e:
            print(f"[ParentReporting] Ensure cheers table error: {e}")

    def get_student_overview(self, student_id: int) -> Dict[str, Any]:
        """
        Retrieves real learner overview metrics: concepts mastered, active sessions,
        and evidence counts directly from authoritative tables.
        """
        if not self.db_path.exists():
            return {}

        with self._db_connection() as conn:
            cur = conn.cursor()

            # 1. Student Identity
            cur.execute("SELECT student_id, name, grade_level, created_at, last_login FROM students WHERE student_id = ?", (student_id,))
            student = cur.fetchone()
            if not student:
                return {}

            student_name = student["name"]
            grade_level = student["grade_level"] or "Grade 10"

            # 2. Mastery Metrics
            cur.execute("""
                SELECT concept_id, level, stability_index, updated_at
                FROM mastery
                WHERE student_id = ?
            """, (student_id,))
            mastery_rows = cur.fetchall()

            total_concepts = len(mastery_rows)
            mastered_count = 0
            practicing_count = 0
            stability_sum = 0.0

            for r in mastery_rows:
                lvl = r["level"]
                # Level can be integer or string (e.g. 1, 2, 3, "MASTERED", etc.)
                is_mastered = False
                if isinstance(lvl, int) and lvl >= 3:
                    is_mastered = True
                elif isinstance(lvl, str) and lvl.upper() in ["3", "4", "5", "MASTERED", "PROFICIENT"]:
                    is_mastered = True

                if is_mastered:
                    mastered_count += 1
                else:
                    practicing_count += 1

                stab = r["stability_index"]
                if stab is not None:
                    try:
                        stability_sum += float(stab)
                    except ValueError:
                        pass

            avg_stability = round(stability_sum / max(1, total_concepts), 2)

            # 3. Session Metrics
            cur.execute("""
                SELECT COUNT(*) as session_count,
                       MAX(started_at) as last_session_time
                FROM learning_sessions
                WHERE student_id = ?
            """, (student_id,))
            session_stats = cur.fetchone()
            session_count = session_stats["session_count"] if session_stats else 0
            last_session = session_stats["last_session_time"] if session_stats else None

            # 4. Learning Evidence Count
            cur.execute("""
                SELECT COUNT(*) as evidence_count,
                       MAX(created_at) as last_evidence_time
                FROM learning_evidence
                WHERE student_id = ?
            """, (student_id,))
            evidence_stats = cur.fetchone()
            evidence_count = evidence_stats["evidence_count"] if evidence_stats else 0

            return {
                "student_id": student_id,
                "student_name": student_name,
                "grade_level": grade_level,
                "metrics": {
                    "concepts_tracked": total_concepts,
                    "concepts_mastered": mastered_count,
                    "concepts_practicing": practicing_count,
                    "average_stability": avg_stability,
                    "total_sessions": session_count,
                    "evidence_signals_recorded": evidence_count,
                    "last_active": last_session or student["last_login"] or student["created_at"]
                }
            }

    def get_student_learning_report(self, student_id: int, days: int = 7) -> Dict[str, Any]:
        """
        Produces an evidence-grounded report showing:
        - Conquered and practicing concepts
        - Evidence observations
        - Parent conversation starters
        - Cheer notes
        """
        overview = self.get_student_overview(student_id)
        if not overview:
            return {}

        with self._db_connection() as conn:
            cur = conn.cursor()

            # 1. Fetch Mastery Details
            cur.execute("""
                SELECT concept_id, level, stability_index, updated_at
                FROM mastery
                WHERE student_id = ?
                ORDER BY updated_at DESC
                LIMIT 15
            """, (student_id,))
            mastery_rows = cur.fetchall()

            conquered = []
            growing = []

            for r in mastery_rows:
                cid = r["concept_id"]
                lvl = r["level"]
                stab = r["stability_index"]

                is_mastered = (isinstance(lvl, int) and lvl >= 3) or (isinstance(lvl, str) and lvl.upper() in ["3", "4", "5", "MASTERED"])
                entry = {
                    "concept_id": cid,
                    "level": lvl,
                    "stability": stab,
                    "last_practiced": r["updated_at"]
                }
                if is_mastered:
                    conquered.append(entry)
                else:
                    growing.append(entry)

            # 2. Fetch Recent Evidence Signals
            cur.execute("""
                SELECT concept_id, signal_type, observation, strength, confidence, created_at
                FROM learning_evidence
                WHERE student_id = ?
                ORDER BY created_at DESC
                LIMIT 10
            """, (student_id,))
            evidence_rows = [dict(r) for r in cur.fetchall()]

            # 3. Derive Evidence-Grounded Conversation Starters
            conversation_starters = []
            if conquered:
                c_top = conquered[0]["concept_id"].replace("_", " ")
                conversation_starters.append({
                    "question": f"Ask {overview['student_name']}: 'Can you explain how {c_top} works in everyday life?'",
                    "context": f"Demonstrated high mastery and stability in {c_top} recently."
                })
            if growing:
                g_top = growing[0]["concept_id"].replace("_", " ")
                conversation_starters.append({
                    "question": f"Ask {overview['student_name']}: 'What was the most challenging part of studying {g_top}?'",
                    "context": f"Currently working through interactive practice and simulations for {g_top}."
                })
            
            # Universal companion starter
            conversation_starters.append({
                "question": f"Ask {overview['student_name']}: 'What did your learning companion Bramble discover with you today?'",
                "context": "Encourages metacognitive reflection on the learning process."
            })

            # 4. Fetch Recent Cheers
            cur.execute("""
                SELECT cheer_id, parent_name, message, icon, created_at
                FROM parent_cheers
                WHERE student_id = ?
                ORDER BY created_at DESC
                LIMIT 5
            """, (student_id,))
            cheers = [dict(r) for r in cur.fetchall()]

            return {
                "status": "success",
                "student_id": student_id,
                "student_name": overview["student_name"],
                "grade_level": overview["grade_level"],
                "metrics": overview["metrics"],
                "conquered_concepts": conquered,
                "growing_concepts": growing,
                "recent_evidence": evidence_rows,
                "conversation_starters": conversation_starters,
                "recent_cheers": cheers
            }

    def send_cheer(self, parent_id: Optional[int], student_id: int, parent_name: str, message: str, icon: str = "💖") -> Dict[str, Any]:
        """Saves a cheer message for the student."""
        cheer_id = f"cheer_{uuid.uuid4().hex[:10]}"
        with self._db_connection() as conn:
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO parent_cheers (cheer_id, parent_id, student_id, parent_name, message, icon, created_at)
                VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            """, (cheer_id, parent_id, student_id, parent_name.strip() or "Parent / Guardian", message.strip(), icon))

        return {
            "cheer_id": cheer_id,
            "parent_name": parent_name,
            "message": message,
            "icon": icon,
            "timestamp": "Just now"
        }

    def get_cheers(self, student_id: int, limit: int = 10) -> List[Dict[str, Any]]:
        """Returns recent parent cheers."""
        with self._db_connection() as conn:
            cur = conn.cursor()
            cur.execute("""
                SELECT cheer_id, parent_name, message, icon, created_at
                FROM parent_cheers
                WHERE student_id = ?
                ORDER BY created_at DESC
                LIMIT ?
            """, (student_id, limit))
            return [dict(r) for r in cur.fetchall()]
