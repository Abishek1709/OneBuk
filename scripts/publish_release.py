#!/usr/bin/env python3
"""
OneBuk / IAECLS — Release Packager & Cryptographic Signer CLI
Generates signed release manifests and packages artifacts with SHA-256 checksums
and Ed25519 digital signatures.
"""

import os
import sys
import argparse
import json
import tarfile
import hashlib
from typing import Optional, Dict, Any, List
from pathlib import Path
from datetime import datetime, timezone

# Ensure project root is in python path
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.core.update_manifest import (
    ReleaseManifest, UpdateArtifact, UpdateCategory, UpdateChannel,
    ReleaseCryptoSigner, compute_file_sha256
)


def create_tarball(source_dir: Path, output_tar: Path) -> int:
    """Creates a compressed tar.gz archive from a directory."""
    with tarfile.open(output_tar, "w:gz") as tar:
        for item in source_dir.iterdir():
            tar.add(item, arcname=item.name)
    return output_tar.stat().st_size


def package_and_sign_release(
    version: str,
    release_notes: str,
    channel: str = "stable",
    category: str = "application",
    min_version: str = "2.0.0",
    artifacts_dir: Optional[Path] = None,
    output_dir: Optional[Path] = None,
    private_key_b64: Optional[str] = None
) -> Dict[str, Any]:
    """
    Builds release bundle, computes SHA256 checksums, and signs manifest.
    """
    out_dir = output_dir or (ROOT_DIR / "DATA" / "releases" / f"v{version}")
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Prepare Keypair
    if private_key_b64:
        priv_key = ReleaseCryptoSigner.private_key_from_b64(private_key_b64)
        pub_key = priv_key.public_key()
    else:
        priv_key, pub_key = ReleaseCryptoSigner.generate_keypair()
        key_file = out_dir / "signing_keys.json"
        key_file.write_text(json.dumps({
            "private_key_b64": ReleaseCryptoSigner.private_key_to_b64(priv_key),
            "public_key_b64": ReleaseCryptoSigner.public_key_to_b64(pub_key),
            "created_at": datetime.now(timezone.utc).isoformat()
        }, indent=2), encoding="utf-8")
        print(f"[Signer] Generated new keypair. Public key: {ReleaseCryptoSigner.public_key_to_b64(pub_key)}")

    # 2. Package Artifacts
    artifacts: List[UpdateArtifact] = []
    if artifacts_dir and artifacts_dir.exists():
        for item in artifacts_dir.iterdir():
            if item.is_file():
                dest_file = out_dir / item.name
                if item != dest_file:
                    dest_file.write_bytes(item.read_bytes())
                sha = compute_file_sha256(dest_file)
                size_b = dest_file.stat().st_size
                artifacts.append(UpdateArtifact(
                    name=item.name,
                    type=item.suffix.lstrip(".") or "bin",
                    url=f"/artifacts/{item.name}",
                    size_bytes=size_b,
                    sha256=sha
                ))
    else:
        # Create a sample payload tarball if no artifacts_dir given
        dummy_content = out_dir / "update_payload.txt"
        dummy_content.write_text(f"OneBuk Release {version}\nBuilt at {datetime.now(timezone.utc).isoformat()}\n", encoding="utf-8")
        tar_path = out_dir / f"onebuk_v{version.replace('.', '_')}.tar.gz"
        with tarfile.open(tar_path, "w:gz") as tar:
            tar.add(dummy_content, arcname="update_payload.txt")
        dummy_content.unlink(missing_ok=True)
        
        sha = compute_file_sha256(tar_path)
        artifacts.append(UpdateArtifact(
            name=tar_path.name,
            type="tar.gz",
            url=f"/artifacts/{tar_path.name}",
            size_bytes=tar_path.stat().st_size,
            sha256=sha
        ))

    # 3. Create Manifest
    release_id = f"rel_{version.replace('.', '_')}_{datetime.now(timezone.utc).strftime('%Y%m%d')}"
    manifest = ReleaseManifest(
        release_id=release_id,
        version=version,
        channel=UpdateChannel(channel),
        category=UpdateCategory(category),
        published_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        min_supported_version=min_version,
        required_disk_mb=50,
        release_notes=release_notes,
        artifacts=artifacts,
        migrations=[]
    )

    # 4. Sign Manifest
    manifest.sign(priv_key)

    # 5. Verify Signature Integrity
    if not manifest.verify_signature(pub_key):
        raise RuntimeError("Signature verification failed immediately after signing!")

    # 6. Save Manifest JSON
    manifest_path = out_dir / "release_manifest.json"
    manifest_dict = manifest.model_dump()
    manifest_path.write_text(json.dumps(manifest_dict, indent=2), encoding="utf-8")

    print(f"\n[ReleasePackager] Release {version} ({channel}) packaged successfully!")
    print(f"  Release ID: {release_id}")
    print(f"  Manifest:   {manifest_path}")
    print(f"  Artifacts:  {len(artifacts)} files")
    print(f"  Public Key: {ReleaseCryptoSigner.public_key_to_b64(pub_key)}")
    return manifest_dict


def main():
    parser = argparse.ArgumentParser(description="OneBuk Release Packager & Signer")
    parser.add_argument("--version", required=True, help="Release version (e.g. 2.1.0)")
    parser.add_argument("--notes", default="General stability and educational updates.", help="Release notes")
    parser.add_argument("--channel", default="stable", choices=["stable"], help="Release channel (stable only)")
    parser.add_argument("--category", default="application", choices=["application", "content", "full", "security"])
    parser.add_argument("--min-version", default="2.0.0", help="Minimum supported current version")
    parser.add_argument("--artifacts-dir", type=Path, default=None, help="Directory containing artifact files")
    parser.add_argument("--output-dir", type=Path, default=None, help="Output directory")
    parser.add_argument("--private-key", default=None, help="Ed25519 private key in base64")

    args = parser.parse_args()
    package_and_sign_release(
        version=args.version,
        release_notes=args.notes,
        channel=args.channel,
        category=args.category,
        min_version=args.min_version,
        artifacts_dir=args.artifacts_dir,
        output_dir=args.output_dir,
        private_key_b64=args.private_key
    )


if __name__ == "__main__":
    main()
