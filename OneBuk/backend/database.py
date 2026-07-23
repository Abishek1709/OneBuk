import aiosqlite
import asyncio
import json
from pathlib import Path
from config import settings

DB_PATH = settings.DATABASE_PATH

async def get_db():
    """Dependency: yields an aiosqlite connection."""
    db = await aiosqlite.connect(settings.DATABASE_PATH)
    db.row_factory = aiosqlite.Row
    # Enable WAL mode for concurrency
    await db.execute("PRAGMA journal_mode=WAL")
    await db.execute("PRAGMA synchronous=NORMAL")
    await db.execute("PRAGMA foreign_keys=ON")
    try:
        yield db
    finally:
        await db.close()

async def init_db():
    """Create all tables if they don't exist."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("PRAGMA journal_mode=WAL")
        await db.execute("PRAGMA foreign_keys=ON")

        # Students
        await db.execute("""
            CREATE TABLE IF NOT EXISTS students (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT NOT NULL,
                pin         TEXT NOT NULL,         -- bcrypt hash
                created_at  TEXT DEFAULT (datetime('now')),
                last_login  TEXT
            )
        """)

        # Misconception beliefs per student
        await db.execute("""
            CREATE TABLE IF NOT EXISTS belief_map (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id      INTEGER NOT NULL REFERENCES students(id),
                misconception_id TEXT NOT NULL,
                belief_strength REAL DEFAULT 1.0,   -- 0.0=corrected, 1.0=held
                diagnosed_at    TEXT DEFAULT (datetime('now')),
                corrected_at    TEXT,
                UNIQUE(student_id, misconception_id)
            )
        """)

        # Concept mastery per student
        await db.execute("""
            CREATE TABLE IF NOT EXISTS mastery (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id  INTEGER NOT NULL REFERENCES students(id),
                concept_id  TEXT NOT NULL,
                level       REAL DEFAULT 0.0,       -- 0.0 to 1.0
                updated_at  TEXT DEFAULT (datetime('now')),
                UNIQUE(student_id, concept_id)
            )
        """)

        # Sessions — updated to store the Learner Narrative (MASTER version)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id      INTEGER NOT NULL REFERENCES students(id),
                concept_id      TEXT NOT NULL,
                agent           TEXT DEFAULT 'socratic',
                started_at      TEXT DEFAULT (datetime('now')),
                ended_at        TEXT,
                turns           INTEGER DEFAULT 0,
                
                -- Learner Narrative logic
                narrative       TEXT DEFAULT '',        -- prose description of student understanding
                readiness       REAL DEFAULT 0.0,       -- score 0-1
                misconceptions  TEXT DEFAULT '[]',      -- JSON list of active misconceptions
                current_mood    TEXT DEFAULT '',
                learner_dna     TEXT DEFAULT '{}'
            )
        """)

        # F05 Challenge Arena: Ghosts
        await db.execute("""
            CREATE TABLE IF NOT EXISTS arena_ghosts (
                id             INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id     INTEGER,
                concept_id     TEXT,
                score          INTEGER,
                time_taken     INTEGER,
                performance_data TEXT,
                created_at     TEXT DEFAULT (datetime('now')),
                FOREIGN KEY(student_id) REFERENCES students(id)
            )
        """)

        # F05 Challenge Arena: Stats
        await db.execute("""
            CREATE TABLE IF NOT EXISTS arena_stats (
                student_id     INTEGER PRIMARY KEY,
                total_points   INTEGER DEFAULT 0,
                wins           INTEGER DEFAULT 0,
                losses         INTEGER DEFAULT 0,
                last_played    TEXT DEFAULT (datetime('now')),
                FOREIGN KEY(student_id) REFERENCES students(id)
            )
        """)

        # Individual chat messages
        await db.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id  INTEGER NOT NULL REFERENCES sessions(id),
                role        TEXT NOT NULL,           -- 'user' or 'assistant'
                content     TEXT NOT NULL,
                created_at  TEXT DEFAULT (datetime('now'))
            )
        """)

        # Challenge attempts
        await db.execute("""
            CREATE TABLE IF NOT EXISTS challenge_attempts (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id      INTEGER NOT NULL REFERENCES students(id),
                challenge_id    TEXT NOT NULL,
                concept_id      TEXT NOT NULL,
                answer_given    TEXT,
                is_correct      INTEGER DEFAULT 0,
                score           REAL DEFAULT 0.0,
                attempted_at    TEXT DEFAULT (datetime('now'))
            )
        """)

        # Diagnostic runs
        await db.execute("""
            CREATE TABLE IF NOT EXISTS diagnostic_runs (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id  INTEGER NOT NULL REFERENCES students(id),
                answers     TEXT NOT NULL,           -- JSON blob
                run_at      TEXT DEFAULT (datetime('now'))
            )
        """)

        # ── PDF Ingestion Tables (PDF_PIPELINE authoritative versions) ─────

        # Uploaded book sources
        await db.execute("""
            CREATE TABLE IF NOT EXISTS book_sources (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                filename        TEXT NOT NULL,
                title           TEXT,
                author          TEXT,
                subject         TEXT DEFAULT 'physics',
                total_pages     INTEGER,
                total_chunks    INTEGER DEFAULT 0,
                total_concepts  INTEGER DEFAULT 0,
                status          TEXT DEFAULT 'pending',
                error_message   TEXT,
                uploaded_at     TEXT DEFAULT (datetime('now')),
                completed_at    TEXT,
                uploaded_by     INTEGER REFERENCES students(id)
            )
        """)

        # Background job queue
        await db.execute("""
            CREATE TABLE IF NOT EXISTS ingest_jobs (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                book_id         INTEGER NOT NULL REFERENCES book_sources(id),
                status          TEXT DEFAULT 'queued',
                current_step    TEXT DEFAULT '',
                progress_pct    REAL DEFAULT 0.0,
                created_at      TEXT DEFAULT (datetime('now')),
                started_at      TEXT,
                completed_at    TEXT,
                error           TEXT
            )
        """)

        # Raw text chunks from PDF
        await db.execute("""
            CREATE TABLE IF NOT EXISTS book_chunks (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                book_id         INTEGER NOT NULL REFERENCES book_sources(id),
                chunk_index     INTEGER NOT NULL,
                chapter_title   TEXT,
                section_title   TEXT,
                page_number     INTEGER,
                content         TEXT NOT NULL,
                content_type    TEXT DEFAULT 'text',
                embedding       BLOB,   
                embedded_at     TEXT,
                UNIQUE(book_id, chunk_index)
            )
        """)

        # Extracted concept nodes (dynamic, from LLM analysis)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS dynamic_nodes (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                book_id         INTEGER NOT NULL REFERENCES book_sources(id),
                concept_id      TEXT NOT NULL,
                label           TEXT NOT NULL,
                topic           TEXT,
                subtopic        TEXT,
                definition      TEXT,
                key_formula     TEXT,
                difficulty      INTEGER DEFAULT 3,
                estimated_minutes INTEGER DEFAULT 30,
                simulation      TEXT,
                color           TEXT DEFAULT '#6B7280',
                source_chunk_id INTEGER REFERENCES book_chunks(id),
                page_number     INTEGER,
                embedding       BLOB,
                UNIQUE(book_id, concept_id)
            )
        """)

        # Extracted edges (prerequisite relationships)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS dynamic_edges (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                book_id     INTEGER NOT NULL REFERENCES book_sources(id),
                from_id     TEXT NOT NULL,
                to_id       TEXT NOT NULL,
                edge_type   TEXT DEFAULT 'prerequisite',
                confidence  REAL DEFAULT 1.0,
                UNIQUE(book_id, from_id, to_id)
            )
        """)

        # Extracted misconceptions
        await db.execute("""
            CREATE TABLE IF NOT EXISTS dynamic_misconceptions (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                book_id         INTEGER NOT NULL REFERENCES book_sources(id),
                misconception_id TEXT NOT NULL,
                statement       TEXT NOT NULL,
                correct_model   TEXT,
                topic           TEXT,
                severity        TEXT DEFAULT 'medium',
                source_chunk_id INTEGER REFERENCES book_chunks(id),
                UNIQUE(book_id, misconception_id)
            )
        """)

        # Extracted practice problems
        await db.execute("""
            CREATE TABLE IF NOT EXISTS dynamic_challenges (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                book_id         INTEGER NOT NULL REFERENCES book_sources(id),
                challenge_id    TEXT NOT NULL,
                concept_id      TEXT,
                question        TEXT NOT NULL,
                answer          TEXT,
                answer_unit     TEXT,
                explanation     TEXT,
                difficulty      INTEGER DEFAULT 3,
                challenge_type  TEXT DEFAULT 'calculation',
                source_chunk_id INTEGER REFERENCES book_chunks(id),
                page_number     INTEGER,
                UNIQUE(book_id, challenge_id)
            )
        """)

        # Exam papers (F09)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS exam_papers (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id      INTEGER REFERENCES students(id),
                book_id         INTEGER REFERENCES book_sources(id),
                paper_type      TEXT, -- 'full_mock', 'chapter_test', 'quick_10'
                total_marks     INTEGER,
                time_limit_min  INTEGER,
                questions       TEXT, -- JSON array of question objects
                created_at      TEXT DEFAULT (datetime('now'))
            )
        """)

        # Exam attempts (F09)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS exam_attempts (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                paper_id        INTEGER REFERENCES exam_papers(id),
                student_id      INTEGER REFERENCES students(id),
                answers         TEXT, -- JSON: [{q_id, answer, time_spent_sec}]
                score           REAL,
                max_score       REAL,
                time_taken_sec  INTEGER,
                analysis        TEXT, -- JSON: topic-wise breakdown
                submitted_at    TEXT DEFAULT (datetime('now'))
            )
        """)

        # --- Migration / Helper ---
        # Ensure pin column exists in students table
        try:
            await db.execute("ALTER TABLE students ADD COLUMN pin TEXT DEFAULT ''")
        except Exception:
            pass # Already exists

        # Ensure narrative columns exist in sessions table
        try:
            await db.execute("ALTER TABLE sessions ADD COLUMN narrative TEXT DEFAULT ''")
            await db.execute("ALTER TABLE sessions ADD COLUMN readiness REAL DEFAULT 0.0")
            await db.execute("ALTER TABLE sessions ADD COLUMN misconceptions TEXT DEFAULT '[]'")
        except Exception:
            pass # Already exist

        try:
            await db.execute("ALTER TABLE sessions ADD COLUMN current_mood TEXT DEFAULT ''")
            await db.execute("ALTER TABLE sessions ADD COLUMN learner_dna TEXT DEFAULT '{}'")
        except Exception:
            pass

        await db.commit()
        
        # Create default test student (PIN: 1234)
        import hashlib
        test_pin_hash = hashlib.sha256("1234".encode()).hexdigest()
        await db.execute("""
            INSERT OR IGNORE INTO students (id, name, pin) 
            VALUES (1, 'Test Student', ?)
        """, (test_pin_hash,))
        await db.commit()
        
        print("Database schema initialised and test student created.")
