"""
OneBuk / IAECLS — Local Test Release Server Fixture
Provides mock company release service endpoints and Ed25519 signed manifests for automated testing.
"""

import io
import json
import tarfile
import hashlib
from typing import Dict, Any, Tuple
from pathlib import Path

from backend.core.update_manifest import (
    ReleaseManifest, UpdateArtifact, UpdateCategory, UpdateChannel,
    ReleaseCryptoSigner
)


class TestReleaseServerFixture:
    """
    Test fixture providing authentic Ed25519 signed manifests and artifacts
    for unit, integration, and end-to-end update lifecycle testing.
    """
    __test__ = False

    def __init__(self):
        self.priv_key, self.pub_key = ReleaseCryptoSigner.generate_keypair()
        self.pinned_public_key_b64 = ReleaseCryptoSigner.public_key_to_b64(self.pub_key)
        self.served_manifests: Dict[str, ReleaseManifest] = {}
        self.served_artifacts: Dict[str, bytes] = {}

    def create_stable_app_release(
        self,
        version: str = "2.1.0",
        release_id: str = "rel_2026_test_v21",
        release_notes: str = "Enhanced Socratic dialogue, updated circuit simulation solvers."
    ) -> Tuple[ReleaseManifest, Dict[str, Path]]:
        """Creates a verified signed stable release with mock artifact payload."""
        # Create a mock payload tarball in memory
        tar_buf = io.BytesIO()
        with tarfile.open(fileobj=tar_buf, mode="w:gz") as tar:
            info_data = json.dumps({"version": version, "name": "OneBuk Update Payload"}).encode('utf-8')
            tar_info = tarfile.TarInfo(name="update_info.json")
            tar_info.size = len(info_data)
            tar.addfile(tar_info, io.BytesIO(info_data))

        tar_bytes = tar_buf.getvalue()
        sha256 = hashlib.sha256(tar_bytes).hexdigest()
        art_name = f"onebuk_v{version.replace('.', '_')}.tar.gz"

        artifact = UpdateArtifact(
            name=art_name,
            type="tar.gz",
            url=f"http://127.0.0.1:8001/artifacts/{art_name}",
            size_bytes=len(tar_bytes),
            sha256=sha256
        )

        manifest = ReleaseManifest(
            release_id=release_id,
            version=version,
            channel=UpdateChannel.STABLE,
            category=UpdateCategory.APPLICATION,
            published_at="2026-10-19T12:00:00Z",
            min_supported_version="2.0.0",
            supported_hardware=["pi4_arm64", "x86_64"],
            required_disk_mb=25,
            artifacts=[artifact],
            migrations=["-- No migration needed for v2.1.0"],
            release_notes=release_notes
        )

        # Cryptographically sign the manifest
        manifest.sign(self.priv_key)

        # Store in served dictionary
        self.served_manifests["latest"] = manifest
        self.served_artifacts[art_name] = tar_bytes

        return manifest, {art_name: tar_bytes}

    def create_tampered_manifest(self, version: str = "2.1.0") -> ReleaseManifest:
        """Creates a manifest whose signature does not match its contents."""
        manifest, _ = self.create_stable_app_release(version=version)
        # Tamper with version after signing
        manifest.version = "2.9.9"
        return manifest

    def create_corrupted_artifact_release(self, version: str = "2.1.0") -> Tuple[ReleaseManifest, Dict[str, bytes]]:
        """Creates a signed manifest where the artifact byte checksum does not match."""
        manifest, art_map = self.create_stable_app_release(version=version)
        # Corrupt the artifact bytes
        for k in art_map:
            art_map[k] = art_map[k] + b"CORRUPTED_BYTES"
        return manifest, art_map
