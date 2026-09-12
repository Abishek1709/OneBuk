# ONEBUK / IAECLS — Unified Canonical Database Schema (Phase 0.5)
**Document Version:** 1.0.0  
**Target File:** `DATABASE/onebuk.db`  
**Engine:** SQLite 3 with WAL Mode  
**Foreign Keys:** Strictly Enforced (`PRAGMA foreign_keys = ON;`)  

---

## 1. Schema DDL Definition

```sql
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;

-- 1. STUDENTS
CREATE TABLE IF NOT EXISTS students (
    student_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    grade_level TEXT DEFAULT 'K-12',
    active_session_id TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 2. CONCEPTS (Canonical Knowledge Nodes)
CREATE TABLE IF NOT EXISTS concepts (
    concept_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    domain TEXT DEFAULT 'Physics',
    difficulty REAL DEFAULT 0.5,
    dependency_threshold REAL DEFAULT 70.0,
    description TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 3. PREREQUISITES (Knowledge Graph DAG Edges)
CREATE TABLE IF NOT EXISTS prerequisites (
    concept_id TEXT NOT NULL,
    prerequisite_concept_id TEXT NOT NULL,
    relationship_type TEXT DEFAULT 'STRICT_PREREQUISITE', -- 'STRICT', 'ANALOGY', 'REINFORCEMENT'
    weight REAL DEFAULT 1.0,
    PRIMARY KEY (concept_id, prerequisite_concept_id),
    FOREIGN KEY (concept_id) REFERENCES concepts(concept_id) ON DELETE CASCADE,
    FOREIGN KEY (prerequisite_concept_id) REFERENCES concepts(concept_id) ON DELETE CASCADE
);

-- 4. MICRO SKILLS
CREATE TABLE IF NOT EXISTS micro_skills (
    skill_id TEXT PRIMARY KEY,
    concept_id TEXT NOT NULL,
    name TEXT NOT NULL,
    description TEXT,
    FOREIGN KEY (concept_id) REFERENCES concepts(concept_id) ON DELETE CASCADE
);

-- 5. STUDENT CONCEPT STATE (Authoritative Cognitive Twin)
CREATE TABLE IF NOT EXISTS student_concept_state (
    student_id INTEGER NOT NULL,
    concept_id TEXT NOT NULL,
    
    -- BKT & Retention
    p_learned REAL DEFAULT 0.20 CHECK (p_learned BETWEEN 0.01 AND 0.99),
    memory_stability REAL DEFAULT 0.50 CHECK (memory_stability BETWEEN 0.10 AND 1.00),
    mastery_score REAL DEFAULT 10.0 CHECK (mastery_score BETWEEN 0.0 AND 100.0),
    p_guess REAL DEFAULT 0.20,
    p_slip REAL DEFAULT 0.10,
    p_transition REAL DEFAULT 0.15,
    decay_lambda REAL DEFAULT 0.05,
    
    -- Multi-Dimensional Sub-Scores
    definition_mastery REAL DEFAULT 0.0,
    conceptual_mastery REAL DEFAULT 0.0,
    numerical_mastery REAL DEFAULT 0.0,
    application_mastery REAL DEFAULT 0.0,
    experimental_mastery REAL DEFAULT 0.0,
    
    -- History & Status
    attempt_count INTEGER DEFAULT 0,
    mistake_streak INTEGER DEFAULT 0,
    status TEXT DEFAULT 'LOCKED' CHECK (status IN ('LOCKED', 'UNLOCKED', 'IN_PROGRESS', 'MASTERED', 'AT_RISK')),
    last_interaction DATETIME,
    
    PRIMARY KEY (student_id, concept_id),
    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
    FOREIGN KEY (concept_id) REFERENCES concepts(concept_id) ON DELETE CASCADE
);

-- 6. STUDENT MICRO SKILL STATE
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

-- 7. LEARNING INTERACTIONS (Raw Stream)
CREATE TABLE IF NOT EXISTS learning_interactions (
    interaction_id TEXT PRIMARY KEY,
    student_id INTEGER NOT NULL,
    session_id TEXT NOT NULL,
    concept_id TEXT NOT NULL,
    interaction_type TEXT NOT NULL, -- 'MCQ', 'SIMULATION', 'SOCRATIC', 'HARDWARE'
    raw_payload TEXT NOT NULL, -- Full JSON of user input & prompt
    response_time_seconds REAL,
    hints_requested INTEGER DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
    FOREIGN KEY (concept_id) REFERENCES concepts(concept_id) ON DELETE CASCADE
);

-- 8. LEARNING EVIDENCE (First-Class Cognitive Evidence)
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

-- 9. MISCONCEPTION CATALOG
CREATE TABLE IF NOT EXISTS misconception_catalog (
    misconception_id TEXT PRIMARY KEY,
    concept_id TEXT NOT NULL,
    name TEXT NOT NULL,
    description TEXT,
    regex_patterns TEXT NOT NULL, -- JSON array of regex strings
    impact_skill_id TEXT,
    impact_delta REAL DEFAULT -0.20,
    FOREIGN KEY (concept_id) REFERENCES concepts(concept_id) ON DELETE CASCADE
);

-- 10. STUDENT ACTIVE MISCONCEPTIONS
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

-- 11. GOVERNOR DECISIONS (Auditable Decision Log)
CREATE TABLE IF NOT EXISTS governor_decisions (
    decision_id TEXT PRIMARY KEY,
    student_id INTEGER NOT NULL,
    session_id TEXT NOT NULL,
    concept_id TEXT NOT NULL,
    decision_type TEXT NOT NULL, -- 'JUMP_BACK', 'PROCEED', 'HINT', 'SIMULATION', 'CHALLENGE'
    target_concept_id TEXT,
    rationale_json TEXT NOT NULL,
    confidence REAL NOT NULL,
    executed_action TEXT NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE
);

-- 12. SIMULATION TASKS & ATTEMPTS
CREATE TABLE IF NOT EXISTS simulation_tasks (
    task_id TEXT PRIMARY KEY,
    concept_id TEXT NOT NULL,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    target_value REAL NOT NULL,
    tolerance REAL DEFAULT 0.05,
    schema_json TEXT NOT NULL,
    FOREIGN KEY (concept_id) REFERENCES concepts(concept_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS simulation_attempts (
    attempt_id TEXT PRIMARY KEY,
    student_id INTEGER NOT NULL,
    task_id TEXT NOT NULL,
    is_success BOOLEAN NOT NULL,
    components_placed TEXT NOT NULL, -- JSON
    computed_current REAL,
    computed_resistance REAL,
    error_tag TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
    FOREIGN KEY (task_id) REFERENCES simulation_tasks(task_id) ON DELETE CASCADE
);

-- 13. IMPROVEMENT PROPOSALS (Controlled Self-Improvement)
CREATE TABLE IF NOT EXISTS improvement_proposals (
    proposal_id TEXT PRIMARY KEY,
    proposing_agent TEXT NOT NULL,
    proposal_type TEXT NOT NULL, -- 'PROMPT_TEMPLATE', 'MISCONCEPTION_RULE', 'THRESHOLD_CALIBRATION'
    proposal_payload TEXT NOT NULL, -- JSON
    evaluation_score REAL,
    status TEXT DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'EVALUATING', 'APPROVED', 'REJECTED')),
    human_approved BOOLEAN DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- INDEXES FOR SUB-MILLISECOND LOOKUPS
CREATE INDEX IF NOT EXISTS idx_concept_state_lookup ON student_concept_state(student_id, concept_id);
CREATE INDEX IF NOT EXISTS idx_evidence_student ON learning_evidence(student_id, concept_id);
CREATE INDEX IF NOT EXISTS idx_prereq_lookup ON prerequisites(concept_id);
CREATE INDEX IF NOT EXISTS idx_decisions_student ON governor_decisions(student_id, session_id);
```
