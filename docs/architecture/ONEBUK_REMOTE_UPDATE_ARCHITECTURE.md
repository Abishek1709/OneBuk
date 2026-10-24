# OneBuk / IAECLS — Remote Update Platform Architecture

**Specification Version:** 2.0.0  
**Target Appliance:** Raspberry Pi 4 Model B (8 GB RAM, 64-bit Raspberry Pi OS, 128 GB microSD, 7-inch DSI Touchscreen)  
**Security Standard:** Hardware-Pinned Ed25519 Asymmetric Signatures + SHA-256 Digest Verification  
**Persistence Engine:** SQLite 3.45+ in Write-Ahead Logging (WAL) Mode (`DATABASE/onebuk.db`)

---

## 1. Architectural Philosophy & Constraints

The OneBuk platform is an offline-first cognitive educational appliance designed for zero-connectivity environments, rural schools, and household desks. Unlike traditional cloud-tethered applications that rely on persistent remote internet connections or automated silent background updates, OneBuk enforces six immutable update principles:

1. **Owner-Initiated Verification:** Checking for updates (`POST /api/update/check`) is strictly read-only and never installs software automatically. Applying an update (`POST /api/update/apply`) requires explicit owner confirmation.
2. **Stable Channel Only:** Edge appliances run verified, battle-tested stable releases. Beta channels and fleet-wide automated rollouts are disabled.
3. **Cryptographic Ground Truth:** Every candidate update manifest is cryptographically verified against a pinned Ed25519 public key before any artifact is downloaded or staged.
4. **Digest Integrity Verification:** Every downloaded artifact tarball, package, or model asset is verified against a SHA-256 hex digest before decompression.
5. **Pre-Activation Snapshot & Atomic Rollback:** Prior to replacing executables or executing schema migrations, an atomic backup snapshot of `version.json` and `DATABASE/onebuk.db` is archived. If post-activation health checks fail, the engine triggers automated rollback without operator intervention.
6. **Student Cognitive State Inviolability:** Student profiles, mastery matrices, Bayesian belief maps, and learning evidence records are never deleted or corrupted during system updates.

---

## 2. Cryptographic Trust Model

```
                    ┌────────────────────────────┐
                    │ Engineering Release Server │
                    └─────────────┬──────────────┘
                                  │ Ed25519 Private Key
                                  ▼
                    ┌────────────────────────────┐
                    │ Canonical JSON Manifest    │
                    │   - Release ID & Version   │
                    │   - Category & Channel     │
                    │   - Artifact SHA-256 Hashes│
                    │   - Declarative Migrations │
                    │   - Digital Signature      │
                    └─────────────┬──────────────┘
                                  │ HTTP / USB (.pkg)
                                  ▼
                    ┌────────────────────────────┐
                    │ Local OneBuk Edge Device   │
                    │   - Pinned Ed25519 PubKey  │
                    │   - Verifies Canonical Sig │
                    └────────────────────────────┘
```

### 2.1 Canonical Byte Determinism
To prevent signature mismatch caused by JSON whitespace variations or key ordering across platforms, `backend/core/update_manifest.py` computes signatures strictly on canonical JSON bytes:
- Keys sorted alphabetically (`sort_keys=True`)
- Normalized compact delimiters (`separators=(',', ':')`)
- UTF-8 byte encoding
- Signature field omitted during canonical serialization

### 2.2 Pinned Hardware Trust
The appliance embeds the company root release public key in its hardware configuration or secure environment. Manifests signed by unrecognized keys are immediately rejected with status `VERIFICATION_FAILED`.

---

## 3. Durable Update State Machine

The update lifecycle is tracked durably in SQLite table `update_jobs` and transition log `update_events`. If power is unexpectedly cut during an update, the appliance inspects the job table on boot to identify interrupted jobs and initiate safe recovery.

```
       [IDLE]
         │
    (Check Action)
         ▼
    [CHECKING] ────► [OFFLINE] / [UP_TO_DATE] / [INCOMPATIBLE]
         │
    (Valid Candidate Found)
         ▼
 [UPDATE_AVAILABLE]
         │
    (Owner Clicks "Update Now")
         ▼
   [DOWNLOADING]
         │
    [VERIFYING] ──► (Hash Mismatch) ──┐
         │                            │
   [BACKING_UP]                       │
         │                            │
    [MIGRATING]                       │
         │                            ▼
   [ACTIVATING]               [ROLLING_BACK]
         │                            │
  [HEALTH_CHECK] ──► (Check Failed) ──┘
         │                            │
         ▼                            ▼
    [SUCCEEDED]                 [ROLLED_BACK]
```

### 3.1 State Transitions
- **`IDLE`**: Ready for user action.
- **`CHECKING`**: Querying release server, testing semantic version ordering, verifying Ed25519 signature, verifying disk space.
- **`UPDATE_AVAILABLE`**: Stable candidate validated; waiting for owner confirmation.
- **`DOWNLOADING`**: Staging release artifacts in `DATA/staging/job_<id>/`.
- **`VERIFYING`**: Computing 64KB block SHA-256 digests of staged files.
- **`BACKING_UP`**: Taking atomic SQLite backup via `src.backup(dst)` to `DATA/backups/snapshot_<id>/`.
- **`MIGRATING`**: Executing declarative schema updates in WAL mode.
- **`ACTIVATING`**: Updating `version.json` atomically.
- **`HEALTH_CHECK`**: Executing synthetic API and database probe.
- **`SUCCEEDED`**: Success recorded in `installed_release_history`; staging cleaned.
- **`ROLLING_BACK`**: Restoring previous database snapshot and `version.json`.
- **`ROLLED_BACK`**: System returned to previous stable release with full student state preserved.

---

## 4. Separation of Subsystems

To prevent full operating system reflashes for routine pedagogical updates, OneBuk isolates four distinct software layers:

| Subsystem | Storage Path | Update Mechanism | Rollback Method |
| :--- | :--- | :--- | :--- |
| **Application Core** | `OneBuk/backend`, `OneBuk/frontend/dist` | Staged tarball replacement | Directory snapshot restore |
| **Curriculum Content** | `DATA/knowledge_packs/*.pkg` | SQLite FTS5 table delta merge | Versioned pack rollback |
| **Model Weights** | `DATA/models/*.gguf` | Chunked hash verification & atomic symlink | Retain prior GGUF weight |
| **Cognitive Database** | `DATABASE/onebuk.db` | Forward schema migrations | SQLite online backup restore |

---

## 5. Security & Privacy Safeguards

- **Zero Outbound Data Leakage:** The update mechanism only performs HTTP GET requests to retrieve `release_manifest.json` and download signed artifacts. It never transmits learner telemetry, diagnostic fingerprints, or parent messages to external release servers.
- **Sneakernet USB Parity:** For fully air-gapped classrooms, the exact same Ed25519-signed update payload can be placed on a FAT32 USB thumb drive and ingested via the Update Engine interface.
