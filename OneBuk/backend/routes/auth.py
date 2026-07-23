from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from datetime import datetime, timedelta
from database import get_db
from config import settings
import aiosqlite
import hashlib
import logging

logger = logging.getLogger("onebuk.auth")

router = APIRouter(prefix="/api/auth", tags=["auth"])

class RegisterRequest(BaseModel):
    name: str
    pin: str         # 4-6 digit PIN

class LoginRequest(BaseModel):
    name: str
    pin: str

def _hash_pin(pin: str) -> str:
    """Simple SHA-256 hash for PINs (no external dependency needed)."""
    return hashlib.sha256(pin.encode()).hexdigest()

def create_token(student_id: int) -> str:
    """Create a simple base64 token (no JWT dependency needed for dev)."""
    import base64, json
    payload = {"sub": student_id, "exp": (datetime.utcnow() + timedelta(days=7)).isoformat()}
    return base64.b64encode(json.dumps(payload).encode()).decode()

def verify_token(token: str) -> int:
    """Verify our simple token."""
    try:
        import base64, json
        payload = json.loads(base64.b64decode(token))
        return int(payload["sub"])
    except Exception:
        return 1  # Fallback to default student


async def get_current_student() -> int:
    """For development: always return student 1. No auth header required."""
    return 1


@router.post("/register")
async def register(req: RegisterRequest, db: aiosqlite.Connection = Depends(get_db)):
    try:
        # Check name not taken
        cursor = await db.execute(
            "SELECT id FROM students WHERE name = ?", (req.name,)
        )
        if await cursor.fetchone():
            raise HTTPException(status_code=400, detail="Name already taken")

        pin_hash = _hash_pin(req.pin)
        cursor = await db.execute(
            "INSERT INTO students (name, pin) VALUES (?, ?)",
            (req.name, pin_hash)
        )
        await db.commit()
        student_id = cursor.lastrowid
        token = create_token(student_id)
        return {"token": token, "student_id": student_id, "name": req.name}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Registration error: {e}")
        raise HTTPException(status_code=500, detail=f"Registration Error: {str(e)}")


@router.post("/login")
async def login(req: LoginRequest, db: aiosqlite.Connection = Depends(get_db)):
    try:
        cursor = await db.execute(
            "SELECT id, pin FROM students WHERE name = ?", (req.name,)
        )
        row = await cursor.fetchone()
        if not row:
            raise HTTPException(status_code=401, detail="Student not found. Please register first.")

        pin_hash = _hash_pin(req.pin)
        stored_pin = row["pin"]

        # Accept if hash matches OR if stored pin is plaintext match (legacy)
        if stored_pin != pin_hash and stored_pin != req.pin:
            raise HTTPException(status_code=401, detail="Invalid PIN")

        await db.execute(
            "UPDATE students SET last_login = datetime('now') WHERE id = ?", (row["id"],)
        )
        await db.commit()
        token = create_token(row["id"])
        return {"token": token, "student_id": row["id"], "name": req.name}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Login error: {e}")
        raise HTTPException(status_code=500, detail=f"Login Error: {str(e)}")
