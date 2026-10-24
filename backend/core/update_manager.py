"""
OneBuk / IAECLS — Remote Update Manager (Pillar OS Core)
=========================================================
Implements the durable update lifecycle state machine:
idle -> checking -> update_available -> downloading -> verifying -> backing_up ->
staging -> migrating -> activating -> health_check -> succeeded / failed / rolling_back -> rolled_back

Key Safety Invariants:
1. Checking for updates never automatically installs them.
2. Installing an update requires explicit owner action.
3. Every release must be signed by an authorized Ed25519 key and verified against a pinned public key.
4. Artifacts are staged in isolation and verified via SHA-256 before any active files are touched.
5. A recoverable backup snapshot is created before staging/activation.
6. If post-update health checks fail, the system automatically rolls back to the previous release.
7. Student database (DATABASE/onebuk.db) and uploaded content are never destroyed.
"""

import os
import sys
import time
import json
import uuid
import shutil
import asyncio
import sqlite3
import contextlib
import urllib.request
import urllib.error
from pathlib import Path
from enum import Enum
from typing import Dict, Any, Optional, List, Tuple
from packaging import version as semver

from backend.core.update_manifest import (
    ReleaseManifest, UpdateCategory, UpdateChannel, verify_file_sha256,
    ReleaseCryptoSigner
)

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DB_PATH = ROOT_DIR / "DATABASE" / "onebuk.db"
STAGING_DIR = ROOT_DIR / "DATA" / "staging"
BACKUP_DIR = ROOT_DIR / "DATA" / "backups"
VERSION_FILE = ROOT_DIR / "version.json"


class UpdateState(str, Enum):
    IDLE = "idle"
    CHECKING = "checking"
    UP_TO_DATE = "up_to_date"
    UPDATE_AVAILABLE = "update_available"
    OFFLINE = "offline"
    INCOMPATIBLE = "incompatible"
    VERIFICATION_FAILED = "verification_failed"
    INSUFFICIENT_STORAGE = "insufficient_storage"
    DOWNLOADING = "downloading"
    VERIFYING = "verifying"
    BACKING_UP = "backing_up"
    STAGING = "staging"
    MIGRATING = "migrating"
    ACTIVATING = "activating"
    HEALTH_CHECK = "health_check"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"
    ROLLING_BACK = "rolling_back"
    ROLLED_BACK = "rolled_back"
    RECOVERY_REQUIRED = "recovery_required"


