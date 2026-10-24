"""
OneBuk / IAECLS — Remote Update Platform API Routes
Mounts under /api/update:
- GET  /api/update/status
- POST /api/update/check
- POST /api/update/apply
- POST /api/update/rollback
- GET  /api/update/history
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
import shutil
from pathlib import Path

from backend.core.update_manifest import ReleaseManifest
from backend.core.update_manager import UpdateManager, ROOT_DIR, DB_PATH

router = APIRouter(prefix="/api/update", tags=["Remote Update Platform"])

# Initialize default updater singleton
updater = UpdateManager(db_path=DB_PATH)


class ApplyUpdateRequest(BaseModel):
    manifest: Optional[Dict[str, Any]] = None
    confirm: bool = True


@router.get("/status")
async def get_update_status():
    """
    Returns installed version, storage metrics, and current update job state.
    """
    installed_meta = updater.get_installed_metadata()
    latest_job = updater.get_latest_job()
    
    total, used, free = shutil.disk_usage(str(ROOT_DIR))
    storage_mb = {
        "total_mb": int(total / (1024 * 1024)),
        "used_mb": int(used / (1024 * 1024)),
        "free_mb": int(free / (1024 * 1024)),
        "free_pct": round((free / total) * 100, 1)
    }

    return {
        "status": "success",
        "installed_version": updater.get_installed_version(),
        "channel": installed_meta.get("channel", "stable"),
        "installed_at": installed_meta.get("installed_at"),
        "release_id": installed_meta.get("release_id"),
        "storage": storage_mb,
        "latest_job": latest_job
    }


@router.post("/check")
async def check_for_updates():
    """
    Queries release server to discover if an update is available.
    CRITICAL: Does not install anything. Read-only operation.
    """
    result = await updater.check_for_updates()
    return result


@router.post("/apply")
async def apply_update(request: ApplyUpdateRequest):
    """
    Initiates installation of a verified candidate release.
    Requires explicit confirmation.
    """
    if not request.confirm:
        raise HTTPException(status_code=400, detail="Explicit confirmation required to apply update.")

    manifest_obj = None
    if request.manifest:
        try:
            manifest_obj = ReleaseManifest.model_validate(request.manifest)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Invalid manifest data: {e}")

    result = await updater.apply_update(manifest=manifest_obj)
    return result


@router.get("/history")
async def get_update_history(limit: int = 20):
    """
    Returns audit trail of installed releases and rollbacks.
    """
    history = updater.get_update_history(limit=limit)
    return {
        "status": "success",
        "count": len(history),
        "history": history
    }
