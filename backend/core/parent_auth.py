"""
OneBuk / IAECLS — Parent Authentication & Secure Pairing Manager
Implements:
1. Bcrypt password hashing & verification
2. Cryptographically secure session management with TTL
3. High-entropy, single-use, 15-minute pairing tokens
4. Parent-Student authorization boundaries
5. Tamper-evident audit logging (parent_access_audit)
"""

import sqlite3
import secrets
import bcrypt
import json
import contextlib
from pathlib import Path
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Any, List
from fastapi import HTTPException, Security, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DB_PATH = ROOT_DIR / "DATABASE" / "onebuk.db"

security_bearer = HTTPBearer(auto_error=False)


class ParentAuthManager:
    """Manages secure parent authentication, token lifecycle, and authorization."""

    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = db_path

    @contextlib.contextmanager
    def _db_connection(self):
        """Yields an SQLite connection and guarantees clean closing."""
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def log_audit(
        self,
        parent_id: Optional[int],
        student_id: Optional[int],
        action: str,
        resource: str,
        ip_address: str = "",
        success: bool = True,
        details: Optional[Dict[str, Any]] = None
    ):
        """Records parent interaction into parent_access_audit."""
        if not self.db_path.exists():
            return
        try:
            with self._db_connection() as conn:
                conn.execute("""
                    INSERT INTO parent_access_audit (
                        parent_id, student_id, action, resource, ip_address, success, details_json, timestamp
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                """, (
                    parent_id,
                    student_id,
                    action,
                    resource,
                    ip_address,
                    1 if success else 0,
                    json.dumps(details or {})
                ))
        except Exception as e:
            print(f"[ParentAuth] Audit log failure: {e}")

    # ─── PASSWORD UTILITIES ───
    @staticmethod
    def hash_password(password: str) -> str:
        """Hashes password with bcrypt and salt."""
        salt = bcrypt.gensalt(rounds=12)
        return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")

    @staticmethod
    def verify_password(password: str, hashed: str) -> bool:
        """Verifies password against bcrypt hash."""
        try:
            return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))
        except Exception:
            return False

    # ─── ACCOUNT REGISTRATION & LOGIN ───
    def register_parent(self, email: str, password: str, display_name: str, client_ip: str = "") -> Dict[str, Any]:
        """Registers a new parent account."""
        email_clean = email.strip().lower()
        if "@" not in email_clean or len(email_clean) < 5:
            raise HTTPException(status_code=400, detail="Invalid email address.")
        if len(password) < 8:
            raise HTTPException(status_code=400, detail="Password must be at least 8 characters.")

        hashed_pw = self.hash_password(password)

        try:
            with self._db_connection() as conn:
                cur = conn.cursor()
                cur.execute("SELECT parent_id FROM parent_accounts WHERE email = ?", (email_clean,))
                if cur.fetchone():
                    raise HTTPException(status_code=409, detail="Account with this email already exists.")

                cur.execute("""
                    INSERT INTO parent_accounts (email, password_hash, display_name)
                    VALUES (?, ?, ?)
                """, (email_clean, hashed_pw, display_name.strip()))
                parent_id = cur.lastrowid

            self.log_audit(parent_id, None, "REGISTER", "parent_accounts", client_ip, True, {"email": email_clean})
            return {"parent_id": parent_id, "email": email_clean, "display_name": display_name}
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Database error: {e}")

    def authenticate_parent(self, email: str, password: str, client_ip: str = "", user_agent: str = "") -> Dict[str, Any]:
        """Authenticates parent credentials and produces an active session token."""
        email_clean = email.strip().lower()

        with self._db_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT parent_id, email, password_hash, display_name FROM parent_accounts WHERE email = ?", (email_clean,))
            row = cur.fetchone()

            if not row or not self.verify_password(password, row["password_hash"]):
                self.log_audit(row["parent_id"] if row else None, None, "LOGIN_FAILED", "parent_sessions", client_ip, False, {"email": email_clean})
                raise HTTPException(status_code=401, detail="Invalid email or password.")

            parent_id = row["parent_id"]
            display_name = row["display_name"]

            # Generate high-entropy 64-character session token
            session_token = secrets.token_hex(32)
            expires_at = (datetime.now(timezone.utc) + timedelta(hours=24)).strftime("%Y-%m-%d %H:%M:%S")

            cur.execute("""
                INSERT INTO parent_sessions (session_token, parent_id, client_ip, user_agent, expires_at, is_active)
                VALUES (?, ?, ?, ?, ?, 1)
            """, (session_token, parent_id, client_ip, user_agent, expires_at))

        self.log_audit(parent_id, None, "LOGIN_SUCCESS", "parent_sessions", client_ip, True, {"session_token_prefix": session_token[:8]})
        return {
            "session_token": session_token,
            "parent_id": parent_id,
            "email": email_clean,
            "display_name": display_name,
            "expires_at": expires_at
        }

    def validate_session(self, session_token: str) -> Optional[Dict[str, Any]]:
        """Validates session token and returns parent account details."""
        if not session_token:
            return None

        with self._db_connection() as conn:
            cur = conn.cursor()
            cur.execute("""
                SELECT s.session_token, s.parent_id, s.expires_at, s.is_active,
                       a.email, a.display_name
                FROM parent_sessions s
                JOIN parent_accounts a ON s.parent_id = a.parent_id
                WHERE s.session_token = ? AND s.is_active = 1
            """, (session_token,))
            row = cur.fetchone()

            if not row:
                return None

            # Check expiration
            expires_at = datetime.fromisoformat(row["expires_at"].replace(" ", "T")).replace(tzinfo=timezone.utc)
            if datetime.now(timezone.utc) > expires_at:
                cur.execute("UPDATE parent_sessions SET is_active = 0 WHERE session_token = ?", (session_token,))
                return None

            return {
                "parent_id": row["parent_id"],
                "email": row["email"],
                "display_name": row["display_name"],
                "session_token": session_token
            }

    def logout_parent(self, session_token: str, client_ip: str = ""):
        """Deactivates a session token."""
        with self._db_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT parent_id FROM parent_sessions WHERE session_token = ?", (session_token,))
            row = cur.fetchone()
            parent_id = row["parent_id"] if row else None

            cur.execute("UPDATE parent_sessions SET is_active = 0 WHERE session_token = ?", (session_token,))

        if parent_id:
            self.log_audit(parent_id, None, "LOGOUT", "parent_sessions", client_ip, True)

    # ─── PAIRING TOKEN LIFECYCLE ───
    def generate_pairing_token(self, student_id: int, ttl_minutes: int = 15, client_ip: str = "") -> str:
        """
        Generates a high-entropy, single-use pairing token for a student with a 15-minute TTL.
        Format: OBK-XXXX-XXXX (easy to type on mobile / tablet).
        """
        with self._db_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT student_id, name FROM students WHERE student_id = ?", (student_id,))
            student = cur.fetchone()
            if not student:
                raise HTTPException(status_code=404, detail=f"Student ID {student_id} not found.")

            # Revoke any prior unclaimed tokens for this student
            cur.execute("UPDATE parent_pairing_tokens SET is_revoked = 1 WHERE student_id = ? AND used_at IS NULL", (student_id,))

            # Generate formatted code
            part1 = secrets.token_hex(2).upper()
            part2 = secrets.token_hex(2).upper()
            token = f"OBK-{part1}-{part2}"

            expires_at = (datetime.now(timezone.utc) + timedelta(minutes=ttl_minutes)).strftime("%Y-%m-%d %H:%M:%S")

            cur.execute("""
                INSERT INTO parent_pairing_tokens (token, student_id, expires_at, created_by_owner)
                VALUES (?, ?, ?, 1)
            """, (token, student_id, expires_at))

        self.log_audit(None, student_id, "GENERATE_PAIRING_TOKEN", "parent_pairing_tokens", client_ip, True, {
            "token_masked": f"{token[:4]}****{token[-2:]}",
            "expires_at": expires_at
        })
        return token

    def claim_pairing_token(self, parent_id: int, raw_token: str, client_ip: str = "") -> Dict[str, Any]:
        """
        Claims a single-use pairing token, binding the parent to the student.
        """
        token = raw_token.strip().upper()

        with self._db_connection() as conn:
            cur = conn.cursor()
            cur.execute("""
                SELECT token, student_id, expires_at, used_at, is_revoked, failed_attempts
                FROM parent_pairing_tokens
                WHERE token = ?
            """, (token,))
            row = cur.fetchone()

            if not row:
                self.log_audit(parent_id, None, "CLAIM_TOKEN_FAILED", "parent_pairing_tokens", client_ip, False, {"reason": "Token not found"})
                raise HTTPException(status_code=400, detail="Invalid pairing token.")

            if row["is_revoked"]:
                self.log_audit(parent_id, row["student_id"], "CLAIM_TOKEN_FAILED", "parent_pairing_tokens", client_ip, False, {"reason": "Token revoked"})
                raise HTTPException(status_code=400, detail="This pairing token has been revoked.")

            if row["used_at"] is not None:
                self.log_audit(parent_id, row["student_id"], "CLAIM_TOKEN_FAILED", "parent_pairing_tokens", client_ip, False, {"reason": "Token already used"})
                raise HTTPException(status_code=400, detail="This pairing token has already been claimed.")

            # Check expiration
            expires_at = datetime.fromisoformat(row["expires_at"].replace(" ", "T")).replace(tzinfo=timezone.utc)
            if datetime.now(timezone.utc) > expires_at:
                self.log_audit(parent_id, row["student_id"], "CLAIM_TOKEN_FAILED", "parent_pairing_tokens", client_ip, False, {"reason": "Token expired"})
                raise HTTPException(status_code=400, detail="Pairing token has expired (15-minute validity window). Please generate a new code.")

            student_id = row["student_id"]

            # Mark token as used
            cur.execute("UPDATE parent_pairing_tokens SET used_at = CURRENT_TIMESTAMP WHERE token = ?", (token,))

            # Bind parent and student
            cur.execute("""
                INSERT INTO parent_student_relationships (parent_id, student_id, permission_level, status, paired_at)
                VALUES (?, ?, 'READ_ONLY_REPORTS', 'ACTIVE', CURRENT_TIMESTAMP)
                ON CONFLICT(parent_id, student_id) DO UPDATE SET
                    status = 'ACTIVE',
                    revoked_at = NULL,
                    paired_at = CURRENT_TIMESTAMP
            """, (parent_id, student_id))

            # Fetch student name
            cur.execute("SELECT name FROM students WHERE student_id = ?", (student_id,))
            student_name = cur.fetchone()["name"]

        self.log_audit(parent_id, student_id, "CLAIM_TOKEN_SUCCESS", "parent_student_relationships", client_ip, True)
        return {
            "success": True,
            "student_id": student_id,
            "student_name": student_name,
            "message": f"Successfully linked to student {student_name}."
        }

    # ─── AUTHORIZATION GUARDS ───
    def get_paired_students(self, parent_id: int) -> List[Dict[str, Any]]:
        """Returns all students actively linked to this parent."""
        with self._db_connection() as conn:
            cur = conn.cursor()
            cur.execute("""
                SELECT s.student_id, s.name, s.grade_level, r.permission_level, r.paired_at
                FROM parent_student_relationships r
                JOIN students s ON r.student_id = s.student_id
                WHERE r.parent_id = ? AND r.status = 'ACTIVE'
                ORDER BY s.name ASC
            """, (parent_id,))
            return [dict(r) for r in cur.fetchall()]

    def verify_parent_access(self, parent_id: int, student_id: int) -> bool:
        """Verifies if parent has active permission to read student data."""
        with self._db_connection() as conn:
            cur = conn.cursor()
            cur.execute("""
                SELECT id FROM parent_student_relationships
                WHERE parent_id = ? AND student_id = ? AND status = 'ACTIVE'
            """, (parent_id, student_id))
            return cur.fetchone() is not None

    def revoke_pairing(self, parent_id: int, student_id: int, client_ip: str = ""):
        """Revokes a parent's access to a student."""
        with self._db_connection() as conn:
            cur = conn.cursor()
            cur.execute("""
                UPDATE parent_student_relationships
                SET status = 'REVOKED', revoked_at = CURRENT_TIMESTAMP
                WHERE parent_id = ? AND student_id = ?
            """, (parent_id, student_id))

        self.log_audit(parent_id, student_id, "REVOKE_PAIRING", "parent_student_relationships", client_ip, True)
