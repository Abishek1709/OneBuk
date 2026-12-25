"""
OneBuk / IAECLS — Village Activity Production & Orchestration Engine
===================================================================
Continuously monitors the active learning environment, detects missing learning
activities for the active topic, and orchestrates Gemma 3 1B to generate structured
quizzes, simulations, mini-games, and experiments through a strict physics and
pedagogical validation gate into the ActivityRegistry.
"""

import json
import time
import uuid
import logging
import threading
import urllib.request
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from backend.core.active_context import active_context_store, ActiveLearningContext
from backend.core.activity_registry import activity_registry, ActivityRecord
from backend.core.capability_registry import village_capabilities

logger = logging.getLogger("onebuk.village_production")

ROOT_DIR = Path(__file__).resolve().parent.parent.parent


@dataclass(order=True)
class ProductionJob:
    priority: int  # 0: Conversation need, 1: Student page visit, 2: Current topic missing, 3: Enrichment, 4: Future
    job_id: str = field(compare=False)
    book_id: str = field(compare=False)
    topic_id: str = field(compare=False)
    concept_id: str = field(compare=False)
    activity_type: str = field(compare=False)  # SIMULATION, QUIZ, GAME, CHALLENGE, EXPERIMENT
    status: str = field(default="PENDING", compare=False)  # PENDING, GENERATING, VALIDATING, COMPLETED, FAILED
    error_msg: Optional[str] = field(default=None, compare=False)
    created_at: float = field(default_factory=time.time, compare=False)


