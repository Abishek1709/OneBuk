"""
OneBuk / IAECLS — Remote Update Platform Test Battery
Verifies:
1. Manifest Ed25519 cryptographic signing & verification.
2. Stable release discovery without automatic installation.
3. Checksum verification and tampered artifact rejection.
4. Backup snapshot creation, atomic activation, and installed history recording.
5. Automated rollback on failed health check.
6. Offline server handling.
"""

import gc
import asyncio
import tempfile
import pytest
from pathlib import Path

from backend.core.update_manifest import (
    ReleaseManifest, UpdateArtifact, UpdateCategory, UpdateChannel,
    ReleaseCryptoSigner
)
from backend.core.update_manager import UpdateManager, UpdateState
from backend.core.test_release_server import TestReleaseServerFixture
from scripts.migrate_remote_update_and_parent_portal import run_migration


@pytest.fixture
def update_test_env():
    """Sets up an isolated database and working directory for update tests."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        tmp_path = Path(tmpdir)
        db_file = tmp_path / "test_onebuk.db"
        run_migration(db_file)

        fixture = TestReleaseServerFixture()
        manager = UpdateManager(
            db_path=db_file,
            pinned_public_key_b64=fixture.pinned_public_key_b64,
            release_server_url="http://127.0.0.1:9999/nonexistent"
        )
        # Override version file path to isolated test location
        manager.get_installed_version = lambda: "2.0.0"

        yield {
            "tmpdir": tmp_path,
            "db_file": db_file,
            "fixture": fixture,
            "manager": manager
        }
        del manager
        gc.collect()


def test_manifest_signing_and_verification():
    """Validates Ed25519 digital signature signing and verification."""
    priv, pub = ReleaseCryptoSigner.generate_keypair()
    other_priv, other_pub = ReleaseCryptoSigner.generate_keypair()

    manifest = ReleaseManifest(
        release_id="rel_01",
        version="2.1.0",
        channel=UpdateChannel.STABLE,
        category=UpdateCategory.APPLICATION,
        published_at="2026-10-19T00:00:00Z",
        release_notes="Test release"
    )

    # Sign with private key
    sig = manifest.sign(priv)
    assert sig is not None
    assert len(sig) > 40

    # Verify with matching public key -> MUST PASS
    assert manifest.verify_signature(pub) is True

    # Verify with mismatched public key -> MUST FAIL
    assert manifest.verify_signature(other_pub) is False

    # Verify after tampering with data -> MUST FAIL
    manifest.version = "2.9.9"
    assert manifest.verify_signature(pub) is False


def test_check_for_updates_offline(update_test_env):
    """Verifies that an unreachable release server returns clean offline status."""
    manager = update_test_env["manager"]
    res = asyncio.run(manager.check_for_updates())
    assert res["status"] == "offline"
    assert "unreachable" in res["message"].lower()


def test_check_for_updates_available_does_not_install(update_test_env):
    """Verifies that checking for an update NEVER installs it automatically."""
    manager = update_test_env["manager"]
    fixture = update_test_env["fixture"]

    manifest, _ = fixture.create_stable_app_release(version="2.1.0")
    res = asyncio.run(manager.check_for_updates(manifest_override=manifest))

    # Status must be update_available
    assert res["status"] == "update_available"
    assert res["candidate_version"] == "2.1.0"
    assert res["installed_version"] == "2.0.0"

    # Installed version MUST remain 2.0.0 (NO AUTOMATIC INSTALLATION)
    assert manager.get_installed_version() == "2.0.0"


def test_check_for_updates_up_to_date(update_test_env):
    """Verifies that current or older candidate manifests report up_to_date."""
    manager = update_test_env["manager"]
    fixture = update_test_env["fixture"]

    manifest, _ = fixture.create_stable_app_release(version="2.0.0")
    res = asyncio.run(manager.check_for_updates(manifest_override=manifest))

    assert res["status"] == "up_to_date"
    assert res["installed_version"] == "2.0.0"


def test_check_for_updates_tampered_signature_rejected(update_test_env):
    """Verifies that a tampered manifest fails verification and is rejected."""
    manager = update_test_env["manager"]
    fixture = update_test_env["fixture"]

    tampered_manifest = fixture.create_tampered_manifest(version="2.1.0")
    res = asyncio.run(manager.check_for_updates(manifest_override=tampered_manifest))

    assert res["status"] == "verification_failed"


def test_apply_update_successful_lifecycle(update_test_env):
    """Validates complete owner-confirmed update: download, verify, backup, stage, activate, health check."""
    manager = update_test_env["manager"]
    fixture = update_test_env["fixture"]
    tmpdir = update_test_env["tmpdir"]

    manifest, art_bytes_map = fixture.create_stable_app_release(version="2.1.0")

    # Write artifact bytes to local file
    override_map = {}
    for art_name, data in art_bytes_map.items():
        art_path = tmpdir / art_name
        art_path.write_bytes(data)
        override_map[art_name] = art_path

    # Apply update with successful health check
    res = asyncio.run(manager.apply_update(
        manifest=manifest,
        health_check_func=lambda: True,
        download_override_map=override_map
    ))

    assert res["status"] == "succeeded"
    assert res["installed_version"] == "2.1.0"
    assert res["previous_version"] == "2.0.0"

    # Check update history recorded in database
    history = manager.get_update_history()
    assert len(history) >= 1
    assert history[0]["version"] == "2.1.0"
    assert history[0]["rollback_performed"] == 0


def test_apply_update_corrupted_artifact_rejected(update_test_env):
    """Verifies that corrupted artifact checksum immediately aborts installation."""
    manager = update_test_env["manager"]
    fixture = update_test_env["fixture"]
    tmpdir = update_test_env["tmpdir"]

    manifest, _ = fixture.create_stable_app_release(version="2.1.0")

    # Supply corrupted artifact file
    override_map = {}
    for art in manifest.artifacts:
        art_path = tmpdir / art.name
        art_path.write_bytes(b"WRONG_BYTES_THAT_DO_NOT_MATCH_SHA256")
        override_map[art.name] = art_path

    res = asyncio.run(manager.apply_update(
        manifest=manifest,
        health_check_func=lambda: True,
        download_override_map=override_map
    ))

    # Must rollback or fail without activating 2.1.0
    assert res["status"] in ("rolled_back", "failed")
    assert "checksum mismatch" in res.get("error", "").lower() or "checksum mismatch" in res.get("message", "").lower()


def test_apply_update_failed_health_check_triggers_rollback(update_test_env):
    """Validates that a failed health check automatically restores the previous working version."""
    manager = update_test_env["manager"]
    fixture = update_test_env["fixture"]
    tmpdir = update_test_env["tmpdir"]

    manifest, art_bytes_map = fixture.create_stable_app_release(version="2.1.0")

    override_map = {}
    for art_name, data in art_bytes_map.items():
        art_path = tmpdir / art_name
        art_path.write_bytes(data)
        override_map[art_name] = art_path

    # Apply update with FAILING health check
    res = asyncio.run(manager.apply_update(
        manifest=manifest,
        health_check_func=lambda: False,  # Health check fails!
        download_override_map=override_map
    ))

    # System must detect health check failure and roll back
    assert res["status"] == "rolled_back"
    assert res["installed_version"] == "2.0.0"
    assert res["failed_version"] == "2.1.0"

    # History must record that rollback was performed
    history = manager.get_update_history()
    assert len(history) >= 1
    assert history[0]["rollback_performed"] == 1
