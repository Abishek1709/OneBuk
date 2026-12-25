"""
OneBuk / IAECLS — Village Activity Registry
===========================================
Persistent SQLite registry tracking the lifecycle of all educational activities
(Quizzes, Simulations, Games, Challenges, Experiments, Formula Drills) across
all books, topics, and concepts.
"""

import json
import sqlite3
import uuid
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime, timezone
from pydantic import BaseModel, Field

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DB_PATH = ROOT_DIR / "DATABASE" / "onebuk.db"


class ActivityRecord(BaseModel):
    activity_id: str
    book_id: str
    topic_id: str
    concept_ids: List[str]
    activity_type: str  # SIMULATION, QUIZ, GAME, CHALLENGE, EXPERIMENT, FORMULA_DRILL, STORY
    title: str
    description: str = ""
    status: str = "READY"  # REQUESTED, PLANNING, GENERATING, VALIDATING, READY, FAILED, STALE
    version: int = 1
    source: str = "CURRICULUM_SEED"  # CURRICULUM_SEED, GEMMA_GENERATED, USER_INVENTED
    generation_model: Optional[str] = None
    difficulty: float = 0.5
    payload: Dict[str, Any] = Field(default_factory=dict)
    evidence_contract: Dict[str, Any] = Field(default_factory=dict)
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class ActivityRegistry:
    """Persistent SQLite registry for all activities in the OneBuk ecosystem."""

    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or DB_PATH
        self._init_db()
        self._seed_default_activities()

    def _get_conn(self) -> sqlite3.Connection:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        with self._get_conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS activity_registry (
                    activity_id TEXT PRIMARY KEY,
                    book_id TEXT NOT NULL,
                    topic_id TEXT NOT NULL,
                    concept_ids TEXT NOT NULL,
                    activity_type TEXT NOT NULL,
                    title TEXT NOT NULL,
                    description TEXT,
                    status TEXT NOT NULL,
                    version INTEGER DEFAULT 1,
                    source TEXT NOT NULL,
                    generation_model TEXT,
                    difficulty REAL DEFAULT 0.5,
                    payload TEXT NOT NULL,
                    evidence_contract TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_activity_topic ON activity_registry(topic_id, activity_type, status);")
            conn.commit()

    def register_activity(self, activity: ActivityRecord) -> str:
        activity.updated_at = datetime.now(timezone.utc).isoformat()
        with self._get_conn() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO activity_registry (
                    activity_id, book_id, topic_id, concept_ids, activity_type,
                    title, description, status, version, source, generation_model,
                    difficulty, payload, evidence_contract, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                activity.activity_id,
                activity.book_id,
                activity.topic_id,
                json.dumps(activity.concept_ids),
                activity.activity_type,
                activity.title,
                activity.description,
                activity.status,
                activity.version,
                activity.source,
                activity.generation_model,
                activity.difficulty,
                json.dumps(activity.payload),
                json.dumps(activity.evidence_contract),
                activity.created_at,
                activity.updated_at
            ))
            conn.commit()
        return activity.activity_id

    def update_status(self, activity_id: str, status: str, payload: Optional[Dict[str, Any]] = None,
                      difficulty: Optional[float] = None) -> bool:
        now = datetime.now(timezone.utc).isoformat()
        with self._get_conn() as conn:
            if payload is not None:
                conn.execute("""
                    UPDATE activity_registry 
                    SET status = ?, payload = ?, updated_at = ?
                    WHERE activity_id = ?
                """, (status, json.dumps(payload), now, activity_id))
            else:
                conn.execute("""
                    UPDATE activity_registry 
                    SET status = ?, updated_at = ?
                    WHERE activity_id = ?
                """, (status, now, activity_id))
            conn.commit()
        return True

    def get_activity(self, activity_id: str) -> Optional[ActivityRecord]:
        with self._get_conn() as conn:
            row = conn.execute("SELECT * FROM activity_registry WHERE activity_id = ?", (activity_id,)).fetchone()
            if not row:
                return None
            return self._row_to_record(row)

    def get_activities_for_topic(self, topic_id: str, activity_type: Optional[str] = None,
                                 status: Optional[str] = None) -> List[ActivityRecord]:
        query = "SELECT * FROM activity_registry WHERE (topic_id = ? OR topic_id LIKE ?)"
        params = [topic_id, f"%{topic_id.split('_')[-1]}%"]
        if activity_type:
            query += " AND activity_type = ?"
            params.append(activity_type)
        if status:
            query += " AND status = ?"
            params.append(status)
        query += " ORDER BY created_at ASC"

        with self._get_conn() as conn:
            rows = conn.execute(query, params).fetchall()
            return [self._row_to_record(r) for r in rows]

    def find_ready_activity(self, topic_id: str, concept_id: Optional[str] = None,
                            activity_type: Optional[str] = None) -> Optional[ActivityRecord]:
        """Find a READY activity matching the topic and optionally a specific concept.
        
        When concept_id is provided, returns ONLY an activity that covers that concept.
        Never silently returns an unrelated activity from the same topic.
        """
        activities = self.get_activities_for_topic(topic_id, activity_type=activity_type, status="READY")
        if not activities:
            return None
        if concept_id:
            for act in activities:
                if concept_id in act.concept_ids:
                    return act
            # No activity covers this specific concept — return None, not an unrelated one
            return None
        return activities[0]

    def register_specification(self, spec: Any) -> str:
        """Registers a declarative ActivitySpecification into persistent registry."""
        record = ActivityRecord(
            activity_id=spec.id,
            book_id=spec.book_id,
            topic_id=spec.topic_id,
            concept_ids=[spec.concept_id],
            activity_type=spec.kind.upper() if spec.kind == "simulation" else ("QUIZ" if spec.kind == "structured" else "EXPERIMENT"),
            title=spec.title,
            description=spec.description,
            status=spec.status,
            version=spec.version,
            source="SPECIFICATION_ENGINE",
            payload=spec.to_record_payload(),
            evidence_contract=spec.evidence_contract.dict() if hasattr(spec.evidence_contract, "dict") else {}
        )
        return self.register_activity(record)

    def get_specification(self, activity_id: str) -> Optional[Any]:
        """Loads an ActivitySpecification by ID."""
        record = self.get_activity(activity_id)
        if not record:
            return None
        from backend.core.activity_specification import ActivitySpecification
        return ActivitySpecification.from_record(record)

    def _row_to_record(self, row: sqlite3.Row) -> ActivityRecord:
        try:
            concept_ids = json.loads(row["concept_ids"])
        except Exception:
            concept_ids = [row["concept_ids"]]
        try:
            payload = json.loads(row["payload"])
        except Exception:
            payload = {}
        try:
            evidence_contract = json.loads(row["evidence_contract"]) if row["evidence_contract"] else {}
        except Exception:
            evidence_contract = {}

        return ActivityRecord(
            activity_id=row["activity_id"],
            book_id=row["book_id"],
            topic_id=row["topic_id"],
            concept_ids=concept_ids,
            activity_type=row["activity_type"],
            title=row["title"],
            description=row["description"] or "",
            status=row["status"],
            version=row["version"],
            source=row["source"],
            generation_model=row["generation_model"],
            difficulty=row["difficulty"],
            payload=payload,
            evidence_contract=evidence_contract,
            created_at=row["created_at"],
            updated_at=row["updated_at"]
        )

    def _seed_default_activities(self):
        """Seed foundational curriculum activities for Electricity, Optics, and Magnetism."""
        with self._get_conn() as conn:
            count = conn.execute("SELECT COUNT(*) as c FROM activity_registry").fetchone()["c"]
            if count > 0:
                return

        seeds = [
            # ── 1. ELECTRIC CIRCUITS ──
            ActivityRecord(
                activity_id="act_sim_ec_05",
                book_id="science",
                topic_id="ncert_physics_class10_electricity",
                concept_ids=["EC_05", "EC_04"],
                activity_type="SIMULATION",
                title="Ohm's Law Variable Voltage & Resistance Bench",
                description="Adjust voltage (0-24V) and resistance (1-100Ω) to observe live current I = V/R and power dissipation.",
                status="READY",
                source="CURRICULUM_SEED",
                difficulty=0.4,
                payload={
                    "engine_type": "circuit",
                    "components": ["battery", "resistor", "ammeter", "voltmeter"],
                    "default_voltage": 12.0,
                    "default_resistance": 4.0,
                    "target_current": 3.0,
                    "prompt": "Verify Ohm's Law by finding the resistance that results in exactly 3.0 Amperes from a 12V battery."
                }
            ),
            ActivityRecord(
                activity_id="act_quiz_ec_05_01",
                book_id="science",
                topic_id="ncert_physics_class10_electricity",
                concept_ids=["EC_05"],
                activity_type="QUIZ",
                title="Ohm's Law Proportionality Check",
                description="Conceptual check on current response to doubled resistance.",
                status="READY",
                source="CURRICULUM_SEED",
                difficulty=0.3,
                payload={
                    "question": "If the voltage across a conductor remains constant while its resistance is doubled, what happens to the electric current?",
                    "options": [
                        {"text": "Current doubles", "is_correct": False, "hint": "I is inversely proportional to R (I = V / R)."},
                        {"text": "Current is halved", "is_correct": True, "hint": "Correct! Since I = V / R, doubling R cuts I by half."},
                        {"text": "Current remains unchanged", "is_correct": False, "hint": "Resistance impedes charge flow."},
                        {"text": "Current quadruples", "is_correct": False, "hint": "Increasing resistance slows down charge flow."}
                    ],
                    "explanation": "According to Ohm's Law, current I is directly proportional to voltage V and inversely proportional to resistance R (I = V / R)."
                }
            ),
            ActivityRecord(
                activity_id="act_game_ec_match",
                book_id="science",
                topic_id="ncert_physics_class10_electricity",
                concept_ids=["EC_01", "EC_02", "EC_03", "EC_05"],
                activity_type="GAME",
                title="Electric Units & Symbols Speed Match",
                description="Pair fundamental electrical quantities with their SI units and symbols.",
                status="READY",
                source="CURRICULUM_SEED",
                difficulty=0.35,
                payload={
                    "game_type": "match_pairs",
                    "terms": [
                        {"id": "t1", "text": "Electric Current (I)", "match_id": "d1"},
                        {"id": "t2", "text": "Potential Difference (V)", "match_id": "d2"},
                        {"id": "t3", "text": "Resistance (R)", "match_id": "d3"},
                        {"id": "t4", "text": "Electric Charge (Q)", "match_id": "d4"}
                    ],
                    "definitions": [
                        {"id": "d1", "text": "Amperes (A = Coulombs/sec)"},
                        {"id": "d2", "text": "Volts (V = Joules/Coulomb)"},
                        {"id": "d3", "text": "Ohms (Ω = Volts/Ampere)"},
                        {"id": "d4", "text": "Coulombs (C = 6.25 × 10¹⁸ e)"}
                    ]
                }
            ),

            # ── 2. MAGNETISM ──
            ActivityRecord(
                activity_id="act_sim_mag_01",
                book_id="science",
                topic_id="ncert_physics_class10_magnetism",
                concept_ids=["MAG_01", "MAG_03"],
                activity_type="SIMULATION",
                title="Lorentz Magnetic Field & Deflection Simulator",
                description="Simulate the magnetic field surrounding conductors and Lorentz deflection F = q(v × B).",
                status="READY",
                source="CURRICULUM_SEED",
                difficulty=0.5,
                payload={
                    "engine_type": "lorentz",
                    "field_strength": 1.5,
                    "particle_velocity": 2.0,
                    "target_deflection_radius": 50,
                    "prompt": "Observe how charged particles curve when entering a perpendicular magnetic field."
                }
            ),
            ActivityRecord(
                activity_id="act_quiz_mag_01_01",
                book_id="science",
                topic_id="ncert_physics_class10_magnetism",
                concept_ids=["MAG_01"],
                activity_type="QUIZ",
                title="Magnetic Field Line Properties",
                description="Diagnostic on magnetic flux loops and compass orientation.",
                status="READY",
                source="CURRICULUM_SEED",
                difficulty=0.3,
                payload={
                    "question": "Which of the following is an invariant property of magnetic field lines outside a bar magnet?",
                    "options": [
                        {"text": "They emerge from the South pole and enter the North pole", "is_correct": False, "hint": "Outside a magnet, lines emerge from the North pole."},
                        {"text": "They emerge from the North pole and enter the South pole", "is_correct": True, "hint": "Spot on! Magnetic field lines emerge from the North and loop to the South."},
                        {"text": "They can intersect each other at strong field points", "is_correct": False, "hint": "Field lines never intersect, as a compass can only point in one direction."},
                        {"text": "They form straight open-ended lines into infinity", "is_correct": False, "hint": "Magnetic field lines always form closed continuous loops."}
                    ],
                    "explanation": "By convention, magnetic field lines emerge from the North pole and enter the South pole outside the magnet, forming continuous closed loops."
                }
            ),
            ActivityRecord(
                activity_id="act_quiz_mag_01_02",
                book_id="science",
                topic_id="ncert_physics_class10_magnetism",
                concept_ids=["MAG_01", "MAG_02"],
                activity_type="QUIZ",
                title="Right-Hand Thumb Rule & Field Direction",
                description="Determine magnetic field orientation surrounding a current-carrying straight conductor.",
                status="READY",
                source="CURRICULUM_SEED",
                difficulty=0.45,
                payload={
                    "question": "According to the Right-Hand Thumb Rule, if your thumb points in the direction of conventional current, what do your curled fingers indicate?",
                    "options": [
                        {"text": "The direction of magnetic field lines encircling the conductor", "is_correct": True, "hint": "Exactly! The curl of fingers indicates concentric circular magnetic lines of force."},
                        {"text": "The electrostatic force on nearby neutral atoms", "is_correct": False, "hint": "Neutral atoms experience no electrostatic force."},
                        {"text": "The flow direction of negative electrons", "is_correct": False, "hint": "Thumb points along conventional current (positive charge flow)."},
                        {"text": "The gravitational field gradient around the wire", "is_correct": False, "hint": "Gravity is independent of current."}
                    ],
                    "explanation": "The Right-Hand Thumb Rule indicates that if the thumb points along the current, the curled fingers give the direction of the concentric magnetic field lines."
                }
            ),

            # ── 3. OPTICS ──
            ActivityRecord(
                activity_id="act_sim_opt_01",
                book_id="science",
                topic_id="ncert_physics_class10_optics",
                concept_ids=["OPT_01", "OPT_03"],
                activity_type="SIMULATION",
                title="Ray Optics Bench: Snell's Law & Refraction",
                description="Direct light rays through glass prisms and lenses to measure angle of refraction and focal convergence.",
                status="READY",
                source="CURRICULUM_SEED",
                difficulty=0.45,
                payload={
                    "engine_type": "optics",
                    "lens_type": "convex",
                    "focal_length": 150,
                    "refractive_index": 1.5,
                    "prompt": "Move the object past 2F and observe whether the real inverted image shrinks or magnifies."
                }
            ),
            ActivityRecord(
                activity_id="act_quiz_opt_01_01",
                book_id="science",
                topic_id="ncert_physics_class10_optics",
                concept_ids=["OPT_01"],
                activity_type="QUIZ",
                title="Laws of Reflection Verification",
                description="Angle of incidence and virtual image geometry.",
                status="READY",
                source="CURRICULUM_SEED",
                difficulty=0.25,
                payload={
                    "question": "A ray of light strikes a plane mirror with an angle of incidence of 35°. What is the angle between the incident ray and the reflected ray?",
                    "options": [
                        {"text": "35°", "is_correct": False, "hint": "Angle of reflection is also 35°. What is their total angle?"},
                        {"text": "70°", "is_correct": True, "hint": "Excellent! By the law of reflection, ∠r = ∠i = 35°. Total angle = 35° + 35° = 70°."},
                        {"text": "55°", "is_correct": False, "hint": "55° is the angle with the mirror surface (glancing angle)."},
                        {"text": "90°", "is_correct": False, "hint": "Calculate ∠i + ∠r."}
                    ],
                    "explanation": "Since the angle of incidence equals the angle of reflection (∠i = ∠r = 35°), the total angle between the incident and reflected rays is 35° + 35° = 70°."
                }
            )
        ]

        for item in seeds:
            self.register_activity(item)


# Singleton
activity_registry = ActivityRegistry()