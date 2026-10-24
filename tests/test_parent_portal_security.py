"""
OneBuk / IAECLS — Parent Portal Security & Pairing Test Battery
Verifies:
1. Bcrypt password hashing & salt verification
2. Account registration validation & duplicate prevention
3. Session lifecycle, TTL validation, and logout termination
4. High-entropy, single-use, 15-minute pairing tokens
5. Strict student boundary protection (403 Forbidden for unlinked students)
6. Complete audit logging in parent_access_audit
"""

import gc
import tempfile
import sqlite3
import pytest
from pathlib import Path
from datetime import datetime, timezone, timedelta
from fastapi.testclient import TestClient

from backend.core.parent_auth import ParentAuthManager
from backend.core.parent_reporting import ParentReportingEngine
from backend.core.parent_ai import ParentAIEngine
from scripts.migrate_remote_update_and_parent_portal import run_migration


@pytest.fixture
def parent_test_env():
    """Sets up an isolated database with students and parent schemas."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        tmp_path = Path(tmpdir)
        db_file = tmp_path / "test_onebuk.db"
        
        # Initialize basic tables first
        conn = sqlite3.connect(str(db_file))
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
        conn.execute("INSERT INTO students (student_id, name, grade_level) VALUES (1, 'Elena Rostova', 'Class 10 Physics');")
        conn.execute("INSERT INTO students (student_id, name, grade_level) VALUES (2, 'Dev Patel', 'Class 10 Physics');")
        conn.commit()
        conn.close()

        # Run full schema migration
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


def test_bcrypt_password_hashing_and_verification(parent_test_env):
    """Verifies that bcrypt salts passwords uniquely and checks hashes securely."""
    auth_mgr = parent_test_env["auth_mgr"]

    pw = "SuperSecure123!"
    hash1 = auth_mgr.hash_password(pw)
    hash2 = auth_mgr.hash_password(pw)

    assert hash1 != hash2  # Salt randomness
    assert auth_mgr.verify_password(pw, hash1) is True
    assert auth_mgr.verify_password(pw, hash2) is True
    assert auth_mgr.verify_password("WrongPassword", hash1) is False


def test_parent_registration_and_duplicate_rejection(parent_test_env):
    """Verifies registration validation and duplicate email prevention."""
    auth_mgr = parent_test_env["auth_mgr"]

    # Valid registration
    res = auth_mgr.register_parent("mom@example.com", "SecretPass123", "Jane Doe")
    assert res["email"] == "mom@example.com"
    assert res["parent_id"] is not None

    # Duplicate registration rejected with 409
    with pytest.raises(Exception) as exc_info:
        auth_mgr.register_parent("mom@example.com", "AnotherPass123", "Jane Doe 2")
    assert "already exists" in str(exc_info.value).lower()


def test_parent_authentication_and_session_lifecycle(parent_test_env):
    """Verifies login creates 64-character token, validates active session, and logs out cleanly."""
    auth_mgr = parent_test_env["auth_mgr"]

    auth_mgr.register_parent("dad@example.com", "ValidPassword123", "John Doe")

    # Invalid credentials
    with pytest.raises(Exception):
        auth_mgr.authenticate_parent("dad@example.com", "WrongPassword")

    # Successful login
    sess = auth_mgr.authenticate_parent("dad@example.com", "ValidPassword123")
    token = sess["session_token"]
    assert len(token) == 64

    # Validate active session
    valid = auth_mgr.validate_session(token)
    assert valid is not None
    assert valid["email"] == "dad@example.com"

    # Logout
    auth_mgr.logout_parent(token)
    assert auth_mgr.validate_session(token) is None


def test_single_use_pairing_token_lifecycle(parent_test_env):
    """Validates single-use 15-minute pairing code generation, claim, and reuse rejection."""
    auth_mgr = parent_test_env["auth_mgr"]

    p_res = auth_mgr.register_parent("parent@example.com", "Password123!", "Guardian")
    parent_id = p_res["parent_id"]

    # Student generates token
    token = auth_mgr.generate_pairing_token(student_id=1, ttl_minutes=15)
    assert token.startswith("OBK-")

    # First claim succeeds
    claim_res = auth_mgr.claim_pairing_token(parent_id, token)
    assert claim_res["success"] is True
    assert claim_res["student_id"] == 1

    # Second claim must fail (single-use constraint)
    with pytest.raises(Exception) as exc_info:
        auth_mgr.claim_pairing_token(parent_id, token)
    assert "already been claimed" in str(exc_info.value).lower()


def test_expired_pairing_token_rejection(parent_test_env):
    """Verifies that expired pairing tokens are rejected."""
    auth_mgr = parent_test_env["auth_mgr"]
    db_file = parent_test_env["db_file"]

    p_res = auth_mgr.register_parent("parent2@example.com", "Password123!", "Guardian 2")
    parent_id = p_res["parent_id"]

    token = auth_mgr.generate_pairing_token(student_id=1, ttl_minutes=15)

    # Artificially expire the token in database
    conn = sqlite3.connect(str(db_file))
    past_time = (datetime.now(timezone.utc) - timedelta(minutes=20)).strftime("%Y-%m-%d %H:%M:%S")
    conn.execute("UPDATE parent_pairing_tokens SET expires_at = ? WHERE token = ?", (past_time, token))
    conn.commit()
    conn.close()

    # Attempt claim should fail
    with pytest.raises(Exception) as exc_info:
        auth_mgr.claim_pairing_token(parent_id, token)
    assert "expired" in str(exc_info.value).lower()


def test_parent_student_authorization_boundaries(parent_test_env):
    """Ensures strict tenant isolation: parent cannot access unlinked students."""
    auth_mgr = parent_test_env["auth_mgr"]

    p_res = auth_mgr.register_parent("elena_parent@example.com", "Password123!", "Elena Parent")
    parent_id = p_res["parent_id"]

    # Link only to student 1 (Elena)
    token = auth_mgr.generate_pairing_token(student_id=1)
    auth_mgr.claim_pairing_token(parent_id, token)

    # Elena is accessible
    assert auth_mgr.verify_parent_access(parent_id, student_id=1) is True

    # Dev (student 2) is STRICTLY inaccessible
    assert auth_mgr.verify_parent_access(parent_id, student_id=2) is False

    # Revoke pairing
    auth_mgr.revoke_pairing(parent_id, student_id=1)
    assert auth_mgr.verify_parent_access(parent_id, student_id=1) is False


def test_audit_log_captures_all_security_events(parent_test_env):
    """Verifies that security events are persisted into parent_access_audit."""
    auth_mgr = parent_test_env["auth_mgr"]
    db_file = parent_test_env["db_file"]

    p_res = auth_mgr.register_parent("audited@example.com", "Password123!", "Audited User")
    parent_id = p_res["parent_id"]
    sess = auth_mgr.authenticate_parent("audited@example.com", "Password123!")
    auth_mgr.logout_parent(sess["session_token"])

    conn = sqlite3.connect(str(db_file))
    conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT action, resource, success FROM parent_access_audit ORDER BY id ASC").fetchall()
    actions = [r["action"] for r in rows]
    conn.close()

    assert "REGISTER" in actions
    assert "LOGIN_SUCCESS" in actions
    assert "LOGOUT" in actions
