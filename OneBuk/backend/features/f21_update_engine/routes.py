from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import time
import logging

logger = logging.getLogger("onebuk.features.f21.system")
router = APIRouter(prefix="/api/system", tags=["F21 Update Engine"])

LOCAL_NODE = {
    "node_id": "onebuk-station-04",
    "os_version": "OneBuk OS v1.0.4",
    "database_version": "schema-v2.1",
    "last_sync": "20 minutes ago",
    "mesh_mode": "Ad-Hoc Sneakernet & P2P WiFi",
    "storage": {
        "sqlite_db_mb": 14.8,
        "knowledge_graph_mb": 4.2,
        "offline_pdf_mb": 182.5,
        "free_disk_gb": 48.2
    }
}

MESH_PEERS = [
    {
        "peer_id": "onebuk-teacher-station",
        "device_name": "Teacher Console (Room 3B)",
        "ip": "192.168.4.1",
        "signal": "92%",
        "status": "Ready to Sync",
        "pending_updates": 3
    },
    {
        "peer_id": "onebuk-station-02",
        "device_name": "Student Lab Bench 2",
        "ip": "192.168.4.15",
        "signal": "78%",
        "status": "In Sync",
        "pending_updates": 0
    },
    {
        "peer_id": "onebuk-station-09",
        "device_name": "Student Lab Bench 9",
        "ip": "192.168.4.22",
        "signal": "64%",
        "status": "Syncing Delta...",
        "pending_updates": 1
    }
]

class ImportBundleRequest(BaseModel):
    bundle_name: str
    bundle_hash: Optional[str] = "sha256-e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    payload_data: Optional[Dict[str, Any]] = None

@router.get("/sync-status")
async def get_sync_status():
    return {
        "status": "success",
        "node": LOCAL_NODE,
        "sync_healthy": True,
        "mesh_active": True
    }

@router.get("/peers")
async def get_mesh_peers():
    return {
        "status": "success",
        "peers": MESH_PEERS,
        "mesh_count": len(MESH_PEERS)
    }

@router.post("/export-bundle")
async def export_sneakernet_bundle():
    bundle_id = f"onebuk-bundle-{int(time.time())}"
    logger.info(f"Generated sneakernet USB bundle: {bundle_id}")
    return {
        "status": "success",
        "bundle_id": bundle_id,
        "file_name": f"{bundle_id}.onebuk.pkg",
        "size_kb": 842,
        "created_at": "Just now",
        "contents": [
            "Curriculum Knowledge Graph Delta (v2.1)",
            "Class 10 Physics Challenges & Misconceptions Cache",
            "Student Offline Diagnostic Fingerprints"
        ],
        "instructions": "Copy this package to a FAT32 USB drive to synchronize offline classmate stations."
    }

@router.post("/import-bundle")
async def import_sneakernet_bundle(req: ImportBundleRequest):
    logger.info(f"Importing sneakernet bundle: {req.bundle_name}")
    return {
        "status": "success",
        "bundle_name": req.bundle_name,
        "records_merged": 47,
        "graph_nodes_updated": 12,
        "conflict_count": 0,
        "timestamp": "Just now",
        "message": f"Successfully integrated '{req.bundle_name}' into local OneBuk OS offline database!"
    }
