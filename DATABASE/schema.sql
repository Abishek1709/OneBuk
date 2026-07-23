-- =====================================================
-- ADAPTIVE ELECTRIC CIRCUITS ENGINE - DATABASE SCHEMA
-- Version 2 (Phase 1 - Core Brain)
-- =====================================================

PRAGMA foreign_keys = ON;

-- =====================================================
-- 1️⃣ STUDENTS TABLE
-- =====================================================

CREATE TABLE IF NOT EXISTS students (
    student_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    age INTEGER,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);


-- =====================================================
-- 2️⃣ NODES TABLE (STATIC KNOWLEDGE STRUCTURE)
-- =====================================================

CREATE TABLE IF NOT EXISTS nodes (
    node_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    difficulty INTEGER,
    dependency_threshold INTEGER DEFAULT 70
);


-- =====================================================
-- 3️⃣ NODE DEPENDENCIES TABLE
-- (Instead of storing JSON dependencies, we normalize it)
-- =====================================================

CREATE TABLE IF NOT EXISTS node_dependencies (
    node_id TEXT,
    depends_on_node_id TEXT,

    PRIMARY KEY (node_id, depends_on_node_id),

    FOREIGN KEY (node_id) REFERENCES nodes(node_id) ON DELETE CASCADE,
    FOREIGN KEY (depends_on_node_id) REFERENCES nodes(node_id) ON DELETE CASCADE
);


-- =====================================================
-- 4️⃣ STUDENT NODE STATE TABLE (CORE INTELLIGENCE TABLE)
-- =====================================================

CREATE TABLE IF NOT EXISTS student_node_state (
    student_id INTEGER,
    node_id TEXT,

    mastery_score INTEGER DEFAULT 0 CHECK (mastery_score BETWEEN 0 AND 100),
    confidence_score INTEGER DEFAULT 0 CHECK (confidence_score BETWEEN 0 AND 100),

    definition_mastery INTEGER DEFAULT 0 CHECK (definition_mastery BETWEEN 0 AND 100),
    conceptual_mastery INTEGER DEFAULT 0 CHECK (conceptual_mastery BETWEEN 0 AND 100),
    numerical_mastery INTEGER DEFAULT 0 CHECK (numerical_mastery BETWEEN 0 AND 100),
    application_mastery INTEGER DEFAULT 0 CHECK (application_mastery BETWEEN 0 AND 100),
    experimental_mastery INTEGER DEFAULT 0 CHECK (experimental_mastery BETWEEN 0 AND 100),

    attempt_count INTEGER DEFAULT 0,
    mistake_streak INTEGER DEFAULT 0,

    status TEXT DEFAULT 'LOCKED' CHECK (status IN ('LOCKED', 'ACTIVE', 'MASTERED')),

    reinforcement_mode BOOLEAN DEFAULT 0,

    last_attempt_timestamp DATETIME,
    last_revision_timestamp DATETIME,

    PRIMARY KEY (student_id, node_id),

    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
    FOREIGN KEY (node_id) REFERENCES nodes(node_id) ON DELETE CASCADE
);


-- =====================================================
-- 5️⃣ MISTAKES TABLE (MISTAKE INTELLIGENCE ENGINE)
-- =====================================================

CREATE TABLE IF NOT EXISTS mistakes (
    mistake_id INTEGER PRIMARY KEY AUTOINCREMENT,

    student_id INTEGER,
    node_id TEXT,

    mistake_type TEXT,
    severity_level INTEGER CHECK (severity_level BETWEEN 1 AND 3),

    cognitive_category TEXT,
    is_repeat BOOLEAN DEFAULT 0,

    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
    FOREIGN KEY (node_id) REFERENCES nodes(node_id) ON DELETE CASCADE
);


-- =====================================================
-- 6️⃣ ATTEMPT HISTORY TABLE (FOR ANALYTICS & GUESS DETECTION)
-- =====================================================

CREATE TABLE IF NOT EXISTS attempt_history (
    attempt_id INTEGER PRIMARY KEY AUTOINCREMENT,

    student_id INTEGER,
    node_id TEXT,

    was_correct BOOLEAN,
    response_time_seconds INTEGER,

    mastery_after_attempt INTEGER,
    confidence_after_attempt INTEGER,

    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
    FOREIGN KEY (node_id) REFERENCES nodes(node_id) ON DELETE CASCADE
);


-- =====================================================
-- INDEXES FOR PERFORMANCE
-- =====================================================

CREATE INDEX IF NOT EXISTS idx_student_node
ON student_node_state (student_id, node_id);

CREATE INDEX IF NOT EXISTS idx_mistake_lookup
ON mistakes (student_id, node_id);

CREATE INDEX IF NOT EXISTS idx_attempt_lookup
ON attempt_history (student_id, node_id);
