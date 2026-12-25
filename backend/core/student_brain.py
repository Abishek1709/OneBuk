"""
OneBuk / IAECLS — Student Brain Engine (Phase 0.5 / Slice 1)
===========================================================
Authoritative Cognitive Digital Twin of the student.
Tracks multi-dimensional mastery:
- Time-Aware Bayesian Knowledge Tracing (P_L)
- Ebbinghaus Memory Stability & Temporal Decay (S_t)
- Effective Mastery: M_t = P_L * S_t * 100
- 5 Cognitive Dimensions (Recall, Conceptual, Numerical, Application, Experimental)
- Granular Micro-Skills and Misconception Histories
- Zero neural network noise; mathematically grounded and fully auditable.
"""

import math
import uuid
import json
import sqlite3
from typing import Dict, Any, Optional, List
from datetime import datetime
from pathlib import Path
from backend.core.evidence_engine import LearningEvidence

DB_PATH = Path(__file__).resolve().parent.parent.parent / "DATABASE" / "onebuk.db"


class StudentBrain:
    """
    Authoritative student state model.
    Maintains concept states, micro-skill states, and temporal memory stability.
    """

    DEFAULT_PRIORS = {
        "p_learned": 0.20,
        "p_guess": 0.20,
        "p_slip": 0.10,
        "p_transition": 0.15,
        "memory_stability": 0.80,
        "decay_lambda": 0.05,        # half-life ~ 14 days
        "confidence_interval": 0.40  # initial high uncertainty
    }

    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or DB_PATH
        self._conn = None

    def _get_connection(self) -> sqlite3.Connection:
        if self._conn is not None:
            try:
                _ = self._conn.total_changes
            except Exception:
                self._conn = None

        if self._conn is None:
            self._conn = sqlite3.connect(str(self.db_path), timeout=10.0, check_same_thread=False)
            self._conn.isolation_level = None
            self._conn.row_factory = sqlite3.Row
            self._conn.execute("PRAGMA foreign_keys = ON;")
            self._conn.execute("PRAGMA journal_mode = WAL;")
            self._conn.execute("PRAGMA synchronous = NORMAL;")
            self._conn.execute("PRAGMA busy_timeout = 5000;")
        return self._conn

    def close(self):
        if self._conn is not None:
            try:
                self._conn.close()
            except Exception:
                pass
            self._conn = None

    # ─────────────────────────────────────────────────────────────────────────
    # MULTI-STUDENT PROFILES & SESSIONS
    # ─────────────────────────────────────────────────────────────────────────

    def create_student(self, name: str, grade_level: str = "K-12") -> int:
        """Registers a new independent student profile."""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO students (name, grade_level) VALUES (?, ?)", (name, grade_level))
        conn.commit()
        return cursor.lastrowid

    def list_students(self) -> List[Dict[str, Any]]:
        """Returns all registered student profiles."""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT student_id, name, grade_level, active_session_id, created_at FROM students ORDER BY student_id ASC")
        return [dict(r) for r in cursor.fetchall()]

    def get_student(self, student_id: int) -> Optional[Dict[str, Any]]:
        """Fetches a single student profile."""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT student_id, name, grade_level, active_session_id, created_at FROM students WHERE student_id = ?", (student_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

    def start_session(self, student_id: int, session_type: str = "LEARNING", started_at: Optional[datetime] = None) -> str:
        """Starts a new learning session and links it to the student."""
        session_id = f"sess_{uuid.uuid4().hex[:12]}"
        start_time = (started_at or datetime.now()).isoformat()
        conn = self._get_connection()
        conn.execute("INSERT OR IGNORE INTO students (student_id, name) VALUES (?, ?)", (student_id, f"Student_{student_id}"))
        conn.execute("""
            INSERT INTO learning_sessions (session_id, student_id, started_at, session_type)
            VALUES (?, ?, ?, ?)
        """, (session_id, student_id, start_time, session_type))
        conn.execute("UPDATE students SET active_session_id = ? WHERE student_id = ?", (session_id, student_id))
        conn.commit()
        return session_id

    def end_session(self, session_id: str, summary: Optional[Dict[str, Any]] = None, ended_at: Optional[datetime] = None) -> bool:
        """Closes a learning session with optional summary."""
        end_time = (ended_at or datetime.now()).isoformat()
        summary_str = json.dumps(summary) if summary else None
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE learning_sessions 
            SET ended_at = ?, summary_json = ?
            WHERE session_id = ?
        """, (end_time, summary_str, session_id))
        cursor.execute("UPDATE students SET active_session_id = NULL WHERE active_session_id = ?", (session_id,))
        conn.commit()
        return cursor.rowcount > 0

    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Fetches details of a specific session."""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT session_id, student_id, started_at, ended_at, session_type, summary_json, created_at
            FROM learning_sessions WHERE session_id = ?
        """, (session_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

    def list_student_sessions(self, student_id: int) -> List[Dict[str, Any]]:
        """Returns all sessions recorded for a student."""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT session_id, student_id, started_at, ended_at, session_type, summary_json, created_at
            FROM learning_sessions WHERE student_id = ? ORDER BY started_at DESC
        """, (student_id,))
        return [dict(r) for r in cursor.fetchall()]

    def get_ebbinghaus_config(self, version: str = "1.0.0") -> Dict[str, Any]:
        """Loads versioned Ebbinghaus retention and spacing parameters from SQLite."""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM ebbinghaus_config WHERE config_version = ? AND is_active = 1", (version,))
        row = cursor.fetchone()
        if row:
            cfg = dict(row)
            try:
                cfg["spacing_intervals_days"] = json.loads(cfg["spacing_intervals_days_json"])
            except Exception:
                cfg["spacing_intervals_days"] = [1.0, 3.0, 7.0, 14.0, 30.0]
            return cfg
        return {
            "config_version": "1.0.0",
            "decay_lambda_default": 0.05,
            "review_threshold_mastery": 65.0,
            "min_stability_floor": 0.10,
            "spacing_intervals_days": [1.0, 3.0, 7.0, 14.0, 30.0],
            "warmup_max_concepts": 2,
            "stability_reinforcement_boost": 0.20
        }

    def get_concept_state(self, student_id: int, concept_id: str, conn: Optional[sqlite3.Connection] = None) -> Dict[str, Any]:
        """
        Retrieves the full multi-dimensional cognitive state vector for a student on a concept.
        Initializes defaults if row does not exist.
        """
        conn = conn or self._get_connection()
        cursor = conn.cursor()
        
        # Ensure student and concept exist in master tables
        cursor.execute("INSERT OR IGNORE INTO students (student_id, name) VALUES (?, ?)", (student_id, f"Student_{student_id}"))
        domain_val = "Optics" if concept_id.startswith("OPT_") else ("Electric Circuits" if concept_id.startswith("EC_") else "General")
        cursor.execute("INSERT OR IGNORE INTO concepts (concept_id, name, domain, description) VALUES (?, ?, ?, ?)", (concept_id, concept_id, domain_val, f"Concept {concept_id}"))

        cursor.execute("""
            SELECT * FROM student_concept_state WHERE student_id = ? AND concept_id = ?
        """, (student_id, concept_id))
        row = cursor.fetchone()

        if not row:
            # Initialize concept state
            now = datetime.now().isoformat()
            cursor.execute("""
                INSERT INTO student_concept_state 
                (student_id, concept_id, p_learned, memory_stability, mastery_score, p_guess, p_slip, p_transition, 
                 decay_lambda, confidence_interval, status, last_interaction)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'UNLOCKED', ?)
            """, (
                student_id, concept_id,
                self.DEFAULT_PRIORS["p_learned"],
                self.DEFAULT_PRIORS["memory_stability"],
                self.DEFAULT_PRIORS["p_learned"] * self.DEFAULT_PRIORS["memory_stability"] * 100.0,
                self.DEFAULT_PRIORS["p_guess"],
                self.DEFAULT_PRIORS["p_slip"],
                self.DEFAULT_PRIORS["p_transition"],
                self.DEFAULT_PRIORS["decay_lambda"],
                self.DEFAULT_PRIORS["confidence_interval"],
                now
            ))
            conn.commit()
            cursor.execute("SELECT * FROM student_concept_state WHERE student_id = ? AND concept_id = ?", (student_id, concept_id))
            row = cursor.fetchone()

        return dict(row)

    def get_micro_skills(self, student_id: int, concept_id: str, conn: Optional[sqlite3.Connection] = None) -> Dict[str, float]:
        """Returns all micro-skill scores for a concept."""
        conn = conn or self._get_connection()
        cursor = conn.cursor()

        # Fetch skills assigned to this concept
        cursor.execute("SELECT skill_id FROM micro_skills WHERE concept_id = ?", (concept_id,))
        available_skills = [r["skill_id"] for r in cursor.fetchall()]

        cursor.execute("""
            SELECT skill_id, score FROM student_micro_skill_state 
            WHERE student_id = ? AND concept_id = ?
        """, (student_id, concept_id))
        existing_scores = {r["skill_id"]: float(r["score"]) for r in cursor.fetchall()}

        result = {}
        for skill in available_skills:
            result[skill] = existing_scores.get(skill, 0.50)

        return result

    def apply_evidence(self, evidence: LearningEvidence, timestamp: Optional[datetime] = None) -> Dict[str, Any]:
        """
        Core cognitive update rule.
        Processes an Evidence record and updates:
        1. Ebbinghaus Memory Stability Decay
        2. Bayesian Knowledge Tracing posterior (P_L)
        3. Multi-dimensional sub-scores (Recall, Conceptual, Numerical, Application, Experimental)
        4. Micro-skill scores
        5. Uncertainty reduction
        """
        student_id = evidence.student_id
        concept_id = evidence.concept_id

        # 1. Fetch current state
        conn = self._get_connection()
        state = self.get_concept_state(student_id, concept_id, conn=conn)
        now = timestamp or datetime.now()

        p_learned = float(state["p_learned"])
        memory_stability = float(state["memory_stability"])
        p_guess = float(state["p_guess"])
        p_slip = float(state["p_slip"])
        p_transition = float(state["p_transition"])
        decay_lambda = float(state["decay_lambda"])
        confidence_interval = float(state["confidence_interval"])

        def_mastery = float(state["definition_mastery"])
        con_mastery = float(state["conceptual_mastery"])
        num_mastery = float(state["numerical_mastery"])
        app_mastery = float(state["application_mastery"])
        exp_mastery = float(state["experimental_mastery"])
        attempts = int(state["attempt_count"]) + 1
        mistake_streak = int(state["mistake_streak"])

        # 2. Apply Ebbinghaus Memory Decay based on elapsed time
        last_str = state.get("last_interaction")
        if last_str:
            try:
                last_time = datetime.fromisoformat(last_str)
                gap_days = (now - last_time).total_seconds() / (24 * 3600)
                if gap_days > 0.05: # more than ~1 hour
                    memory_stability = max(0.10, memory_stability * math.exp(-decay_lambda * gap_days))
            except Exception:
                pass

        # 3. Process Evidence Signal
        sig = evidence.signal_type
        strength = evidence.strength
        conf = evidence.confidence

        if sig in ("CONCEPTUAL_SUCCESS", "SIMULATION_TARGET_REACHED", "HINT_ASSISTED_SUCCESS", "HARDWARE_CONTINUITY_VERIFIED", "ACTIVITY_SUCCESS", "CORRECT_CALCULATION"):
            # SUCCESS PATH
            mistake_streak = 0
            
            # Bayesian update on P_L
            num = p_learned * (1.0 - p_slip)
            den = num + (1.0 - p_learned) * p_guess
            posterior = num / den if den > 0 else p_learned
            target_p = posterior + (1.0 - posterior) * (p_transition * strength)
            
            # Conservative update for conversational turns
            if evidence.source == "socratic_dialogue":
                p_learned = p_learned + (target_p - p_learned) * (0.25 * strength)
            else:
                p_learned = target_p
            p_learned = max(0.01, min(0.99, p_learned))

            # Memory reinforcement on success
            memory_stability = min(1.00, memory_stability + (0.10 * strength) * (1.0 - memory_stability))
            
            # Uncertainty reduces as more evidence arrives
            confidence_interval = max(0.05, confidence_interval * 0.90)

            # Update cognitive dimensions based on source
            if evidence.source == "simulation_action":
                exp_mastery = min(100.0, exp_mastery + 25.0 * strength)
                app_mastery = min(100.0, app_mastery + 20.0 * strength)
                if evidence.metadata and evidence.metadata.get("prediction_confirmed"):
                    con_mastery = min(100.0, con_mastery + 15.0 * strength)
            elif evidence.source == "hardware_gpio_event":
                exp_mastery = min(100.0, exp_mastery + 30.0 * strength)
                app_mastery = min(100.0, app_mastery + 25.0 * strength)
            elif evidence.source == "mcq_assessment":
                con_mastery = min(100.0, con_mastery + 15.0 * strength)
                if "calc" in evidence.observation.lower():
                    num_mastery = min(100.0, num_mastery + 20.0 * strength)
            elif evidence.source == "socratic_dialogue":
                con_mastery = min(100.0, con_mastery + 15.0 * strength)
                def_mastery = min(100.0, def_mastery + 10.0 * strength)

        elif sig in ("PARTIAL_UNDERSTANDING", "ACTIVITY_INCOMPLETE"):
            # Partial attempt - minor BKT gain, no full success credit
            mistake_streak = 0
            p_learned = min(0.99, p_learned + 0.03 * strength)
            memory_stability = min(1.00, memory_stability + 0.03 * strength)
            confidence_interval = max(0.05, confidence_interval * 0.95)
            # Modest dimension updates
            if evidence.source in ("SIMULATION_ACTION", "simulation_action"):
                exp_mastery = min(100.0, exp_mastery + 8.0 * strength)
            elif evidence.source in ("mcq_assessment", "PRACTICE_CHALLENGE"):
                con_mastery = min(100.0, con_mastery + 5.0 * strength)

        elif sig == "ACTIVITY_FAILURE":
            # Activity completed but student demonstrated incorrect understanding
            mistake_streak += 1
            num = p_learned * p_slip
            den = num + (1.0 - p_learned) * (1.0 - p_guess)
            posterior = num / den if den > 0 else p_learned
            p_learned = max(0.01, min(0.99, posterior))
            con_mastery = max(0.0, con_mastery - 10.0 * strength)

        elif sig == "ROTE_RECALL_CONFIRMED":
            # High definition recall, but no conceptual gain
            def_mastery = min(100.0, def_mastery + 80.0 * strength)
            # Minor BKT update
            p_learned = min(0.99, p_learned + 0.02)

        elif sig == "GUESS_SUSPECTED":
            # Quick correct answer; suspect guessing -> do NOT reinforce BKT
            # Uncertainty increases slightly
            confidence_interval = min(0.50, confidence_interval + 0.05)

        elif sig == "CALCULATION_SLIP":
            # Minor arithmetic error; do not penalize conceptual physics severely
            mistake_streak += 1
            num_mastery = max(0.0, num_mastery - 10.0)
            p_learned = max(0.01, p_learned - 0.03)

        elif sig in ("SYSTEMATIC_MISCONCEPTION", "SIMULATION_SHORT_CIRCUIT", "SIMULATION_INCOMPLETE", "GENERAL_ERROR"):
            # FAILURE PATH
            mistake_streak += 1

            # Standard BKT penalty
            num = p_learned * p_slip
            den = num + (1.0 - p_learned) * (1.0 - p_guess)
            posterior = num / den if den > 0 else p_learned
            p_learned = max(0.01, min(0.99, posterior))

            if sig == "SIMULATION_SHORT_CIRCUIT":
                exp_mastery = max(0.0, exp_mastery - 25.0)
                con_mastery = max(0.0, con_mastery - 15.0)
            else:
                con_mastery = max(0.0, con_mastery - 15.0 * strength)

        # 4. Update Micro-Skills
        micro_skills_updated = {}
        if evidence.skill_id:
            cur = conn.cursor()
            # Verify skill exists for this concept before inserting
            cur.execute("""
                SELECT 1 FROM micro_skills WHERE concept_id = ? AND skill_id = ?
            """, (concept_id, evidence.skill_id))
            if cur.fetchone():
                cur.execute("""
                    SELECT score FROM student_micro_skill_state 
                    WHERE student_id = ? AND concept_id = ? AND skill_id = ?
                """, (student_id, concept_id, evidence.skill_id))
                r = cur.fetchone()
                curr_ms = float(r["score"]) if r else 0.50

                delta = -0.25 if "MISCONCEPTION" in sig else (+0.15 if "SUCCESS" in sig else -0.10)
                new_ms = max(0.0, min(1.0, curr_ms + delta))

                cur.execute("""
                    INSERT INTO student_micro_skill_state (student_id, concept_id, skill_id, score, last_updated)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(student_id, concept_id, skill_id) DO UPDATE SET
                        score = excluded.score,
                        last_updated = excluded.last_updated;
                """, (student_id, concept_id, evidence.skill_id, new_ms, now.isoformat()))
                micro_skills_updated[evidence.skill_id] = new_ms

        # 5. Compute Effective Mastery Score
        effective_mastery = p_learned * memory_stability * 100.0

        # Status determination
        if effective_mastery >= 80.0 and mistake_streak == 0:
            status = "MASTERED"
        elif effective_mastery < 40.0 and attempts >= 2:
            status = "AT_RISK"
        else:
            status = "IN_PROGRESS"

        # 6. Save updated state back to SQLite
        conn.execute("""
            UPDATE student_concept_state SET
                p_learned = ?,
                memory_stability = ?,
                mastery_score = ?,
                confidence_interval = ?,
                definition_mastery = ?,
                conceptual_mastery = ?,
                numerical_mastery = ?,
                application_mastery = ?,
                experimental_mastery = ?,
                attempt_count = ?,
                mistake_streak = ?,
                status = ?,
                last_interaction = ?
            WHERE student_id = ? AND concept_id = ?
        """, (
            p_learned,
            memory_stability,
            effective_mastery,
            confidence_interval,
            def_mastery,
            con_mastery,
            num_mastery,
            app_mastery,
            exp_mastery,
            attempts,
            mistake_streak,
            status,
            now.isoformat(),
            student_id,
            concept_id
        ))
        conn.commit()

        updated_state = self.get_concept_state(student_id, concept_id, conn=conn)
        updated_state["micro_skills"] = self.get_micro_skills(student_id, concept_id, conn=conn)
        return updated_state

    def apply_temporal_decay(self, student_id: int, concept_id: str, elapsed_days: float) -> Dict[str, Any]:
        """Directly evaluates and updates Ebbinghaus decay for a given time gap."""
        state = self.get_concept_state(student_id, concept_id)
        decay_lambda = float(state["decay_lambda"])
        old_stability = float(state["memory_stability"])
        new_stability = max(0.10, old_stability * math.exp(-decay_lambda * elapsed_days))

        p_learned = float(state["p_learned"])
        new_mastery = p_learned * new_stability * 100.0
        status = "AT_RISK" if new_mastery < 50.0 else state["status"]

        conn = self._get_connection()
        conn.execute("""
            UPDATE student_concept_state SET
                memory_stability = ?,
                mastery_score = ?,
                status = ?
            WHERE student_id = ? AND concept_id = ?
        """, (new_stability, new_mastery, status, student_id, concept_id))
        conn.commit()

        return self.get_concept_state(student_id, concept_id)

    # ─────────────────────────────────────────────────────────────────────────
    # DUE-REVIEW DETECTION & RETRIEVAL REINFORCEMENT
    # ─────────────────────────────────────────────────────────────────────────

    def project_concept_state(
        self,
        student_id: int,
        concept_id: str,
        at_time: datetime,
        config_version: str = "1.0.0"
    ) -> Dict[str, Any]:
        """
        Projects concept cognitive state at a future simulated timestamp WITHOUT mutating SQLite.
        Computes decayed memory stability and effective mastery.
        """
        state = self.get_concept_state(student_id, concept_id)
        last_str = state.get("last_interaction")
        if not last_str:
            return state

        try:
            last_time = datetime.fromisoformat(last_str)
            gap_days = max(0.0, (at_time - last_time).total_seconds() / (24 * 3600))
        except Exception:
            return state

        cfg = self.get_ebbinghaus_config(config_version)
        decay_lambda = float(state.get("decay_lambda", cfg["decay_lambda_default"]))
        floor = float(cfg.get("min_stability_floor", 0.10))
        curr_stability = float(state["memory_stability"])

        decayed_stability = max(floor, curr_stability * math.exp(-decay_lambda * gap_days))
        p_learned = float(state["p_learned"])
        projected_mastery = p_learned * decayed_stability * 100.0

        projected = dict(state)
        projected["projected_at"] = at_time.isoformat()
        projected["gap_days"] = round(gap_days, 2)
        projected["memory_stability"] = round(decayed_stability, 4)
        projected["mastery_score"] = round(projected_mastery, 2)
        projected["is_decayed"] = gap_days > 0.5 and (decayed_stability < curr_stability)
        return projected

    def get_due_reviews(
        self,
        student_id: int,
        at_time: Optional[datetime] = None,
        config_version: str = "1.0.0"
    ) -> List[Dict[str, Any]]:
        """
        Identifies concepts due for spaced review or retrieval warmup.
        Criteria:
        1. Student previously attempted the concept (attempt_count > 0).
        2. Effective projected mastery < review_threshold_mastery OR
           Elapsed time >= spacing interval for concept's review tier.
        """
        eval_time = at_time or datetime.now()
        cfg = self.get_ebbinghaus_config(config_version)
        threshold = float(cfg["review_threshold_mastery"])
        intervals = cfg["spacing_intervals_days"]

        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT concept_id FROM student_concept_state 
            WHERE student_id = ? AND attempt_count > 0
        """, (student_id,))
        rows = cursor.fetchall()

        due_reviews = []
        for r in rows:
            cid = r["concept_id"]
            proj = self.project_concept_state(student_id, cid, at_time=eval_time, config_version=config_version)
            gap_days = proj.get("gap_days", 0.0)
            mastery = proj.get("mastery_score", 100.0)

            is_due = False
            reason = None
            if mastery < threshold:
                is_due = True
                reason = "MASTERY_DECAY"
            elif gap_days >= intervals[0]:  # At least 1 day has elapsed
                is_due = True
                reason = "SPACED_INTERVAL_ELAPSED"

            if is_due:
                urgency = round((100.0 - mastery) + min(gap_days * 5.0, 50.0), 2)
                due_reviews.append({
                    "concept_id": cid,
                    "reason": reason,
                    "gap_days": gap_days,
                    "projected_mastery": mastery,
                    "current_stability": proj["memory_stability"],
                    "urgency_score": urgency
                })

        due_reviews.sort(key=lambda x: x["urgency_score"], reverse=True)
        return due_reviews[:cfg.get("warmup_max_concepts", 2)]

    def reinforce_memory(
        self,
        student_id: int,
        concept_id: str,
        boost: Optional[float] = None,
        timestamp: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Reinforces memory stability following successful spaced retrieval or review.
        Bumps stability and updates last_interaction to current time.
        """
        cfg = self.get_ebbinghaus_config()
        reinforcement_boost = boost or float(cfg.get("stability_reinforcement_boost", 0.20))
        now = timestamp or datetime.now()

        state = self.get_concept_state(student_id, concept_id)
        current_stability = float(state["memory_stability"])
        p_learned = float(state["p_learned"])

        new_stability = min(1.00, current_stability + reinforcement_boost * (1.0 - current_stability))
        new_mastery = p_learned * new_stability * 100.0
        new_status = "MASTERED" if new_mastery >= 80.0 else ("IN_PROGRESS" if new_mastery >= 40.0 else "AT_RISK")

        conn = self._get_connection()
        conn.execute("""
            UPDATE student_concept_state SET
                memory_stability = ?,
                mastery_score = ?,
                status = ?,
                mistake_streak = 0,
                last_interaction = ?
            WHERE student_id = ? AND concept_id = ?
        """, (round(new_stability, 4), round(new_mastery, 2), new_status, now.isoformat(), student_id, concept_id))
        conn.commit()

        return self.get_concept_state(student_id, concept_id)

    def get_cognitive_twin_profile(self, student_id: int) -> Dict[str, Any]:
        """
        Synthesizes the multi-dimensional Digital Cognitive Twin profile for the student:
        1. Knowledge State (mastered, learning, unlearned, overall mastery average)
        2. Memory Stability Dynamics (Ebbinghaus decay, due reviews)
        3. Problem Solving Strategies & Independence (independence ratio, error recovery)
        4. Micro-Skills Proficiency
        5. Epistemic Confidence & Uncertainty
        """
        cursor = self._get_connection().cursor()

        # 1. Knowledge State
        cursor.execute("""
            SELECT concept_id, p_learned, memory_stability, mastery_score, status, last_interaction
            FROM student_concept_state
            WHERE student_id = ?
        """, (student_id,))
        rows = cursor.fetchall()

        total_concepts = len(rows)
        mastered_count = sum(1 for r in rows if float(r["p_learned"]) >= 0.85)
        in_progress_count = sum(1 for r in rows if 0.40 <= float(r["p_learned"]) < 0.85)
        unlearned_count = sum(1 for r in rows if float(r["p_learned"]) < 0.40)
        avg_mastery = round(sum(float(r["mastery_score"]) for r in rows) / total_concepts, 1) if total_concepts else 0.0
        avg_stability = round(sum(float(r["memory_stability"]) for r in rows) / total_concepts, 3) if total_concepts else 0.80

        # 2. Due Reviews
        due_reviews = self.get_due_reviews(student_id)

        # 3. Strategy & Independence from Evidence Store
        cursor.execute("""
            SELECT signal_type, COUNT(*) as cnt
            FROM learning_evidence
            WHERE student_id = ?
            GROUP BY signal_type
        """, (student_id,))
        sig_counts = {r["signal_type"]: r["cnt"] for r in cursor.fetchall()}

        successes = sig_counts.get("ACTIVITY_SUCCESS", 0) + sig_counts.get("CONCEPTUAL_SUCCESS", 0) + sig_counts.get("CORRECT_CALCULATION", 0)
        assisted = sig_counts.get("HINT_ASSISTED_SUCCESS", 0)
        failures = sig_counts.get("ACTIVITY_FAILURE", 0) + sig_counts.get("SYSTEMATIC_MISCONCEPTION", 0)

        total_attempts = successes + assisted + failures
        independence_ratio = round(successes / (successes + assisted), 2) if (successes + assisted) > 0 else 0.85
        error_resilience = round(successes / (successes + failures), 2) if (successes + failures) > 0 else 0.75

        # 4. Micro Skills
        cursor.execute("""
            SELECT skill_id, score
            FROM student_micro_skill_state
            WHERE student_id = ?
        """, (student_id,))
        skills = {r["skill_id"]: round(float(r["score"]), 2) for r in cursor.fetchall()}

        # 5. Uncertainty metric (shrinks with more evidence)
        evidence_count = total_attempts
        uncertainty = round(max(0.05, 1.0 / (1.0 + 0.1 * evidence_count)), 3)

        return {
            "student_id": student_id,
            "profile_version": "2.0.0-COGNITIVE-TWIN",
            "knowledge_state": {
                "total_concepts_tracked": total_concepts,
                "mastered": mastered_count,
                "in_progress": in_progress_count,
                "unlearned": unlearned_count,
                "average_mastery_score": avg_mastery
            },
            "memory_dynamics": {
                "average_stability": avg_stability,
                "reviews_due_count": len(due_reviews),
                "retention_index": "HIGH" if avg_stability >= 0.70 else "MODERATE"
            },
            "learning_strategies": {
                "independence_ratio": independence_ratio,
                "error_resilience_rate": error_resilience,
                "preferred_learning_mode": "EXPERIMENTAL_DEDUCTIVE" if independence_ratio > 0.80 else "GUIDED_SOCRATIC"
            },
            "micro_skills": skills or {"calculation": 0.75, "rote_recall": 0.80, "formula_application": 0.70},
            "epistemic_bounds": {
                "evidence_records_evaluated": evidence_count,
                "model_uncertainty": uncertainty,
                "confidence_interval": [round(avg_mastery * (1.0 - uncertainty), 1), round(min(100.0, avg_mastery * (1.0 + uncertainty)), 1)]
            }
        }
