"""
Initialize and Seed the Canonical OneBuk SQLite Database (DATABASE/onebuk.db)
=============================================================================
This script sets up the unified, normalized database schema for OneBuk / IAECLS,
enabling WAL mode, foreign keys, multi-dimensional student models, and a configurable
evidence confidence rubric.
"""

import os
import json
import sqlite3
from pathlib import Path

DB_DIR = Path(__file__).resolve().parent.parent / "DATABASE"
DB_PATH = DB_DIR / "onebuk.db"
GRAPH_PATH = Path(__file__).resolve().parent.parent / "DATA" / "electric_circuits_graph.json"

def init_db():
    DB_DIR.mkdir(parents=True, exist_ok=True)
    
    # If the database file exists, we can safely connect and initialize tables with IF NOT EXISTS
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA synchronous = NORMAL;")
    cursor = conn.cursor()

    print(f"Creating tables in {DB_PATH}...")

    # 1. STUDENTS
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS students (
        student_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        grade_level TEXT DEFAULT 'K-12',
        active_session_id TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # 2. CONCEPTS
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS concepts (
        concept_id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        domain TEXT DEFAULT 'Physics',
        difficulty REAL DEFAULT 0.5,
        dependency_threshold REAL DEFAULT 70.0,
        description TEXT,
        formula_json TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # 3. PREREQUISITES (Knowledge Graph DAG Edges)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS prerequisites (
        concept_id TEXT NOT NULL,
        prerequisite_concept_id TEXT NOT NULL,
        relationship_type TEXT DEFAULT 'STRICT_PREREQUISITE',
        weight REAL DEFAULT 1.0,
        PRIMARY KEY (concept_id, prerequisite_concept_id),
        FOREIGN KEY (concept_id) REFERENCES concepts(concept_id) ON DELETE CASCADE,
        FOREIGN KEY (prerequisite_concept_id) REFERENCES concepts(concept_id) ON DELETE CASCADE
    );
    """)

    # 4. MICRO SKILLS
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS micro_skills (
        skill_id TEXT PRIMARY KEY,
        concept_id TEXT NOT NULL,
        name TEXT NOT NULL,
        description TEXT,
        FOREIGN KEY (concept_id) REFERENCES concepts(concept_id) ON DELETE CASCADE
    );
    """)

    # 5. STUDENT CONCEPT STATE (Authoritative Cognitive Twin)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS student_concept_state (
        student_id INTEGER NOT NULL,
        concept_id TEXT NOT NULL,
        p_learned REAL DEFAULT 0.20 CHECK (p_learned BETWEEN 0.01 AND 0.99),
        memory_stability REAL DEFAULT 0.50 CHECK (memory_stability BETWEEN 0.10 AND 1.00),
        mastery_score REAL DEFAULT 10.0 CHECK (mastery_score BETWEEN 0.0 AND 100.0),
        p_guess REAL DEFAULT 0.20,
        p_slip REAL DEFAULT 0.10,
        p_transition REAL DEFAULT 0.15,
        decay_lambda REAL DEFAULT 0.05,
        definition_mastery REAL DEFAULT 0.0,
        conceptual_mastery REAL DEFAULT 0.0,
        numerical_mastery REAL DEFAULT 0.0,
        application_mastery REAL DEFAULT 0.0,
        experimental_mastery REAL DEFAULT 0.0,
        confidence_interval REAL DEFAULT 0.30,
        attempt_count INTEGER DEFAULT 0,
        mistake_streak INTEGER DEFAULT 0,
        status TEXT DEFAULT 'LOCKED' CHECK (status IN ('LOCKED', 'UNLOCKED', 'IN_PROGRESS', 'MASTERED', 'AT_RISK')),
        last_interaction DATETIME,
        PRIMARY KEY (student_id, concept_id),
        FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
        FOREIGN KEY (concept_id) REFERENCES concepts(concept_id) ON DELETE CASCADE
    );
    """)

    # 6. STUDENT MICRO SKILL STATE
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS student_micro_skill_state (
        student_id INTEGER NOT NULL,
        concept_id TEXT NOT NULL,
        skill_id TEXT NOT NULL,
        score REAL DEFAULT 0.50 CHECK (score BETWEEN 0.0 AND 1.0),
        last_updated DATETIME DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY (student_id, concept_id, skill_id),
        FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
        FOREIGN KEY (concept_id) REFERENCES concepts(concept_id) ON DELETE CASCADE,
        FOREIGN KEY (skill_id) REFERENCES micro_skills(skill_id) ON DELETE CASCADE
    );
    """)

    # 7. LEARNING INTERACTIONS (Raw Stream)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS learning_interactions (
        interaction_id TEXT PRIMARY KEY,
        student_id INTEGER NOT NULL,
        session_id TEXT NOT NULL,
        concept_id TEXT NOT NULL,
        interaction_type TEXT NOT NULL,
        raw_payload TEXT NOT NULL,
        response_time_seconds REAL,
        hints_requested INTEGER DEFAULT 0,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
        FOREIGN KEY (concept_id) REFERENCES concepts(concept_id) ON DELETE CASCADE
    );
    """)

    # 8. EVIDENCE CONFIDENCE RUBRIC (Configurable & Versioned Parameters)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS evidence_confidence_rubric (
        rubric_id TEXT PRIMARY KEY,
        source TEXT NOT NULL,
        signal_type TEXT NOT NULL,
        base_confidence REAL NOT NULL CHECK (base_confidence BETWEEN 0.0 AND 1.0),
        weight REAL NOT NULL DEFAULT 1.0,
        version TEXT NOT NULL DEFAULT '1.0.0',
        description TEXT,
        is_active BOOLEAN DEFAULT 1,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # 9. LEARNING EVIDENCE (Traceable Cognitive Evidence)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS learning_evidence (
        evidence_id TEXT PRIMARY KEY,
        interaction_id TEXT NOT NULL,
        student_id INTEGER NOT NULL,
        concept_id TEXT NOT NULL,
        skill_id TEXT,
        source TEXT NOT NULL,
        signal_type TEXT NOT NULL,
        observation TEXT NOT NULL,
        strength REAL NOT NULL CHECK (strength BETWEEN 0.0 AND 1.0),
        confidence REAL NOT NULL CHECK (confidence BETWEEN 0.0 AND 1.0),
        metadata_json TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (interaction_id) REFERENCES learning_interactions(interaction_id) ON DELETE CASCADE,
        FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
        FOREIGN KEY (concept_id) REFERENCES concepts(concept_id) ON DELETE CASCADE
    );
    """)

    # 10. MISCONCEPTION CATALOG
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS misconception_catalog (
        misconception_id TEXT PRIMARY KEY,
        concept_id TEXT NOT NULL,
        name TEXT NOT NULL,
        description TEXT,
        regex_patterns TEXT NOT NULL,
        impact_skill_id TEXT,
        impact_delta REAL DEFAULT -0.20,
        FOREIGN KEY (concept_id) REFERENCES concepts(concept_id) ON DELETE CASCADE
    );
    """)

    # 11. STUDENT ACTIVE MISCONCEPTIONS
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS student_active_misconceptions (
        student_id INTEGER NOT NULL,
        concept_id TEXT NOT NULL,
        misconception_id TEXT NOT NULL,
        frequency INTEGER DEFAULT 1,
        status TEXT DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE', 'RESOLVING', 'RESOLVED')),
        first_detected DATETIME DEFAULT CURRENT_TIMESTAMP,
        last_detected DATETIME DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY (student_id, concept_id, misconception_id),
        FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
        FOREIGN KEY (concept_id) REFERENCES concepts(concept_id) ON DELETE CASCADE,
        FOREIGN KEY (misconception_id) REFERENCES misconception_catalog(misconception_id) ON DELETE CASCADE
    );
    """)

    # 12. GOVERNOR DECISIONS (Auditable Decision Log with Machine-Readable Trace)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS governor_decisions (
        decision_id TEXT PRIMARY KEY,
        student_id INTEGER NOT NULL,
        session_id TEXT NOT NULL,
        concept_id TEXT NOT NULL,
        decision_type TEXT NOT NULL,
        target_concept_id TEXT,
        rationale_json TEXT NOT NULL,
        confidence REAL NOT NULL,
        executed_action TEXT NOT NULL,
        cycle_trace_json TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE
    );
    """)

    # 13. SIMULATION TASKS & ATTEMPTS
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS simulation_tasks (
        task_id TEXT PRIMARY KEY,
        concept_id TEXT NOT NULL,
        title TEXT NOT NULL,
        description TEXT NOT NULL,
        target_value REAL NOT NULL,
        tolerance REAL DEFAULT 0.05,
        available_components_json TEXT NOT NULL,
        hint TEXT,
        FOREIGN KEY (concept_id) REFERENCES concepts(concept_id) ON DELETE CASCADE
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS simulation_attempts (
        attempt_id TEXT PRIMARY KEY,
        student_id INTEGER NOT NULL,
        task_id TEXT NOT NULL,
        is_success BOOLEAN NOT NULL,
        components_placed TEXT NOT NULL,
        computed_current REAL,
        computed_resistance REAL,
        error_tag TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
        FOREIGN KEY (task_id) REFERENCES simulation_tasks(task_id) ON DELETE CASCADE
    );
    """)

    # 14. IMPROVEMENT PROPOSALS (Controlled Self-Improvement)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS improvement_proposals (
        proposal_id TEXT PRIMARY KEY,
        proposing_agent TEXT NOT NULL,
        proposal_type TEXT NOT NULL,
        proposal_payload TEXT NOT NULL,
        evaluation_score REAL,
        status TEXT DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'EVALUATING', 'APPROVED', 'REJECTED')),
        human_approved BOOLEAN DEFAULT 0,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # 15. LEARNING SESSIONS (Session Persistence & History)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS learning_sessions (
        session_id TEXT PRIMARY KEY,
        student_id INTEGER NOT NULL,
        started_at DATETIME NOT NULL,
        ended_at DATETIME,
        session_type TEXT DEFAULT 'LEARNING',
        summary_json TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE
    );
    """)

    # 16. EBBINGHAUS RETENTION CONFIGURATION (Versioned Parameters)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS ebbinghaus_config (
        config_version TEXT PRIMARY KEY,
        decay_lambda_default REAL DEFAULT 0.05,
        review_threshold_mastery REAL DEFAULT 65.0,
        min_stability_floor REAL DEFAULT 0.10,
        spacing_intervals_days_json TEXT DEFAULT '[1.0, 3.0, 7.0, 14.0, 30.0]',
        warmup_max_concepts INTEGER DEFAULT 2,
        stability_reinforcement_boost REAL DEFAULT 0.20,
        is_active BOOLEAN DEFAULT 1,
        description TEXT,
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """)

    cursor.execute("""
    INSERT OR IGNORE INTO ebbinghaus_config 
    (config_version, decay_lambda_default, review_threshold_mastery, min_stability_floor, 
     spacing_intervals_days_json, warmup_max_concepts, stability_reinforcement_boost, is_active, description)
    VALUES ('1.0.0', 0.05, 65.0, 0.10, '[1.0, 3.0, 7.0, 14.0, 30.0]', 2, 0.20, 1, 'Standard Leitner-Ebbinghaus Default Calibration')
    """)

    # Performance Indexes
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_concept_state ON student_concept_state(student_id, concept_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_evidence_concept ON learning_evidence(student_id, concept_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_prereq_concept ON prerequisites(concept_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_gov_decisions ON governor_decisions(student_id, session_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_sessions_student ON learning_sessions(student_id, started_at);")

    conn.commit()
    print("Base schema initialized successfully.")

    # ── SEEDING KNOWLEDGE GRAPH DATA ──────────────────────────────────────────
    if GRAPH_PATH.exists():
        print(f"Seeding concepts from {GRAPH_PATH}...")
        with open(GRAPH_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)

        circuits_data = data.get("Science", {}).get("Electric Circuits", [])
        for node in circuits_data:
            cid = node["id"]
            name = node["name"]
            diff = node.get("difficulty", 1) / 5.0 # Normalized 0.2 to 1.0
            desc = node.get("core_principle", {}).get("scientific_definition", "")
            formula_str = json.dumps(node.get("formula", {}))

            cursor.execute("""
                INSERT INTO concepts (concept_id, name, domain, difficulty, description, formula_json)
                VALUES (?, ?, 'Electric Circuits', ?, ?, ?)
                ON CONFLICT(concept_id) DO UPDATE SET
                    name = excluded.name,
                    difficulty = excluded.difficulty,
                    description = excluded.description,
                    formula_json = excluded.formula_json;
            """, (cid, name, diff, desc, formula_str))

            # Prerequisites
            for prereq in node.get("dependencies", []):
                cursor.execute("""
                    INSERT INTO prerequisites (concept_id, prerequisite_concept_id, relationship_type)
                    VALUES (?, ?, 'STRICT_PREREQUISITE')
                    ON CONFLICT(concept_id, prerequisite_concept_id) DO NOTHING;
                """, (cid, prereq))

        conn.commit()
        print(f"Seeded {len(circuits_data)} concept nodes.")

    # ── SEEDING MICRO SKILLS ──────────────────────────────────────────────────
    micro_skills_data = [
        ("charge_physics", "EC_01", "Charge Behavior & Atomic Physics", "Understanding electrons, protons, and charge transfer."),
        ("charge_arithmetic", "EC_01", "Charge Arithmetic", "Calculating net charge and quantization Q = ne."),
        ("resistance_relation", "EC_05", "Resistance & Current Inversion", "Understanding inversely proportional relationship I = V/R."),
        ("equation_application", "EC_05", "Ohm's Law Equation Application", "Manipulating and solving V = IR, I = V/R, R = V/I."),
        ("linearity_understanding", "EC_05", "Linearity & Ohmic Conductors", "Understanding constant resistance under constant temperature."),
        ("geometric_resistance", "EC_06", "Geometric Factor Dependencies", "Understanding R = rho * L / A with volume conservation."),
        ("circuit_topology", "EC_07", "Circuit Topology Analysis", "Distinguishing series node loops vs parallel branch dividers."),
        ("problem_solving_rigor", "EC_05", "Unit Rigor & Conversion", "Proper conversion of mA, kOhm, and standard SI units.")
    ]

    for sid, cid, sname, sdesc in micro_skills_data:
        cursor.execute("""
            INSERT INTO micro_skills (skill_id, concept_id, name, description)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(skill_id) DO UPDATE SET
                concept_id = excluded.concept_id,
                name = excluded.name,
                description = excluded.description;
        """, (sid, cid, sname, sdesc))

    # ── SEEDING MISCONCEPTION CATALOG ─────────────────────────────────────────
    misconceptions_seed = [
        ("inverse_relation_error", "EC_05", "Inverse Relation Inversion", 
         "Believing that increasing resistance increases current.",
         json.dumps([r"resistance\s+(increase|increases|higher).*current\s+(increase|increases|higher|more)", r"more resistance means more current"]),
         "resistance_relation", -0.25),
        
        ("current_consumed_misconception", "EC_06", "Current Consumed in Series",
         "Believing that electric current is consumed by bulbs or resistors as it moves along a circuit loop.",
         json.dumps([r"current\s+is\s+(used up|consumed|lost|decreases after)", r"first bulb gets more current"]),
         "circuit_topology", -0.25),
        
        ("formula_confusion", "EC_05", "Ohm's Law Formula Inversion",
         "Incorrect algebraic arrangement such as R = I / V or I = V * R.",
         json.dumps([r"R\s*=\s*I\s*/\s*V", r"I\s*=\s*V\s*\*\s*R"]),
         "equation_application", -0.20),
        
        ("parallel_circuit_confusion", "EC_07", "Parallel Resistance Addition",
         "Adding resistor values directly in parallel instead of reciprocal sum.",
         json.dumps([r"parallel.*add.*together", r"total resistance.*sum.*parallel"]),
         "circuit_topology", -0.25),
         
        ("protons_move_misconception", "EC_01", "Protons Flow in Conductor",
         "Believing positive atomic nuclei or protons flow through the metallic lattice.",
         json.dumps([r"protons\s+(move|flow|travel)", r"positive charge moves"]),
         "charge_physics", -0.30)
    ]

    for mid, cid, mname, mdesc, patterns, ms_id, impact in misconceptions_seed:
        cursor.execute("""
            INSERT INTO misconception_catalog (misconception_id, concept_id, name, description, regex_patterns, impact_skill_id, impact_delta)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(misconception_id) DO UPDATE SET
                regex_patterns = excluded.regex_patterns,
                impact_skill_id = excluded.impact_skill_id,
                impact_delta = excluded.impact_delta;
        """, (mid, cid, mname, mdesc, patterns, ms_id, impact))

    # ── SEEDING CONFIGURABLE EVIDENCE CONFIDENCE RUBRIC (v1.0.0) ──────────────
    rubric_entries = [
        ("rubric_mcq_quick", "mcq_assessment", "GUESS_SUSPECTED", 0.35, 1.0, "1.0.0", "Fast MCQ answer (<3s) indicates probable guessing"),
        ("rubric_mcq_standard", "mcq_assessment", "CONCEPTUAL_SUCCESS", 0.85, 1.0, "1.0.0", "Deliberate unassisted correct MCQ answer"),
        ("rubric_mcq_hinted", "mcq_assessment", "HINT_ASSISTED_SUCCESS", 0.50, 1.0, "1.0.0", "Correct answer after viewing one or more hints"),
        ("rubric_mcq_misconception", "mcq_assessment", "SYSTEMATIC_MISCONCEPTION", 0.88, 1.0, "1.0.0", "Wrong answer matching catalog regex pattern"),
        ("rubric_sim_success", "simulation_action", "SIMULATION_TARGET_REACHED", 0.95, 1.0, "1.0.0", "Circuit MNA solver validates current within tolerance"),
        ("rubric_sim_short", "simulation_action", "SIMULATION_SHORT_CIRCUIT", 0.99, 1.0, "1.0.0", "Direct short circuit across EMF source"),
        ("rubric_socratic_text", "socratic_dialogue", "CONCEPTUAL_SUCCESS", 0.75, 1.0, "1.0.0", "Free-text Socratic explanation with keyword grounding"),
        ("rubric_hw_gpio", "hardware_gpio_event", "HARDWARE_CONTINUITY_VERIFIED", 0.95, 1.0, "1.0.0", "Physical hardware continuity verified on GPIO pins")
    ]

    for rid, src, sig, conf, wt, ver, desc in rubric_entries:
        cursor.execute("""
            INSERT INTO evidence_confidence_rubric (rubric_id, source, signal_type, base_confidence, weight, version, description, is_active)
            VALUES (?, ?, ?, ?, ?, ?, ?, 1)
            ON CONFLICT(rubric_id) DO UPDATE SET
                base_confidence = excluded.base_confidence,
                weight = excluded.weight,
                version = excluded.version;
        """, (rid, src, sig, conf, wt, ver, desc))

    # ── SEEDING SIMULATION TASKS ──────────────────────────────────────────────
    sim_tasks_seed = [
        ("SIM_EC_05_01", "EC_05", "Ohm's Law Verification",
         "Build a circuit with a 10V Battery and a 5 Ohm Resistor to achieve exactly 2.0A of current.",
         2.0, 0.05,
         json.dumps([
             {"id": "B1", "type": "Battery", "value": 10.0, "unit": "V"},
             {"id": "R1", "type": "Resistor", "value": 5.0, "unit": "Ohm"},
             {"id": "R2", "type": "Resistor", "value": 10.0, "unit": "Ohm"},
             {"id": "W1", "type": "Wire", "value": 0.0, "unit": ""}
         ]),
         "Recall Ohm's Law: I = V / R."),
         
        ("SIM_EC_07_01", "EC_07", "Parallel Circuit Division",
         "Connect a 12V battery to two parallel branches with 6 Ohm resistors. Achieve a total circuit current of 4.0A.",
         4.0, 0.05,
         json.dumps([
             {"id": "B1", "type": "Battery", "value": 12.0, "unit": "V"},
             {"id": "R1", "type": "Resistor", "value": 6.0, "unit": "Ohm"},
             {"id": "R2", "type": "Resistor", "value": 6.0, "unit": "Ohm"},
             {"id": "R3", "type": "Resistor", "value": 12.0, "unit": "Ohm"}
         ]),
         "For parallel resistors: 1/R_eq = 1/R1 + 1/R2.")
    ]

    for tid, cid, title, desc, tval, tol, comps, hint in sim_tasks_seed:
        cursor.execute("""
            INSERT INTO simulation_tasks (task_id, concept_id, title, description, target_value, tolerance, available_components_json, hint)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(task_id) DO UPDATE SET
                title = excluded.title,
                target_value = excluded.target_value,
                available_components_json = excluded.available_components_json;
        """, (tid, cid, title, desc, tval, tol, comps, hint))

    conn.commit()
    conn.close()
    print("Canonical database initialization complete.")

if __name__ == "__main__":
    init_db()