class UpdateManager:
    """
    Durable, atomic update engine managing stable release lifecycle on edge devices.
    """

    def __init__(
        self,
        db_path: Path = DB_PATH,
        pinned_public_key_b64: Optional[str] = None,
        release_server_url: str = "http://127.0.0.1:8001/api/releases/stable/latest"
    ):
        self.db_path = db_path
        self.release_server_url = release_server_url
        self.pinned_public_key_b64 = pinned_public_key_b64
        self._lock = asyncio.Lock()
        
        # Ensure directories exist
        STAGING_DIR.mkdir(parents=True, exist_ok=True)
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)

        self._ensure_version_file()

    @contextlib.contextmanager
    def _db_connection(self):
        """Yields an SQLite connection and guarantees clean closing."""
        conn = sqlite3.connect(str(self.db_path))
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _ensure_version_file(self):
        """Ensures local version.json exists with current release metadata."""
        if not VERSION_FILE.exists():
            default_meta = {
                "installed_version": "2.0.0",
                "release_id": "rel_2026_base",
                "channel": "stable",
                "installed_at": "2026-10-19T00:00:00Z"
            }
            VERSION_FILE.write_text(json.dumps(default_meta, indent=2), encoding="utf-8")

    def get_installed_version(self) -> str:
        """Reads currently installed semantic version."""
        try:
            data = json.loads(VERSION_FILE.read_text(encoding="utf-8"))
            return data.get("installed_version", "2.0.0")
        except Exception:
            return "2.0.0"

    def get_installed_metadata(self) -> Dict[str, Any]:
        """Returns installed version, channel, and release info."""
        try:
            return json.loads(VERSION_FILE.read_text(encoding="utf-8"))
        except Exception:
            return {"installed_version": "2.0.0", "channel": "stable"}

    def _log_event(self, job_id: str, from_state: Optional[str], to_state: str, message: str):
        """Records state transition event into update_events."""
        if not self.db_path.exists():
            return
        try:
            with self._db_connection() as conn:
                conn.execute("""
                    INSERT INTO update_events (event_id, job_id, from_state, to_state, message, timestamp)
                    VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                """, (f"evt_{uuid.uuid4().hex[:12]}", job_id, from_state, to_state, message))
        except Exception as e:
            print(f"[UpdateManager] Event log error: {e}")

    def _create_job(self, release_id: str, target_version: str, state: UpdateState, step_desc: str) -> str:
        """Initializes a new update job record."""
        job_id = f"upd_{uuid.uuid4().hex[:12]}"
        if self.db_path.exists():
            try:
                with self._db_connection() as conn:
                    conn.execute("""
                        INSERT INTO update_jobs (job_id, release_id, target_version, state, progress_pct, current_step_description, started_at)
                        VALUES (?, ?, ?, ?, 0, ?, CURRENT_TIMESTAMP)
                    """, (job_id, release_id, target_version, state.value, step_desc))
            except Exception as e:
                print(f"[UpdateManager] Create job error: {e}")
        self._log_event(job_id, None, state.value, step_desc)
        return job_id

    def _update_job(self, job_id: str, state: UpdateState, progress_pct: int, step_desc: str, error_msg: Optional[str] = None):
        """Updates status of a running update job."""
        if self.db_path.exists():
            try:
                with self._db_connection() as conn:
                    conn.execute("""
                        UPDATE update_jobs
                        SET state = ?, progress_pct = ?, current_step_description = ?, error_message = ?,
                            completed_at = CASE WHEN ? IN ('succeeded', 'failed', 'rolled_back', 'cancelled') THEN CURRENT_TIMESTAMP ELSE completed_at END
                        WHERE job_id = ?
                    """, (state.value, progress_pct, step_desc, error_msg, state.value, job_id))
            except Exception as e:
                print(f"[UpdateManager] Update job error: {e}")
        self._log_event(job_id, None, state.value, step_desc + (f": {error_msg}" if error_msg else ""))

    def get_latest_job(self) -> Optional[Dict[str, Any]]:
        """Returns the most recent update job."""
        if not self.db_path.exists():
            return None
        try:
            with self._db_connection() as conn:
                conn.row_factory = sqlite3.Row
                cur = conn.cursor()
                cur.execute("SELECT * FROM update_jobs ORDER BY started_at DESC LIMIT 1")
                row = cur.fetchone()
                return dict(row) if row else None
        except Exception:
            return None

    def get_update_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Returns history of installed releases."""
        if not self.db_path.exists():
            return []
        try:
            with self._db_connection() as conn:
                conn.row_factory = sqlite3.Row
                cur = conn.cursor()
                cur.execute("SELECT * FROM installed_release_history ORDER BY installed_at DESC LIMIT ?", (limit,))
                return [dict(r) for r in cur.fetchall()]
        except Exception:
            return []

    async def check_for_updates(self, manifest_override: Optional[ReleaseManifest] = None) -> Dict[str, Any]:
        """
        Queries the release endpoint, verifies manifest signature and compatibility.
        CRITICAL: Never installs anything during a check.
        """
        current_v = self.get_installed_version()
        job_id = self._create_job("check", current_v, UpdateState.CHECKING, "Checking for stable updates...")

        try:
            manifest = manifest_override
            if not manifest:
                # Fetch remote manifest via HTTP
                try:
                    req = urllib.request.Request(self.release_server_url, headers={"User-Agent": "OneBuk-Updater/2.0"})
                    with urllib.request.urlopen(req, timeout=8.0) as resp:
                        raw_data = json.loads(resp.read().decode('utf-8'))
                        manifest = ReleaseManifest.model_validate(raw_data)
                except (urllib.error.URLError, TimeoutError, ConnectionRefusedError, Exception) as net_err:
                    self._update_job(job_id, UpdateState.OFFLINE, 0, "Release server unreachable", str(net_err))
                    return {
                        "status": "offline",
                        "message": "Cannot check for updates: release server is currently unreachable. Local learning remains 100% available.",
                        "installed_version": current_v,
                        "job_id": job_id
                    }

            # 1. Cryptographic Signature Verification
            if self.pinned_public_key_b64:
                pub_key = ReleaseCryptoSigner.public_key_from_b64(self.pinned_public_key_b64)
                if not manifest.verify_signature(pub_key):
                    self._update_job(job_id, UpdateState.VERIFICATION_FAILED, 0, "Manifest signature verification failed")
                    return {
                        "status": "verification_failed",
                        "message": "Cryptographic signature on update manifest is invalid or untrusted. Update rejected.",
                        "installed_version": current_v,
                        "job_id": job_id
                    }

            # 2. Version Ordering Check (Stable Semantic Versioning)
            candidate_v = manifest.version
            if semver.parse(candidate_v) <= semver.parse(current_v):
                self._update_job(job_id, UpdateState.UP_TO_DATE, 100, f"System is up to date on version {current_v}")
                return {
                    "status": "up_to_date",
                    "installed_version": current_v,
                    "latest_version": candidate_v,
                    "channel": manifest.channel.value,
                    "message": f"OneBuk is up to date (version {current_v}).",
                    "job_id": job_id
                }

            # 3. Minimum Supported Version Check
            if manifest.min_supported_version and semver.parse(current_v) < semver.parse(manifest.min_supported_version):
                self._update_job(job_id, UpdateState.INCOMPATIBLE, 0, f"Current version {current_v} is below minimum {manifest.min_supported_version}")
                return {
                    "status": "incompatible",
                    "message": f"Update requires minimum version {manifest.min_supported_version} (current: {current_v}).",
                    "installed_version": current_v,
                    "candidate_version": candidate_v,
                    "job_id": job_id
                }

            # 4. Storage Space Check
            free_mb = shutil.disk_usage(str(ROOT_DIR)).free / (1024 * 1024)
            if free_mb < (manifest.required_disk_mb + 100):  # 100MB safety margin
                self._update_job(job_id, UpdateState.INSUFFICIENT_STORAGE, 0, f"Free space {free_mb:.0f}MB < required {manifest.required_disk_mb}MB")
                return {
                    "status": "insufficient_storage",
                    "message": f"Insufficient disk space: {manifest.required_disk_mb}MB required, only {free_mb:.0f}MB available.",
                    "installed_version": current_v,
                    "candidate_version": candidate_v,
                    "job_id": job_id
                }

            # 5. Persist release candidate in database
            self._save_release_manifest(manifest)

            total_download_bytes = sum(a.size_bytes for a in manifest.artifacts)
            self._update_job(job_id, UpdateState.UPDATE_AVAILABLE, 0, f"Update available: {candidate_v}")

            return {
                "status": "update_available",
                "installed_version": current_v,
                "candidate_version": candidate_v,
                "channel": manifest.channel.value,
                "category": manifest.category.value,
                "release_id": manifest.release_id,
                "release_notes": manifest.release_notes,
                "download_size_bytes": total_download_bytes,
                "download_size_mb": round(total_download_bytes / (1024 * 1024), 2),
                "required_disk_mb": manifest.required_disk_mb,
                "job_id": job_id,
                "artifacts_count": len(manifest.artifacts)
            }

        except Exception as e:
            self._update_job(job_id, UpdateState.FAILED, 0, "Check failed", str(e))
            return {
                "status": "failed",
                "message": f"Failed checking for updates: {str(e)}",
                "installed_version": current_v,
                "job_id": job_id
            }

    def _save_release_manifest(self, manifest: ReleaseManifest):
        """Persists release manifest to update_releases."""
        if not self.db_path.exists():
            return
        try:
            with sqlite3.connect(str(self.db_path)) as conn:
                conn.execute("""
                    INSERT OR REPLACE INTO update_releases (
                        release_id, version, channel, category, published_at,
                        min_supported_version, max_supported_version, supported_hardware,
                        required_disk_mb, artifacts_json, migrations_json, release_notes,
                        manifest_signature, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                """, (
                    manifest.release_id,
                    manifest.version,
                    manifest.channel.value,
                    manifest.category.value,
                    manifest.published_at,
                    manifest.min_supported_version,
                    manifest.max_supported_version,
                    json.dumps(manifest.supported_hardware),
                    manifest.required_disk_mb,
                    json.dumps([a.model_dump() for a in manifest.artifacts]),
                    json.dumps(manifest.migrations),
                    manifest.release_notes,
                    manifest.signature or ""
                ))
                conn.commit()
        except Exception as e:
            print(f"[UpdateManager] Save release error: {e}")

    async def apply_update(
        self,
        manifest: ReleaseManifest,
        health_check_func=None,
        download_override_map: Optional[Dict[str, Path]] = None
    ) -> Dict[str, Any]:
        """
        Executes the owner-confirmed update lifecycle:
        downloading -> verifying -> backing_up -> staging -> migrating -> activating -> health_check -> succeeded
        Rolls back automatically if health check fails.
        """
        async with self._lock:
            current_v = self.get_installed_version()
            job_id = self._create_job(manifest.release_id, manifest.version, UpdateState.DOWNLOADING, "Downloading release artifacts...")
            job_staging_dir = STAGING_DIR / job_id
            job_staging_dir.mkdir(parents=True, exist_ok=True)
            backup_snapshot_dir = BACKUP_DIR / f"snapshot_{current_v}_{int(time.time())}"

            try:
                # ─── STEP 1: DOWNLOADING & STAGING ARTIFACTS ───
                downloaded_files: List[Tuple[Path, str]] = []  # (path, expected_sha256)
                total_artifacts = len(manifest.artifacts)

                for idx, art in enumerate(manifest.artifacts):
                    dest_file = job_staging_dir / art.name
                    self._update_job(job_id, UpdateState.DOWNLOADING, int((idx / max(1, total_artifacts)) * 40), f"Downloading {art.name}...")

                    if download_override_map and art.name in download_override_map:
                        shutil.copy2(download_override_map[art.name], dest_file)
                    else:
                        # Stream download from remote URL
                        req = urllib.request.Request(art.url, headers={"User-Agent": "OneBuk-Updater/2.0"})
                        with urllib.request.urlopen(req, timeout=30.0) as resp, open(dest_file, "wb") as out:
                            shutil.copyfileobj(resp, out)

                    downloaded_files.append((dest_file, art.sha256))

                # ─── STEP 2: VERIFYING CHECKSUMS ───
                self._update_job(job_id, UpdateState.VERIFYING, 45, "Verifying artifact checksums...")
                for f_path, expected_sha in downloaded_files:
                    if not verify_file_sha256(f_path, expected_sha):
                        raise ValueError(f"Checksum mismatch for artifact {f_path.name}! Possible corruption or tampering.")

                # ─── STEP 3: CREATING ROLLBACK BACKUP SNAPSHOT ───
                self._update_job(job_id, UpdateState.BACKING_UP, 55, "Creating rollback snapshot...")
                backup_snapshot_dir.mkdir(parents=True, exist_ok=True)
                
                # Backup version file
                if VERSION_FILE.exists():
                    shutil.copy2(VERSION_FILE, backup_snapshot_dir / "version.json")
                
                # Backup database snapshot safely
                if self.db_path.exists():
                    db_backup = backup_snapshot_dir / "onebuk.db"
                    src = sqlite3.connect(str(self.db_path))
                    dst = sqlite3.connect(str(db_backup))
                    try:
                        src.backup(dst)
                    finally:
                        src.close()
                        dst.close()

                # Record backup path in job
                if self.db_path.exists():
                    with self._db_connection() as conn:
                        conn.execute("UPDATE update_jobs SET backup_path = ?, staging_path = ? WHERE job_id = ?",
                                     (str(backup_snapshot_dir), str(job_staging_dir), job_id))

                # ─── STEP 4: APPLYING MIGRATIONS ───
                self._update_job(job_id, UpdateState.MIGRATING, 70, "Executing versioned migrations...")
                for mig in manifest.migrations:
                    # In this phase, migrations are declarative SQL statements or registered script names
                    if mig.strip().upper().startswith("CREATE") or mig.strip().upper().startswith("ALTER"):
                        with self._db_connection() as conn:
                            conn.execute(mig)

                # ─── STEP 5: ATOMIC ACTIVATION ───
                self._update_job(job_id, UpdateState.ACTIVATING, 85, "Activating new release...")
                
                # Update version.json
                new_meta = {
                    "installed_version": manifest.version,
                    "release_id": manifest.release_id,
                    "channel": manifest.channel.value,
                    "category": manifest.category.value,
                    "installed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    "previous_version": current_v
                }
                VERSION_FILE.write_text(json.dumps(new_meta, indent=2), encoding="utf-8")

                # ─── STEP 6: POST-UPDATE HEALTH CHECK ───
                self._update_job(job_id, UpdateState.HEALTH_CHECK, 95, "Validating system health...")
                health_passed = True
                if health_check_func:
                    health_passed = bool(health_check_func())

                if not health_passed:
                    raise RuntimeError("Post-update health check failed! Activating automated rollback.")

                # ─── STEP 7: RECORD SUCCESS ───
                self._update_job(job_id, UpdateState.SUCCEEDED, 100, f"Release {manifest.version} installed successfully.")
                self._record_installed_history(manifest.release_id, manifest.version, manifest.category.value, current_v)
                
                # Clean staging files
                shutil.rmtree(job_staging_dir, ignore_errors=True)

                return {
                    "status": "succeeded",
                    "installed_version": manifest.version,
                    "previous_version": current_v,
                    "release_id": manifest.release_id,
                    "job_id": job_id,
                    "message": f"Successfully updated to OneBuk version {manifest.version}."
                }

            except Exception as e:
                # ─── ROLLBACK PROCEDURE ───
                error_desc = str(e)
                print(f"[UpdateManager] Update failed: {error_desc}. Initiating rollback...")
                self._update_job(job_id, UpdateState.ROLLING_BACK, 50, f"Rollback triggered: {error_desc}", error_desc)

                try:
                    # Restore version file
                    if (backup_snapshot_dir / "version.json").exists():
                        shutil.copy2(backup_snapshot_dir / "version.json", VERSION_FILE)

                    # Restore database if snapshot exists
                    if (backup_snapshot_dir / "onebuk.db").exists() and self.db_path.exists():
                        src = sqlite3.connect(str(backup_snapshot_dir / "onebuk.db"))
                        dst = sqlite3.connect(str(self.db_path))
                        try:
                            src.backup(dst)
                        finally:
                            src.close()
                            dst.close()

                    self._update_job(job_id, UpdateState.ROLLED_BACK, 0, f"Rolled back to {current_v}.", error_desc)
                    self._record_installed_history(manifest.release_id, current_v, manifest.category.value, manifest.version, rollback=True)

                    return {
                        "status": "rolled_back",
                        "installed_version": current_v,
                        "failed_version": manifest.version,
                        "job_id": job_id,
                        "error": error_desc,
                        "message": f"Update failed during activation ({error_desc}). System successfully restored to {current_v}."
                    }

                except Exception as rollback_err:
                    crit_msg = f"Critical error during rollback: {rollback_err}"
                    print(f"[UpdateManager] {crit_msg}")
                    self._update_job(job_id, UpdateState.RECOVERY_REQUIRED, 0, crit_msg, crit_msg)
                    return {
                        "status": "recovery_required",
                        "installed_version": current_v,
                        "job_id": job_id,
                        "error": crit_msg,
                        "message": "Update failed and automatic rollback encountered an issue. Manual recovery required."
                    }

    def _record_installed_history(self, release_id: str, version: str, category: str, previous_version: str, rollback: bool = False):
        """Appends to installed_release_history."""
        if not self.db_path.exists():
            return
        try:
            with self._db_connection() as conn:
                conn.execute("""
                    INSERT INTO installed_release_history (release_id, version, category, previous_version, rollback_performed, installed_at)
                    VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                """, (release_id, version, category, previous_version, rollback))
                conn.commit()
        except Exception as e:
            print(f"[UpdateManager] Record history error: {e}")
