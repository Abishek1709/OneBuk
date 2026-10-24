#!/usr/bin/env python3
"""
OneBuk Learning OS — Bare-Metal Appliance Packaging Orchestrator
Cross-platform utility (Windows / Linux / macOS) to audit, bundle, and generate
the bare-metal Raspberry Pi 4 OS image deployment package.
"""

import os
import sys
import tarfile
import hashlib
import argparse
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent

DEPLOY_REQUIRED_FILES = [
    ROOT_DIR / "deploy" / "systemd" / "onebuk-backend.service",
    ROOT_DIR / "deploy" / "systemd" / "onebuk-ollama.service",
    ROOT_DIR / "deploy" / "systemd" / "onebuk-kiosk.service",
    ROOT_DIR / "deploy" / "systemd" / "onebuk-watchdog.service",
    ROOT_DIR / "deploy" / "kiosk" / "kiosk.sh",
    ROOT_DIR / "deploy" / "config" / "config.txt",
    ROOT_DIR / "deploy" / "config" / "cmdline.txt",
    ROOT_DIR / "deploy" / "provision" / "setup_appliance.sh",
    ROOT_DIR / "deploy" / "provision" / "first_boot.sh",
    ROOT_DIR / "deploy" / "provision" / "watchdog.py",
    ROOT_DIR / "deploy" / "image_builder" / "build_onebuk_image.sh",
    ROOT_DIR / "requirements-pi.txt",
    ROOT_DIR / "DATABASE" / "onebuk.db",
    ROOT_DIR / "OneBuk" / "frontend" / "dist" / "index.html"
]

def audit_packaging():
    """Validates that all necessary appliance deployment files and assets exist."""
    print("=" * 60)
    print(" OneBuk Bare-Metal Appliance Deployment Audit")
    print("=" * 60)
    all_ok = True

    for p in DEPLOY_REQUIRED_FILES:
        rel = p.relative_to(ROOT_DIR)
        if p.exists():
            size_kb = p.stat().st_size / 1024.0
            print(f"  [OK]   {str(rel):<50} ({size_kb:.1f} KB)")
        else:
            print(f"  [MISS] {str(rel):<50} (MISSING)")
            all_ok = False

    print("-" * 60)
    if all_ok:
        print("  VERDICT: 100% Appliance Packaging Assets Present & Verified!")
    else:
        print("  VERDICT: Some assets are missing. Please generate missing components.")
    print("=" * 60)
    return all_ok

def create_appliance_payload(output_tar: Path):
    """Bundles the repository into a clean distribution payload for image injection."""
    print(f"\nCreating appliance payload tarball: {output_tar}...")
    output_tar.parent.mkdir(parents=True, exist_ok=True)

    exclude_dirs = {".git", "node_modules", "ai_env", "__pycache__", ".vscode", "dist_images"}
    exclude_exts = {".pyc", ".log", ".tmp"}

    with tarfile.open(output_tar, "w:gz") as tar:
        for item in ROOT_DIR.iterdir():
            if item.name in exclude_dirs:
                continue

            def filter_tar(tarinfo):
                for excl in exclude_dirs:
                    if f"/{excl}/" in tarinfo.name or tarinfo.name.endswith(f"/{excl}"):
                        return None
                for ext in exclude_exts:
                    if tarinfo.name.endswith(ext):
                        return None
                return tarinfo

            tar.add(item, arcname=f"onebuk/{item.name}", filter=filter_tar)

    size_mb = output_tar.stat().st_size / (1024.0 * 1024.0)
    sha256 = hashlib.sha256(output_tar.read_bytes()).hexdigest()
    print(f"Payload created: {size_mb:.2f} MB")
    print(f"SHA-256: {sha256}")
    (output_tar.with_suffix(".tar.gz.sha256")).write_text(sha256, encoding="utf-8")
    return output_tar

def main():
    parser = argparse.ArgumentParser(description="OneBuk Bare-Metal Appliance Packaging Tool")
    parser.add_argument("--audit", action="store_true", help="Audit deployment prerequisites")
    parser.add_argument("--bundle", action="store_true", help="Bundle repository into appliance tarball")
    parser.add_argument("--out", type=str, default="deploy/dist/onebuk_appliance_payload.tar.gz", help="Output payload path")

    args = parser.parse_args()

    if not args.audit and not args.bundle:
        # Default run both
        ok = audit_packaging()
        if ok:
            create_appliance_payload(ROOT_DIR / args.out)
    else:
        if args.audit:
            audit_packaging()
        if args.bundle:
            create_appliance_payload(ROOT_DIR / args.out)

if __name__ == "__main__":
    main()
