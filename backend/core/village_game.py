"""
OneBuk / IAECLS — Clash of Clans-Style Cognitive Village Engine
================================================================
Manages the persistent isometric village state, buildings, animated residents,
resource banks (Gold, Mastery Spark, Gems), and recruitment pipeline.
"""

import sqlite3
import time
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional
from pydantic import BaseModel, Field

logger = logging.getLogger("onebuk.village_game")

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DB_PATH = ROOT_DIR / "DATABASE" / "onebuk.db"

# Import active context store for dynamic topic resolution
try:
    from backend.core.active_context import active_context_store
except ImportError:
    active_context_store = None


class VillagerRecruitRequest(BaseModel):
    name: str
    role: str  # Physics Explorer, Concept Scribe, Diagnostic Detective, Arena Gladiator, Spark Harvester
    assigned_building_id: int = 1
    color: str = "#4C7DFF"


class BuildingUpgradeRequest(BaseModel):
    building_id: int


class VillageGameEngine:
    """
    Manages the persistent SQLite tables and simulation logic for the
    Clash of Clans style Cognitive Village in OneBuk OS.
    """

    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or DB_PATH
        self._init_db()

    def _get_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        """Initializes tables and seeds default Clash of Clans-inspired village layout."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._get_conn() as conn:
            cur = conn.cursor()

            # 1. Buildings Table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS village_buildings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    building_type TEXT NOT NULL,
                    name TEXT NOT NULL,
                    level INTEGER DEFAULT 1,
                    grid_x INTEGER NOT NULL,
                    grid_y INTEGER NOT NULL,
                    status TEXT DEFAULT 'READY',
                    upgrade_cost_gold INTEGER DEFAULT 500,
                    upgrade_cost_spark INTEGER DEFAULT 300,
                    description TEXT DEFAULT '',
                    assigned_villager_id INTEGER DEFAULT NULL
                )
            """)

            # 2. Villagers Table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS village_residents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    role TEXT NOT NULL,
                    assigned_building_id INTEGER DEFAULT 1,
                    speed REAL DEFAULT 1.0,
                    color TEXT DEFAULT '#4C7DFF',
                    current_x REAL DEFAULT 5.0,
                    current_y REAL DEFAULT 5.0,
                    speech_quip TEXT DEFAULT 'Working for the village!',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 3. Resources & Level Table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS village_resources (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    level INTEGER DEFAULT 21,
                    xp INTEGER DEFAULT 8450,
                    xp_next_level INTEGER DEFAULT 10000,
                    gold INTEGER DEFAULT 171260,
                    gold_capacity INTEGER DEFAULT 250000,
                    mastery_spark INTEGER DEFAULT 98901,
                    spark_capacity INTEGER DEFAULT 150000,
                    gems INTEGER DEFAULT 188,
                    max_builders INTEGER DEFAULT 4,
                    last_collected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Seed default resources if empty
            cur.execute("SELECT COUNT(*) FROM village_resources")
            if cur.fetchone()[0] == 0:
                cur.execute("""
                    INSERT INTO village_resources (id, level, xp, xp_next_level, gold, gold_capacity, mastery_spark, spark_capacity, gems, max_builders)
                    VALUES (1, 21, 8450, 10000, 171260, 250000, 98901, 150000, 188, 4)
                """)

            # Seed default buildings if empty
            cur.execute("SELECT COUNT(*) FROM village_buildings")
            if cur.fetchone()[0] == 0:
                default_buildings = [
                    (1, 'town_hall', "Governor's Town Hall", 5, 5, 5, 'READY', 2500, 1500, 'Centerpiece fortress of the cognitive village.'),
                    (2, 'observatory', "Student Brain Observatory", 3, 3, 4, 'READY', 1200, 800, 'Celestial research lab computing Bayesian Knowledge Tracing.'),
                    (3, 'archive', "Knowledge Graph Archive", 3, 7, 4, 'READY', 1000, 600, 'Grand library mapping prerequisite DAG unlock trees.'),
                    (4, 'spark_battery', "Mastery Spark Battery", 4, 3, 7, 'READY', 800, 400, 'Glass elixir vessel storing electro-plasma mastery sparks.'),
                    (5, 'gold_vault', "Knowledge Gold Vault", 4, 7, 7, 'READY', 800, 400, 'Reinforced vault guarding student achievement gold.'),
                    (6, 'simulation_lab', "Simulation Physics Lab", 3, 4, 2, 'READY', 1500, 1000, 'Alchemy cauldron with ray optics prisms and Lorentz coils.'),
                    (7, 'diagnostic_forge', "Diagnostic Trap Forge", 2, 6, 2, 'READY', 900, 500, 'Workshop forging cognitive misconception traps.'),
                    (8, 'arena_camp', "Challenge Arena & Camp", 3, 2, 5, 'READY', 1100, 700, 'Sand dueling grounds for 1v1 peer Ghost AI battles.'),
                    (9, 'hardware_shed', "Hardware Tinkerer's Shed", 2, 8, 5, 'READY', 750, 450, 'Workshop with Raspberry Pi breadboards and GPIO continuity.'),
                    (10, 'cottage', "Bramble Cottage & Fire", 2, 5, 8, 'READY', 500, 300, 'Cozy resting camp with chimney smoke and firepit.')
                ]
                cur.executemany("""
                    INSERT INTO village_buildings (id, building_type, name, level, grid_x, grid_y, status, upgrade_cost_gold, upgrade_cost_spark, description)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, default_buildings)

            # Seed default residents if empty
            cur.execute("SELECT COUNT(*) FROM village_residents")
            if cur.fetchone()[0] == 0:
                default_residents = [
                    ("Bramble Mascot", "Chief Companion", 10, 1.2, "#FF5C5C", 5.0, 8.0, "Prism spectacles on! Let's explore ray optics!"),
                    ("Scholar Elena", "Concept Scribe", 3, 0.9, "#3498DB", 7.0, 4.0, "Documenting Ohm's Law and series resistance."),
                    ("Engineer Devon", "Physics Explorer", 6, 1.0, "#F39C12", 4.0, 2.0, "Snell's Law refraction index calibrated."),
                    ("Builder Marcus", "Spark Harvester", 4, 0.8, "#2ECC71", 3.0, 7.0, "Harvesting +25 Mastery Sparks from battery.")
                ]
                cur.executemany("""
                    INSERT INTO village_residents (name, role, assigned_building_id, speed, color, current_x, current_y, speech_quip)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, default_residents)

            conn.commit()

    def get_village_state(self) -> Dict[str, Any]:
        """Returns complete village state: resources, buildings, and residents."""
        with self._get_conn() as conn:
            cur = conn.cursor()

            cur.execute("SELECT * FROM village_resources WHERE id = 1")
            res_row = cur.fetchone()
            resources = dict(res_row) if res_row else {}

            cur.execute("SELECT * FROM village_buildings ORDER BY id ASC")
            buildings = [dict(r) for r in cur.fetchall()]

            cur.execute("SELECT * FROM village_residents ORDER BY id ASC")
            residents = [dict(r) for r in cur.fetchall()]

            active_builders = len(residents)
            max_builders = resources.get("max_builders", 4)

            return {
                "resources": resources,
                "buildings": buildings,
                "residents": residents,
                "active_builders": active_builders,
                "max_builders": max_builders,
                "primed_topic": self._get_active_topic_label(),
                "timestamp": time.time()
            }

    def _get_active_topic_label(self) -> str:
        """Resolves the active topic label from the context store, falling back gracefully."""
        try:
            if active_context_store:
                ctx = active_context_store.get_context(1)
                if ctx and ctx.topic_label:
                    return ctx.topic_label
        except Exception:
            pass
        return "Active Topic"

    def recruit_villager(self, req: VillagerRecruitRequest) -> Dict[str, Any]:
        """Recruits a new custom villager and spawns them at their assigned building."""
        with self._get_conn() as conn:
            cur = conn.cursor()

            # Check capacity
            cur.execute("SELECT max_builders FROM village_resources WHERE id = 1")
            max_b = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM village_residents")
            current_count = cur.fetchone()[0]

            if current_count >= max_b:
                # Expand capacity if needed for gamification
                cur.execute("UPDATE village_resources SET max_builders = max_builders + 1 WHERE id = 1")

            # Determine coordinates based on assigned building
            cur.execute("SELECT grid_x, grid_y FROM village_buildings WHERE id = ?", (req.assigned_building_id,))
            b_row = cur.fetchone()
            gx = b_row["grid_x"] if b_row else 5.0
            gy = b_row["grid_y"] if b_row else 5.0

            quips = {
                "Physics Explorer": "Calculating refractive index and particle kinetics!",
                "Concept Scribe": "Cataloging prerequisite DAG nodes into the archive.",
                "Diagnostic Detective": "Zero misconception traps detected in this sector.",
                "Arena Gladiator": "Ready for 1v1 battle against peer Ghost AI!",
                "Spark Harvester": "Harvesting +15 Mastery Sparks for the battery."
            }
            quip = quips.get(req.role, f"Reporting for duty at building {req.assigned_building_id}!")

            cur.execute("""
                INSERT INTO village_residents (name, role, assigned_building_id, speed, color, current_x, current_y, speech_quip)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (req.name, req.role, req.assigned_building_id, 1.0, req.color, float(gx), float(gy), quip))
            villager_id = cur.lastrowid

            # Reward small XP for recruiting
            cur.execute("UPDATE village_resources SET xp = xp + 150 WHERE id = 1")
            conn.commit()

        return {
            "status": "success",
            "villager_id": villager_id,
            "name": req.name,
            "role": req.role,
            "message": f"Villager '{req.name}' successfully summoned to the village!"
        }

    def upgrade_building(self, building_id: int) -> Dict[str, Any]:
        """Upgrades a building level, deducting Gold and Spark resources."""
        with self._get_conn() as conn:
            cur = conn.cursor()

            cur.execute("SELECT * FROM village_buildings WHERE id = ?", (building_id,))
            b_row = cur.fetchone()
            if not b_row:
                raise ValueError(f"Building {building_id} not found")

            b = dict(b_row)
            cost_gold = b["upgrade_cost_gold"]
            cost_spark = b["upgrade_cost_spark"]

            cur.execute("SELECT gold, mastery_spark FROM village_resources WHERE id = 1")
            r_row = cur.fetchone()
            gold, spark = r_row[0], r_row[1]

            if gold < cost_gold or spark < cost_spark:
                raise ValueError(f"Insufficient resources. Need {cost_gold} Gold and {cost_spark} Spark.")

            new_level = b["level"] + 1
            new_cost_gold = int(cost_gold * 1.5)
            new_cost_spark = int(cost_spark * 1.5)

            cur.execute("""
                UPDATE village_buildings
                SET level = ?, upgrade_cost_gold = ?, upgrade_cost_spark = ?
                WHERE id = ?
            """, (new_level, new_cost_gold, new_cost_spark, building_id))

            cur.execute("""
                UPDATE village_resources
                SET gold = gold - ?, mastery_spark = mastery_spark - ?, xp = xp + 300
                WHERE id = 1
            """, (cost_gold, cost_spark))

            conn.commit()

        return {
            "status": "success",
            "building_id": building_id,
            "name": b["name"],
            "new_level": new_level,
            "message": f"{b['name']} upgraded to Level {new_level}!"
        }

    def collect_resources(self, student_id: Optional[int] = None) -> Dict[str, Any]:
        """Harvests Gold and Mastery Spark based on actual learning activity.
        Rewards scale with the student's recent attempt count and mastery changes."""
        with self._get_conn() as conn:
            cur = conn.cursor()

            # Evidence-based harvest: check recent learning activity
            base_gold = 200  # Baseline for logging in
            base_spark = 100
            try:
                if student_id is not None:
                    cur.execute("SELECT COUNT(*) as c FROM learning_evidence WHERE student_id = ? AND created_at > datetime('now', '-1 hour')", (student_id,))
                else:
                    cur.execute("SELECT COUNT(*) as c FROM learning_evidence WHERE created_at > datetime('now', '-1 hour')")
                row = cur.fetchone()
                recent_evidence = row[0] if row else 0
            except Exception:
                recent_evidence = 0

            # Scale rewards by actual learning evidence (capped)
            evidence_bonus = min(recent_evidence, 10)  # Cap at 10 recent evidence items
            earned_gold = base_gold + (evidence_bonus * 130)  # 200-1500 range
            earned_spark = base_spark + (evidence_bonus * 85)  # 100-950 range

            cur.execute("""
                UPDATE village_resources
                SET gold = MIN(gold_capacity, gold + ?),
                    mastery_spark = MIN(spark_capacity, mastery_spark + ?),
                    last_collected_at = CURRENT_TIMESTAMP
                WHERE id = 1
            """, (earned_gold, earned_spark))
            conn.commit()

            cur.execute("SELECT gold, mastery_spark FROM village_resources WHERE id = 1")
            row = cur.fetchone()
            current_gold, current_spark = row[0], row[1]

        return {
            "status": "success",
            "collected_gold": earned_gold,
            "collected_spark": earned_spark,
            "current_gold": current_gold,
            "current_spark": current_spark,
            "message": f"Harvested +{earned_gold} Gold and +{earned_spark} Mastery Spark!"
        }

    def dismiss_villager(self, villager_id: int) -> Dict[str, Any]:
        """Dismisses or retires a villager from the village."""
        with self._get_conn() as conn:
            cur = conn.cursor()
            cur.execute("DELETE FROM village_residents WHERE id = ?", (villager_id,))
            conn.commit()

        return {"status": "success", "villager_id": villager_id, "message": "Villager retired."}

    def reset_defaults(self):
        """Resets village resources, buildings, and residents to initial seed values."""
        with self._get_conn() as conn:
            cur = conn.cursor()
            cur.execute("DELETE FROM village_residents")
            cur.execute("DELETE FROM village_buildings")
            cur.execute("DELETE FROM village_resources")
            conn.commit()
        self._init_db()


# Global Game Engine Instance
village_game = VillageGameEngine()