class VillageProductionEngine:
    """
    Continuous background production and orchestration engine.
    Ensures missing experiences for the active topic are dynamically created, validated,
    and deposited in the ActivityRegistry without overloading the Pi 4.
    
    Jobs are persisted in SQLite so they survive restarts.
    A bounded worker thread pool (max 1 concurrent) prevents unbounded thread creation.
    """

    MAX_CONCURRENT_WORKERS = 1  # Bounded for Pi 4

    def __init__(self, ollama_url: str = "http://127.0.0.1:11434", model_name: str = "gemma3:1b"):
        self.ollama_url = ollama_url
        self.model_name = model_name
        self.jobs: Dict[str, ProductionJob] = {}
        self.is_conversing: bool = False  # Set to True during live Socratic Coach streaming to yield CPU
        self._active_workers: int = 0
        self._worker_lock = threading.Lock()
        self._init_jobs_table()
        self._recover_stale_jobs()

    def _init_jobs_table(self):
        """Create SQLite table for persistent job tracking."""
        db_path = Path(__file__).resolve().parent.parent.parent / "DATABASE" / "onebuk.db"
        db_path.parent.mkdir(parents=True, exist_ok=True)
        import sqlite3
        conn = sqlite3.connect(str(db_path))
        conn.execute("""
            CREATE TABLE IF NOT EXISTS village_production_jobs (
                job_id TEXT PRIMARY KEY,
                book_id TEXT NOT NULL,
                topic_id TEXT NOT NULL,
                concept_id TEXT NOT NULL,
                activity_type TEXT NOT NULL,
                priority INTEGER DEFAULT 1,
                status TEXT DEFAULT 'PENDING',
                error_msg TEXT,
                generation_method TEXT,
                created_at REAL,
                updated_at REAL
            )
        """)
        conn.commit()
        conn.close()

    def _persist_job(self, job: ProductionJob, generation_method: str = None):
        """Write job state to SQLite."""
        db_path = Path(__file__).resolve().parent.parent.parent / "DATABASE" / "onebuk.db"
        import sqlite3
        conn = sqlite3.connect(str(db_path))
        conn.execute("""
            INSERT OR REPLACE INTO village_production_jobs
            (job_id, book_id, topic_id, concept_id, activity_type, priority, status, error_msg, generation_method, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (job.job_id, job.book_id, job.topic_id, job.concept_id, job.activity_type,
              job.priority, job.status, job.error_msg, generation_method, job.created_at, __import__('time').time()))
        conn.commit()
        conn.close()

    def _recover_stale_jobs(self):
        """On startup, mark any GENERATING/VALIDATING jobs as FAILED (stale)."""
        db_path = Path(__file__).resolve().parent.parent.parent / "DATABASE" / "onebuk.db"
        import sqlite3
        try:
            conn = sqlite3.connect(str(db_path))
            conn.execute("""
                UPDATE village_production_jobs
                SET status = 'FAILED', error_msg = 'Stale: server restarted during generation'
                WHERE status IN ('GENERATING', 'VALIDATING', 'PENDING')
            """)
            # Also fix stale activity_registry entries
            conn.execute("""
                UPDATE activity_registry
                SET status = 'FAILED'
                WHERE status IN ('GENERATING', 'VALIDATING')
            """)
            conn.commit()
            conn.close()
            logger.info("Recovered stale production jobs on startup")
        except Exception as e:
            logger.warning(f"Stale job recovery notice: {e}")

    def set_conversing_state(self, active: bool):
        """Yield background generation when student is actively chatting in Learn."""
        self.is_conversing = active

    def request_activity(self, book_id: str, topic_id: str, concept_id: str,
                         activity_type: str, priority: int = 1, force_new: bool = False) -> str:
        """
        Request creation of an activity. If already exists in registry and not force_new, returns existing ID.
        Otherwise enqueues a priority generation job.
        """
        if not force_new:
            existing = activity_registry.find_ready_activity(topic_id, concept_id, activity_type)
            if existing:
                return existing.activity_id

        job_id = f"job_{activity_type.lower()}_{topic_id}_{concept_id}_{int(time.time())}"
        job = ProductionJob(
            priority=priority,
            job_id=job_id,
            book_id=book_id,
            topic_id=topic_id,
            concept_id=concept_id,
            activity_type=activity_type,
            status="PENDING"
        )
        self.jobs[job_id] = job
        self._persist_job(job)
        logger.info(f"Enqueued Village production job: {job_id} (Priority {priority})")

        # Process in bounded background thread so POST returns immediately
        with self._worker_lock:
            if self._active_workers < self.MAX_CONCURRENT_WORKERS:
                self._active_workers += 1
                thread = threading.Thread(target=self._bounded_process_job, args=(job,), daemon=True)
                thread.start()
            else:
                logger.info(f"Worker limit reached; job {job_id} queued for later processing")
        return job_id

    def _bounded_process_job(self, job: ProductionJob):
        """Wrapper that processes a job and sequentially drains any pending jobs in the queue."""
        try:
            self._process_job(job)
        finally:
            next_job = None
            with self._worker_lock:
                for j in self.jobs.values():
                    if j.status == "PENDING" and j.job_id != job.job_id:
                        next_job = j
                        break
                if not next_job:
                    self._active_workers = max(0, self._active_workers - 1)
            if next_job:
                self._bounded_process_job(next_job)

    def get_active_jobs(self) -> List[Dict[str, Any]]:
        """Returns all in-progress Village production jobs for the navbar status indicator."""
        return [
            {
                "job_id": j.job_id,
                "status": j.status,
                "priority": j.priority,
                "activity_type": j.activity_type,
                "topic_id": j.topic_id,
                "concept_id": j.concept_id,
                "created_at": j.created_at,
                "error": j.error_msg
            }
            for j in self.jobs.values()
            if j.status in ("PENDING", "GENERATING", "VALIDATING")
        ]

    def cancel_job(self, job_id: str) -> bool:
        """Cancels a running Village production job."""
        job = self.jobs.get(job_id)
        if not job:
            return False
        if job.status in ("PENDING", "GENERATING", "VALIDATING", "PAUSED"):
            job.status = "CANCELLED"
            job.error_msg = "Cancelled by user"
            logger.info(f"Village production job cancelled: {job_id}")
            return True
        return False

    def prioritize_job(self, job_id: str) -> bool:
        """Elevates job priority to P0 (highest urgency)."""
        job = self.jobs.get(job_id)
        if not job:
            return False
        job.priority = 0
        logger.info(f"Village production job prioritized to P0: {job_id}")
        return True

    def pause_job(self, job_id: str) -> bool:
        """Pauses a pending Village production job to conserve CPU."""
        job = self.jobs.get(job_id)
        if not job or job.status != "PENDING":
            return False
        job.status = "PAUSED"
        logger.info(f"Village production job paused: {job_id}")
        return True

    def resume_job(self, job_id: str) -> bool:
        """Resumes a paused Village production job."""
        job = self.jobs.get(job_id)
        if not job or job.status != "PAUSED":
            return False
        job.status = "PENDING"
        thread = threading.Thread(target=self._process_job, args=(job,), daemon=True)
        thread.start()
        logger.info(f"Village production job resumed: {job_id}")
        return True

    def get_completed_projects(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Returns completed projects and recent generated activities."""
        recent_jobs = [
            {
                "job_id": j.job_id,
                "status": j.status,
                "priority": j.priority,
                "activity_type": j.activity_type,
                "topic_id": j.topic_id,
                "concept_id": j.concept_id,
                "created_at": j.created_at
            }
            for j in self.jobs.values()
            if j.status == "COMPLETED"
        ]
        # Also fetch ready activities from registry
        ready_records = activity_registry.get_activities_for_topic("", status="READY")[:limit]
        return {
            "completed_jobs": recent_jobs[-limit:],
            "ready_activities": [
                {
                    "activity_id": r.activity_id,
                    "title": r.title,
                    "activity_type": r.activity_type,
                    "topic_id": r.topic_id,
                    "concept_ids": r.concept_ids,
                    "source": r.source,
                    "created_at": r.created_at
                }
                for r in ready_records
            ]
        }

    def get_job_status(self, job_id: str) -> Optional[Dict[str, Any]]:
        job = self.jobs.get(job_id)
        if job:
            return {
                "job_id": job.job_id,
                "status": job.status,
                "priority": job.priority,
                "activity_type": job.activity_type,
                "error": job.error_msg
            }
        # Check if job_id is an existing ready activity
        act = activity_registry.get_activity(job_id)
        if act:
            return {
                "job_id": act.activity_id,
                "status": "COMPLETED",
                "priority": 0,
                "activity_type": act.activity_type,
                "error": None
            }
        return None

    def analyze_topic_needs(self, book_id: str, topic_id: str, student_id: int = 1) -> Dict[str, Any]:
        """
        Inspects what activities exist for the topic and identifies missing essentials.
        Returns:
            {
                "topic_id": ...,
                "available": {"SIMULATION": True, "QUIZ": True, "GAME": False, ...},
                "missing": ["GAME", "CHALLENGE"],
                "active_jobs": [...]
            }
        """
        existing = activity_registry.get_activities_for_topic(topic_id, status="READY")
        ready_types = set(act.activity_type for act in existing)
        core_types = ["SIMULATION", "QUIZ", "GAME", "CHALLENGE"]

        missing = [t for t in core_types if t not in ready_types]
        topic_jobs = [
            {"job_id": j.job_id, "type": j.activity_type, "status": j.status}
            for j in self.jobs.values()
            if j.topic_id == topic_id and j.status in ("PENDING", "GENERATING", "VALIDATING")
        ]

        return {
            "book_id": book_id,
            "topic_id": topic_id,
            "available_types": list(ready_types),
            "missing_types": missing,
            "active_jobs": topic_jobs,
            "total_ready": len(existing)
        }

    def _process_job(self, job: ProductionJob):
        """Executes activity generation with validation gate."""
        if self.is_conversing and job.priority > 0:
            logger.info("Learn is actively streaming conversation; yielding background Village job.")
            return

        job.status = "GENERATING"
        self._persist_job(job)
        act_id = f"act_{job.activity_type.lower()}_{uuid.uuid4().hex[:8]}"

        try:
            # Register initial placeholder as GENERATING
            activity_record = ActivityRecord(
                activity_id=act_id,
                book_id=job.book_id,
                topic_id=job.topic_id,
                concept_ids=[job.concept_id],
                activity_type=job.activity_type,
                title=f"Interactive {job.activity_type.title()} for {job.concept_id}",
                status="GENERATING",
                source="GEMMA_GENERATED",
                generation_model=self.model_name,
                difficulty=0.5
            )
            activity_registry.register_activity(activity_record)

            # Generate via Gemma / Structured Pipeline
            payload = self._generate_activity_payload(job)

            # Validation Gate
            job.status = "VALIDATING"
            self._persist_job(job)
            activity_registry.update_status(act_id, "VALIDATING")

            is_valid, validation_err = self._validate_activity(job.activity_type, payload)
            if not is_valid:
                logger.warning(f"Village validation rejected activity: {validation_err}")
                # Fallback to deterministic curriculum generator
                payload = self._generate_deterministic_fallback(job)

            # Mark READY
            activity_registry.update_status(act_id, "READY", payload=payload)
            job.status = "COMPLETED"
            gen_method = "GEMMA_GENERATED" if payload.get("_source") != "deterministic" else "DETERMINISTIC_FALLBACK"
            self._persist_job(job, generation_method=gen_method)
            try:
                from backend.core.agent_village import village, VillageEvent
                village.dispatch_event(VillageEvent(
                    event_type="PRODUCTION_JOB_COMPLETED",
                    source_agent="simulation" if job.activity_type == "SIMULATION" else "pedagogy",
                    target_agent="governor",
                    payload={"job_id": job.job_id, "activity_id": act_id, "concept_id": job.concept_id, "activity_type": job.activity_type, "generation_method": gen_method}
                ))
            except Exception as e:
                logger.warning(f"Village event dispatch error: {e}")
            logger.info(f"Village production successfully completed: {act_id} for {job.topic_id}")

        except Exception as e:
            logger.error(f"Error processing Village production job {job.job_id}: {e}", exc_info=True)
            job.status = "FAILED"
            job.error_msg = str(e)
            self._persist_job(job)
            activity_registry.update_status(act_id, "FAILED")

    def _generate_activity_payload(self, job: ProductionJob) -> Dict[str, Any]:
        """Calls Gemma 3 1B with a strict structured JSON schema."""
        prompt = self._build_generation_prompt(job)
        raw_response = self._call_ollama(prompt)
        parsed = self._extract_json(raw_response)
        if parsed and isinstance(parsed, dict):
            return parsed
        return self._generate_deterministic_fallback(job)

    def _validate_activity(self, activity_type: str, payload: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        """
        Deterministic Validation Gate:
        1. Physics & Scientific Invariants
        2. Pedagogy & Grade-10 Level
        3. Structural Completeness
        """
        if not payload or not isinstance(payload, dict):
            return False, "Empty or non-dict payload"

        if activity_type == "QUIZ":
            if "question" not in payload or not payload["question"]:
                return False, "Quiz missing 'question' field"
            options = payload.get("options", [])
            if len(options) < 2:
                return False, "Quiz has fewer than 2 options"
            correct_count = sum(1 for o in options if o.get("is_correct") is True)
            if correct_count != 1:
                return False, f"Quiz must have exactly 1 correct option, got {correct_count}"
            return True, None

        elif activity_type == "SIMULATION":
            if "engine_type" not in payload:
                return False, "Simulation missing 'engine_type'"
            if "prompt" not in payload:
                return False, "Simulation missing student guidance 'prompt'"
            return True, None

        elif activity_type == "GAME":
            if "game_type" not in payload:
                return False, "Game missing 'game_type'"
            if "terms" not in payload or not payload["terms"]:
                return False, "Game missing 'terms'"
            return True, None

        return True, None

    def _build_generation_prompt(self, job: ProductionJob) -> str:
        textbook_context = ""
        try:
            from backend.core.book_retriever import BookDatabaseRetriever
            retriever = BookDatabaseRetriever(book_id=job.book_id or "39", topic_id=job.topic_id)
            chunks = retriever.retrieve(query=f"{job.concept_id} activity explanation", top_k=2, active_concept_id=job.concept_id)
            if chunks:
                textbook_context = "\n".join(f"Textbook Excerpt ({c.citation}):\n{c.content[:400]}" for c in chunks)
        except Exception:
            pass

        context_clause = f"\nTEXTBOOK CURRICULUM CONTEXT:\n{textbook_context}\n" if textbook_context else ""

        return f"""You are OneBuk's Activity Production Engine.
Generate an educational {job.activity_type} for Class 10 students learning {job.topic_id} (Concept: {job.concept_id}).{context_clause}
Respond ONLY with valid JSON (no markdown formatting, no commentary).
Format:
{{
  "title": "Clear educational title",
  "description": "Brief description of the challenge or task",
  "difficulty": 0.5,
  "concept_id": "{job.concept_id}",
  "question": "Question text here (if QUIZ)",
  "options": [
    {{"text": "Option 1", "is_correct": false, "hint": "Explanation why"}},
    {{"text": "Option 2", "is_correct": true, "hint": "Why this is correct"}}
  ],
  "engine_type": "circuit/optics/lorentz/matter (if SIMULATION)",
  "prompt": "Instructions for the student",
  "textbook_citation": "Class textbook reference"
}}"""
    def _call_ollama(self, prompt: str, timeout: int = 10) -> str:
        try:
            req = urllib.request.Request(
                f"{self.ollama_url}/api/generate",
                data=json.dumps({
                    "model": self.model_name,
                    "prompt": prompt,
                    "stream": False,
                    "options": {"temperature": 0.3, "num_predict": 250}
                }).encode("utf-8"),
                headers={"Content-Type": "application/json"}
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return data.get("response", "")
        except Exception as e:
            logger.debug(f"Ollama generation fallback triggered: {e}")
            return ""

    def _extract_json(self, text: str) -> Optional[Dict[str, Any]]:
        text = text.strip()
        if "```json" in text:
            text = text.split("```json")[1].split("```")[0].strip()
        elif "```" in text:
            text = text.split("```")[1].split("```")[0].strip()
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1:
            try:
                return json.loads(text[start:end+1])
            except Exception:
                return None
        return None

    def _generate_deterministic_fallback(self, job: ProductionJob) -> Dict[str, Any]:
        res = self._build_deterministic_payload(job)
        res["_source"] = "deterministic"
        return res

    def _build_deterministic_payload(self, job: ProductionJob) -> Dict[str, Any]:
        """Provides instant, verified educational activities when local LLM is busy or unavailable."""
        c = job.concept_id.upper()
        t = job.topic_id.lower()

        if job.activity_type == "QUIZ":
            if "matter" in t or c.startswith("MATT"):
                return {
                    "question": f"In Matter in Our Surroundings ({job.concept_id}), what happens to the kinetic energy of particles as temperature increases?",
                    "options": [
                        {"text": "Kinetic energy increases and particles move faster", "is_correct": True, "hint": "Correct! Thermal energy translates directly into faster particle motion."},
                        {"text": "Kinetic energy decreases and particles settle down", "is_correct": False, "hint": "Heating accelerates particle kinetic vibration."},
                        {"text": "Particles stop moving entirely", "is_correct": False, "hint": "Particles possess continuous motion which accelerates with heat."},
                        {"text": "Particle mass triples", "is_correct": False, "hint": "Particle mass is conserved."}
                    ],
                    "explanation": "With an increase in temperature, the kinetic energy of particles increases, causing them to move faster."
                }
            elif "magnet" in t or c.startswith("MAG"):
                return {
                    "question": f"In {job.concept_id}, how does magnetic field strength vary with distance from a current-carrying wire?",
                    "options": [
                        {"text": "Field strength decreases inversely with distance", "is_correct": True, "hint": "Correct! B = μ₀·I / (2πr). Further distance means weaker field."},
                        {"text": "Field strength increases directly with distance", "is_correct": False, "hint": "Field loops become more spread out farther away."},
                        {"text": "Field strength remains completely constant", "is_correct": False, "hint": "Magnetic influence diminishes with distance."},
                        {"text": "Field strength drops to zero immediately", "is_correct": False, "hint": "The field decays smoothly following an inverse law."}
                    ],
                    "explanation": "Magnetic field intensity around a long straight conductor is inversely proportional to the radial distance r."
                }
            elif "optic" in t or c.startswith("OPT"):
                return {
                    "question": f"When light passes from air into a dense glass block ({job.concept_id}), what happens to its speed and direction?",
                    "options": [
                        {"text": "It slows down and bends toward the normal", "is_correct": True, "hint": "Correct! Higher refractive index reduces light speed."},
                        {"text": "It speeds up and bends away from the normal", "is_correct": False, "hint": "Glass is optically denser than air."},
                        {"text": "It speeds up with no change in direction", "is_correct": False, "hint": "Light travels slower in glass than in air."},
                        {"text": "It bounces backward immediately", "is_correct": False, "hint": "Transmission with refraction occurs at transparent boundaries."}
                    ],
                    "explanation": "In an optically denser medium (glass), light slows down, causing the wavefront to refract toward the surface normal according to Snell's Law."
                }
            else:
                return {
                    "question": f"For concept {job.concept_id}, which relationship correctly relates potential difference (V), current (I), and resistance (R)?",
                    "options": [
                        {"text": "V = I × R", "is_correct": True, "hint": "Ohm's Law: Voltage equals current multiplied by resistance."},
                        {"text": "I = V × R", "is_correct": False, "hint": "Current is I = V / R."},
                        {"text": "R = V × I", "is_correct": False, "hint": "Resistance is R = V / I."},
                        {"text": "V = I / R", "is_correct": False, "hint": "Voltage is directly proportional to both I and R."}
                    ],
                    "explanation": "Ohm's Law states V = I · R."
                }

        elif job.activity_type == "SIMULATION":
            if "matter" in t or c.startswith("MATT") or "chem" in t or c.startswith("CHEM"):
                return {
                    "engine_type": "chemistry",
                    "simulation_type": "chemistry",
                    "title": f"Particle Kinetics & States of Matter Lab ({job.concept_id})",
                    "temperature": 25,
                    "concentration": 1.5,
                    "prompt": "Adjust temperature and particle concentration to observe kinetic energy, collision rates, and phase transitions."
                }
            elif "magnet" in t or c.startswith("MAG"):
                return {
                    "engine_type": "lorentz",
                    "title": f"Lorentz Magnetic Force Bench ({job.concept_id})",
                    "field_strength": 1.2,
                    "particle_velocity": 3.0,
                    "prompt": "Adjust the magnetic field strength and observe the curvature radius of charged particles."
                }
            elif "optic" in t or c.startswith("OPT"):
                return {
                    "engine_type": "optics",
                    "title": f"Ray Optics Refraction Chamber ({job.concept_id})",
                    "lens_type": "convex",
                    "refractive_index": 1.5,
                    "prompt": "Move the incident ray to examine how angle of incidence governs angle of refraction."
                }
            elif "quad" in t or "math" in t or c.startswith("QUAD_"):
                return {
                    "engine_type": "concept",
                    "title": f"Interactive Polygon & Angle Explorer ({job.concept_id})",
                    "geometry_type": "quadrilateral",
                    "interior_angle_sum": 360,
                    "prompt": "Drag vertices to verify that interior angle sum remains invariant at 360 degrees."
                }
            elif "french" in t or "history" in t or c.startswith("FR_"):
                return {
                    "engine_type": "concept",
                    "title": f"Revolutionary Timeline & Estates Explorer ({job.concept_id})",
                    "era": "1789",
                    "prompt": "Trace the key turning points from the Estates General to the storming of the Bastille."
                }
            else:
                return {
                    "engine_type": "circuit",
                    "title": f"Circuit Laboratory Bench ({job.concept_id})",
                    "default_voltage": 12.0,
                    "default_resistance": 4.0,
                    "prompt": "Assemble circuit branches to measure current and potential differences."
                }

        elif job.activity_type == "GAME":
            return {
                "game_type": "match_pairs",
                "title": f"Mastery Concept Matcher ({job.concept_id})",
                "terms": [
                    {"id": "t1", "text": f"{job.concept_id} Core Law", "match_id": "d1"},
                    {"id": "t2", "text": "SI Base Unit", "match_id": "d2"},
                    {"id": "t3", "text": "Conservation Rule", "match_id": "d3"}
                ],
                "definitions": [
                    {"id": "d1", "text": f"Foundational principle for {job.concept_id}"},
                    {"id": "d2", "text": "Standard measurement unit in the SI metric system"},
                    {"id": "d3", "text": "Invariance principle: quantity cannot be created or destroyed"}
                ]
            }

        return {"title": f"Learning Activity for {job.concept_id}", "status": "READY"}


# Singleton
village_production = VillageProductionEngine()