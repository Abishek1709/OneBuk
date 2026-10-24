"""
OneBuk / IAECLS — Parent Portal & Parent AI Unified API Router
Provides:
- Authentication (/api/parent/auth/*)
- Secure Pairing (/api/parent/pairing/*)
- Evidence Reporting (/api/parent/students/{student_id}/*)
- On-Device Parent AI Assistant (/api/parent/students/{student_id}/chat)
"""

from fastapi import APIRouter, HTTPException, Depends, Request, Header
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List

from backend.core.parent_auth import ParentAuthManager, DB_PATH
from backend.core.parent_reporting import ParentReportingEngine
from backend.core.parent_ai import ParentAIEngine

router = APIRouter(prefix="/api/parent", tags=["Parent Portal & Parent AI"])

auth_mgr = ParentAuthManager(db_path=DB_PATH)
reporting_engine = ParentReportingEngine(db_path=DB_PATH)
ai_engine = ParentAIEngine(db_path=DB_PATH)


# ─── FASTAPI DEPENDENCY: GET CURRENT AUTHENTICATED PARENT ───
async def get_current_parent(
    request: Request,
    authorization: Optional[str] = Header(None),
    x_session_token: Optional[str] = Header(None)
) -> Dict[str, Any]:
    """Validates session token from Authorization: Bearer <token> or X-Session-Token header."""
    token = None
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
    elif x_session_token:
        token = x_session_token.strip()
    elif "parent_session" in request.cookies:
        token = request.cookies.get("parent_session")

    if not token:
        raise HTTPException(status_code=401, detail="Authentication required. Please log in.")

    parent = auth_mgr.validate_session(token)
    if not parent:
        raise HTTPException(status_code=401, detail="Invalid or expired session. Please log in again.")

    return parent


# ─── REQUEST / RESPONSE MODELS ───
class RegisterRequest(BaseModel):
    email: str
    password: str
    display_name: str


class LoginRequest(BaseModel):
    email: str
    password: str


class GeneratePairingTokenRequest(BaseModel):
    student_id: int


class ClaimPairingTokenRequest(BaseModel):
    token: str


class RevokePairingRequest(BaseModel):
    student_id: int


class CheerPostRequest(BaseModel):
    message: str
    parent_name: Optional[str] = "Parent / Guardian"
    icon: Optional[str] = "💖"


class ParentAIChatRequest(BaseModel):
    query: str
    conversation_id: Optional[str] = None


# ──────────────────────────────────────────────────────────────────────────────
# 1. AUTHENTICATION ENDPOINTS
# ──────────────────────────────────────────────────────────────────────────────

@router.post("/auth/register")
async def register_parent_account(req: RegisterRequest, request: Request):
    """Registers a new parent account on the local appliance."""
    client_ip = request.client.host if request.client else ""
    return auth_mgr.register_parent(req.email, req.password, req.display_name, client_ip=client_ip)


@router.post("/auth/login")
async def login_parent(req: LoginRequest, request: Request):
    """Authenticates parent credentials and produces an active session token."""
    client_ip = request.client.host if request.client else ""
    user_agent = request.headers.get("user-agent", "")
    return auth_mgr.authenticate_parent(req.email, req.password, client_ip=client_ip, user_agent=user_agent)


@router.post("/auth/logout")
async def logout_parent(parent: Dict[str, Any] = Depends(get_current_parent), request: Request = None):
    """Logs out and terminates active session."""
    client_ip = request.client.host if request and request.client else ""
    auth_mgr.logout_parent(parent["session_token"], client_ip=client_ip)
    return {"status": "success", "message": "Successfully logged out."}


@router.get("/auth/me")
async def get_me(parent: Dict[str, Any] = Depends(get_current_parent)):
    """Returns currently authenticated parent account profile."""
    return {
        "status": "success",
        "parent_id": parent["parent_id"],
        "email": parent["email"],
        "display_name": parent["display_name"]
    }


# ──────────────────────────────────────────────────────────────────────────────
# 2. SECURE PAIRING ENDPOINTS
# ──────────────────────────────────────────────────────────────────────────────

@router.post("/pairing/generate-token")
async def generate_pairing_token(req: GeneratePairingTokenRequest, request: Request):
    """
    Device-side endpoint: student initiates pairing on the OneBuk screen.
    Generates single-use 15-minute pairing code (e.g. OBK-A1B2-C3D4).
    """
    client_ip = request.client.host if request.client else ""
    token = auth_mgr.generate_pairing_token(req.student_id, ttl_minutes=15, client_ip=client_ip)
    return {
        "status": "success",
        "pairing_token": token,
        "expires_in_minutes": 15,
        "instructions": "Enter this pairing code into your Parent Portal within 15 minutes to link your account."
    }


@router.post("/pairing/claim-token")
async def claim_pairing_token(
    req: ClaimPairingTokenRequest,
    parent: Dict[str, Any] = Depends(get_current_parent),
    request: Request = None
):
    """
    Parent-side endpoint: claims pairing code and establishes authorization link.
    """
    client_ip = request.client.host if request and request.client else ""
    return auth_mgr.claim_pairing_token(parent["parent_id"], req.token, client_ip=client_ip)


@router.get("/pairing/my-students")
async def get_my_paired_students(parent: Dict[str, Any] = Depends(get_current_parent)):
    """Returns list of all students paired with the authenticated parent."""
    students = auth_mgr.get_paired_students(parent["parent_id"])
    return {
        "status": "success",
        "count": len(students),
        "students": students
    }


