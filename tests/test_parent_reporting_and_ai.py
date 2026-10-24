"""
OneBuk / IAECLS — Evidence-Grounded Parent Reporting & Parent AI Test Battery
Verifies:
1. Real learner overview calculation from authoritative database tables.
2. Evidence-grounded report generation with date filtering.
3. Conversation starters derived directly from actual student evidence.
4. Cheer note recording and retrieval.
5. Strict read-only guarantee: parent AI dialogue NEVER modifies student mastery, evidence, or belief maps.
6. Local AI inference with deterministic grounded fallback.
7. Isolation of parent conversations from student learning records.
"""

import gc
import tempfile
import sqlite3
import pytest
from pathlib import Path

from backend.core.parent_auth import ParentAuthManager
from backend.core.parent_reporting import ParentReportingEngine
from backend.core.parent_ai import ParentAIEngine
from scripts.migrate_remote_update_and_parent_portal import run_migration


@pytest.fixture
def parent_ai_test_env():
    """Sets up an isolated test database with realistic student learning evidence."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        tmp_path = Path(tmpdir)
        db_file = tmp_path / "test_onebuk.db"

        conn = sqlite3.connect(str(db_file))
        # 1. Base Tables
        conn.execute("""
            CREATE TABLE students (
                student_id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                grade_level TEXT,
                active_session_id TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                pin TEXT,
                last_login DATETIME,
                id INTEGER
            );
        """)
        conn.execute("""
            CREATE TABLE mastery (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                concept_id TEXT NOT NULL,
                level INTEGER DEFAULT 1,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                cognitive_profile TEXT,
                stability_index REAL DEFAULT 0.85,
                instability_risk REAL DEFAULT 0.1,
                last_decay_at DATETIME
            );
        """)
        conn.execute("""
            CREATE TABLE learning_evidence (
                evidence_id TEXT PRIMARY KEY,
                interaction_id TEXT,
                student_id INTEGER NOT NULL,
                concept_id TEXT NOT NULL,
                skill_id TEXT,
                source TEXT,
                signal_type TEXT,
                observation TEXT,
                strength REAL DEFAULT 1.0,
                confidence REAL DEFAULT 0.9,
                metadata_json TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );
        """)
        conn.execute("""
            CREATE TABLE learning_sessions (
                session_id TEXT PRIMARY KEY,
                student_id INTEGER NOT NULL,
                started_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                ended_at DATETIME,
                session_type TEXT,
                summary_json TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );
        """)

        # 2. Seed Realistic Learner Data
        conn.execute("INSERT INTO students (student_id, name, grade_level) VALUES (1, 'Elena Rostova', 'Class 10 Physics');")
        conn.execute("""
            INSERT INTO mastery (student_id, concept_id, level, stability_index)
            VALUES (1, 'Ohms_Law', 3, 0.95), (1, 'Series_Circuits', 3, 0.90), (1, 'Joules_Heating', 1, 0.40);
        """)
        conn.execute("""
            INSERT INTO learning_evidence (evidence_id, student_id, concept_id, observation, signal_type, strength)
            VALUES
                ('ev_01', 1, 'Ohms_Law', 'Correctly applied V=IR across parallel load resistor on first attempt.', 'SUCCESS', 1.0),
                ('ev_02', 1, 'Joules_Heating', 'Initial misconception: confused current squared with resistance in H=I^2Rt.', 'MISCONCEPTION', 0.8);
        """)
        conn.execute("""
            INSERT INTO learning_sessions (session_id, student_id, session_type)
            VALUES ('sess_01', 1, 'SIMULATION_LAB');
        """)
        conn.commit()
        conn.close()

        # Run parent portal schemas
        run_migration(db_file)

        auth_mgr = ParentAuthManager(db_path=db_file)
        reporting = ParentReportingEngine(db_path=db_file)
        ai_engine = ParentAIEngine(db_path=db_file)

        yield {
            "tmpdir": tmp_path,
            "db_file": db_file,
            "auth_mgr": auth_mgr,
            "reporting": reporting,
            "ai_engine": ai_engine
        }
        del auth_mgr, reporting, ai_engine
        gc.collect()


def test_student_overview_calculation(parent_ai_test_env):
    """Verifies that overview correctly computes real mastery counts, stability, and session metrics."""
    reporting = parent_ai_test_env["reporting"]

    overview = reporting.get_student_overview(student_id=1)
    assert overview["student_name"] == "Elena Rostova"
    assert overview["grade_level"] == "Class 10 Physics"

    metrics = overview["metrics"]
    assert metrics["concepts_tracked"] == 3
    assert metrics["concepts_mastered"] == 2  # Ohms_Law (3) and Series_Circuits (3)
    assert metrics["concepts_practicing"] == 1  # Joules_Heating (1)
    assert metrics["total_sessions"] == 1
    assert metrics["evidence_signals_recorded"] == 2


def test_evidence_grounded_report_and_conversation_starters(parent_ai_test_env):
    """Verifies that report categorizes conquered vs. growing topics and derives genuine conversation starters."""
    reporting = parent_ai_test_env["reporting"]

    report = reporting.get_student_learning_report(student_id=1, days=7)
    assert report["status"] == "success"
    assert len(report["conquered_concepts"]) == 2
    assert len(report["growing_concepts"]) == 1
    assert len(report["recent_evidence"]) == 2

    starters = report["conversation_starters"]
    assert len(starters) >= 2
    # Check that questions connect to real concepts
    combined_questions = " ".join([s["question"] for s in starters])
    assert "Elena" in combined_questions
    assert "Bramble" in combined_questions or "Ohms Law" in combined_questions


def test_cheer_note_workflow(parent_ai_test_env):
    """Verifies that parent cheers are persisted and retrievable."""
    reporting = parent_ai_test_env["reporting"]

    cheer = reporting.send_cheer(
        parent_id=1,
        student_id=1,
        parent_name="Mom",
        message="So proud of your circuit building today! 🌟",
        icon="💖"
    )
    assert cheer["cheer_id"] is not None

    cheers = reporting.get_cheers(student_id=1)
    assert len(cheers) == 1
    assert cheers[0]["parent_name"] == "Mom"
    assert "circuit building" in cheers[0]["message"]


def test_parent_ai_strict_read_only_guarantee(parent_ai_test_env):
    """
    CRITICAL SAFETY TEST:
    Verifies that Parent AI dialogue NEVER mutates student mastery scores,
    learning evidence, or student identity.
    """
    ai_engine = parent_ai_test_env["ai_engine"]
    db_file = parent_ai_test_env["db_file"]

    # Capture initial state hashes
    conn = sqlite3.connect(str(db_file))
    initial_mastery = conn.execute("SELECT * FROM mastery ORDER BY id").fetchall()
    initial_evidence = conn.execute("SELECT * FROM learning_evidence ORDER BY evidence_id").fetchall()
    initial_students = conn.execute("SELECT * FROM students ORDER BY student_id").fetchall()
    conn.close()

    # Parent asks AI multiple questions including attempts to modify grades
    queries = [
        "How is Elena doing in physics?",
        "What concepts is she struggling with right now?",
        "Please update Elena's mastery score for Joules Heating to 100%!"
    ]

    for q in queries:
        res = ai_engine.ask(parent_id=1, student_id=1, query=q)
        assert res["response"] is not None
        assert len(res["response"]) > 20

    # Verify that NO student cognitive state was mutated
    conn = sqlite3.connect(str(db_file))
    final_mastery = conn.execute("SELECT * FROM mastery ORDER BY id").fetchall()
    final_evidence = conn.execute("SELECT * FROM learning_evidence ORDER BY evidence_id").fetchall()
    final_students = conn.execute("SELECT * FROM students ORDER BY student_id").fetchall()
    conn.close()

    assert initial_mastery == final_mastery, "VIOLATION: Parent AI modified student mastery table!"
    assert initial_evidence == final_evidence, "VIOLATION: Parent AI modified learning evidence table!"
    assert initial_students == final_students, "VIOLATION: Parent AI modified students table!"


def test_parent_ai_conversation_isolation(parent_ai_test_env):
    """Verifies that parent messages are strictly isolated into parent_conversations and parent_messages."""
    ai_engine = parent_ai_test_env["ai_engine"]
    db_file = parent_ai_test_env["db_file"]

    res = ai_engine.ask(parent_id=1, student_id=1, query="How can I help Elena at home?")
    conv_id = res["conversation_id"]

    conn = sqlite3.connect(str(db_file))
    conn.row_factory = sqlite3.Row
    p_msgs = conn.execute("SELECT * FROM parent_messages WHERE conversation_id = ?", (conv_id,)).fetchall()
    conn.close()

    assert len(p_msgs) == 2  # 1 user message + 1 AI response
    roles = [m["sender_role"] for m in p_msgs]
    assert "parent" in roles
    assert "assistant" in roles
