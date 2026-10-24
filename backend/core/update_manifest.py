"""
OneBuk / IAECLS — Remote Update Manifest & Cryptographic Signing
Implements Ed25519 signature generation and verification for stable release manifests.
"""

import json
import base64
import hashlib
from enum import Enum
from pathlib import Path
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

from cryptography.hazmat.primitives.asymmetric import ed25519
from cryptography.exceptions import InvalidSignature

# Canonical test public key (base64 encoded 32-byte Ed25519 public key)
# In production, this pinned key is embedded in firmware / readonly rootfs.
DEFAULT_PINNED_PUBLIC_KEY_B64 = "MCowBQYDK2VwAyEA9Z+z0p6VdY6XgV8zJmQ9z3zFwXQY0l2R8aB5cD6eF7g="


class UpdateCategory(str, Enum):
    APPLICATION = "application"
    LEARNING_CONTENT = "learning_content"
    MODEL = "model"
    OS = "os"


class UpdateChannel(str, Enum):
    STABLE = "stable"


class UpdateArtifact(BaseModel):
    name: str
    type: str  # e.g., "tar.gz", "pkg", "gguf", "json"
    url: str
    size_bytes: int
    sha256: str


class ReleaseManifest(BaseModel):
    release_id: str
    version: str
    channel: UpdateChannel = UpdateChannel.STABLE
    category: UpdateCategory = UpdateCategory.APPLICATION
    published_at: str
    min_supported_version: Optional[str] = "1.0.0"
    max_supported_version: Optional[str] = None
    supported_hardware: List[str] = Field(default_factory=lambda: ["pi4_arm64", "pi5_arm64", "x86_64"])
    required_disk_mb: int = 50
    artifacts: List[UpdateArtifact] = Field(default_factory=list)
    migrations: List[str] = Field(default_factory=list)
    release_notes: str = ""
    signature: Optional[str] = None  # Base64-encoded Ed25519 signature

    def canonical_bytes(self) -> bytes:
        """
        Produces canonical byte representation of the manifest excluding signature.
        Keys are sorted and spacing is normalized to ensure cryptographic determinism.
        """
        data = self.model_dump(exclude={"signature"})
        canonical_str = json.dumps(data, sort_keys=True, separators=(',', ':'))
        return canonical_str.encode('utf-8')

    def sign(self, private_key: ed25519.Ed25519PrivateKey) -> str:
        """Signs the manifest canonical bytes and sets the signature field."""
        raw_sig = private_key.sign(self.canonical_bytes())
        self.signature = base64.b64encode(raw_sig).decode('utf-8')
        return self.signature

    def verify_signature(self, public_key: ed25519.Ed25519PublicKey) -> bool:
        """Verifies the manifest signature against a trusted public key."""
        if not self.signature:
            return False
        try:
            sig_bytes = base64.b64decode(self.signature)
            public_key.verify(sig_bytes, self.canonical_bytes())
            return True
        except (InvalidSignature, Exception):
            return False


class ReleaseCryptoSigner:
    """Helper to generate and manage release signing keys."""

    @staticmethod
    def generate_keypair() -> tuple[ed25519.Ed25519PrivateKey, ed25519.Ed25519PublicKey]:
        priv = ed25519.Ed25519PrivateKey.generate()
        return priv, priv.public_key()

    @staticmethod
    def private_key_to_b64(priv: ed25519.Ed25519PrivateKey) -> str:
        from cryptography.hazmat.primitives import serialization
        raw = priv.private_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PrivateFormat.Raw,
            encryption_algorithm=serialization.NoEncryption()
        )
        return base64.b64encode(raw).decode('utf-8')

    @staticmethod
    def private_key_from_b64(b64_str: str) -> ed25519.Ed25519PrivateKey:
        raw = base64.b64decode(b64_str)
        return ed25519.Ed25519PrivateKey.from_private_bytes(raw)

    @staticmethod
    def public_key_to_b64(pub: ed25519.Ed25519PublicKey) -> str:
        from cryptography.hazmat.primitives import serialization
        raw = pub.public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw
        )
        return base64.b64encode(raw).decode('utf-8')

    @staticmethod
    def public_key_from_b64(b64_str: str) -> ed25519.Ed25519PublicKey:
        raw = base64.b64decode(b64_str)
        return ed25519.Ed25519PublicKey.from_public_bytes(raw)


def compute_file_sha256(file_path: Path) -> str:
    """Computes SHA-256 hex digest of file in 64KB blocks."""
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest().lower()


def verify_file_sha256(file_path: Path, expected_sha256: str) -> bool:
    """Computes SHA-256 of file in 64KB blocks and checks against expected hex string."""
    if not file_path.exists():
        return False
    return compute_file_sha256(file_path) == expected_sha256.lower()