@router.post("/pairing/revoke")
async def revoke_student_pairing(
    req: RevokePairingRequest,
    parent: Dict[str, Any] = Depends(get_current_parent),
    request: Request = None
):
    """Revokes access to a linked student."""
    client_ip = request.client.host if request and request.client else ""
    auth_mgr.revoke_pairing(parent["parent_id"], req.student_id, client_ip=client_ip)
    return {"status": "success", "message": f"Revoked pairing for student {req.student_id}."}


# ──────────────────────────────────────────────────────────────────────────────
# 3. EVIDENCE-GROUNDED REPORTING ENDPOINTS
# ──────────────────────────────────────────────────────────────────────────────

@router.get("/students/{student_id}/overview")
async def get_student_overview(student_id: int, parent: Dict[str, Any] = Depends(get_current_parent)):
    """Returns high-level learner mastery metrics."""
    if not auth_mgr.verify_parent_access(parent["parent_id"], student_id):
        raise HTTPException(status_code=403, detail="You do not have active authorization to view this student.")

    overview = reporting_engine.get_student_overview(student_id)
    if not overview:
        raise HTTPException(status_code=404, detail="Student not found.")
    return overview


@router.get("/students/{student_id}/report")
async def get_student_report(
    student_id: int,
    days: int = 7,
    parent: Dict[str, Any] = Depends(get_current_parent)
):
    """Returns full evidence-grounded learning report for parent."""
    if not auth_mgr.verify_parent_access(parent["parent_id"], student_id):
        raise HTTPException(status_code=403, detail="You do not have active authorization to view this student.")

    report = reporting_engine.get_student_learning_report(student_id, days=days)
    if not report:
        raise HTTPException(status_code=404, detail="Student not found.")
    return report


@router.get("/students/{student_id}/cheers")
async def get_student_cheers(student_id: int):
    """Returns cheer notes sent to student."""
    cheers = reporting_engine.get_cheers(student_id)
    return {"status": "success", "cheers": cheers}


@router.post("/students/{student_id}/cheer")
async def post_student_cheer(student_id: int, req: CheerPostRequest, request: Request):
    """Saves cheer note for student."""
    parent_id = None
    # Optionally grab parent from session if available
    auth_header = request.headers.get("authorization")
    if auth_header and auth_header.startswith("Bearer "):
        sess = auth_mgr.validate_session(auth_header[7:].strip())
        if sess:
            parent_id = sess.get("parent_id")

    return reporting_engine.send_cheer(parent_id, student_id, req.parent_name or "Parent", req.message, req.icon or "💖")


# ─── BACKWARDS COMPATIBILITY WRAPPERS FOR /api/parent/{student_id}/digest & cheer ───
@router.get("/{student_id}/digest")
async def get_parent_digest_legacy(student_id: str):
    """Legacy digest endpoint backward-compatible adapter."""
    try:
        s_id = int(student_id)
    except ValueError:
        s_id = 1
    report = reporting_engine.get_student_learning_report(s_id, days=7)
    if not report:
        # Provide default template if student has no records yet
        return {
            "status": "success",
            "student_name": f"Student #{s_id}",
            "grade_level": "Class 10 Physics",
            "period": "Last 7 Days",
            "metrics": {
                "total_active_hours": 3.5,
                "concepts_mastered": 2,
                "mastery_growth_pct": 12,
                "streak_days": 5,
                "resilience_score": 85
            },
            "highlights": [],
            "conversation_starters": [],
            "recent_cheers": reporting_engine.get_cheers(s_id)
        }
    return report


@router.post("/{student_id}/cheer")
async def post_cheer_legacy(student_id: str, req: CheerPostRequest):
    """Legacy cheer endpoint adapter."""
    try:
        s_id = int(student_id)
    except ValueError:
        s_id = 1
    cheer = reporting_engine.send_cheer(None, s_id, req.parent_name or "Parent", req.message, req.icon or "💌")
    return {"status": "success", "cheer": cheer}


# ──────────────────────────────────────────────────────────────────────────────
# 4. ON-DEVICE PARENT AI ASSISTANT ENDPOINTS
# ──────────────────────────────────────────────────────────────────────────────

@router.get("/students/{student_id}/conversations")
async def get_parent_ai_conversation(
    student_id: int,
    parent: Dict[str, Any] = Depends(get_current_parent)
):
    """Returns conversation history between parent and AI guide about this student."""
    if not auth_mgr.verify_parent_access(parent["parent_id"], student_id):
        raise HTTPException(status_code=403, detail="You do not have active authorization to view this student.")

    conv_id = ai_engine.get_or_create_conversation(parent["parent_id"], student_id)
    messages = ai_engine.get_messages(conv_id)
    return {
        "status": "success",
        "conversation_id": conv_id,
        "messages": messages
    }


@router.post("/students/{student_id}/chat")
async def parent_ai_chat(
    student_id: int,
    req: ParentAIChatRequest,
    parent: Dict[str, Any] = Depends(get_current_parent),
    request: Request = None
):
    """
    Answers parent questions about student progress using local, evidence-grounded AI.
    Strictly read-only; cannot alter student cognitive state.
    """
    if not auth_mgr.verify_parent_access(parent["parent_id"], student_id):
        raise HTTPException(status_code=403, detail="You do not have active authorization to query this student.")

    client_ip = request.client.host if request and request.client else ""
    return ai_engine.ask(
        parent_id=parent["parent_id"],
        student_id=student_id,
        query=req.query,
        conversation_id=req.conversation_id,
        client_ip=client_ip
    )
