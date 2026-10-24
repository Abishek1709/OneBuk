# OneBuk / IAECLS — Remote Update Platform Threat Model & Security Specification

**Document Version:** 2.0.0  
**Target Appliance:** Raspberry Pi 4 Model B (Embedded Educational Appliance)  
**Security Standard:** STRIDE Threat Classification + Ed25519 Cryptographic Assurance  

---

## 1. System Assets & Threat Surfaces

The update subsystem interacts with external network environments to fetch new stable releases. The primary protected assets are:

1. **System Integrity:** Ensuring only legitimate, company-authored binaries and scripts execute on the appliance.
2. **Student Data Privacy:** Ensuring student identity, mastery matrices, and learning transcripts are never leaked or uploaded.
3. **Data Availability & Resilience:** Guaranteeing that updates never brick the appliance or wipe local learning state.
4. **Local Hardware Resources:** Preventing disk exhaustion on the 128 GB microSD card.

---

## 2. STRIDE Threat Analysis & Mitigations

| Threat Category | Potential Attack Vector | Platform Countermeasure | Verification Status |
| :--- | :--- | :--- | :--- |
| **Spoofing** | Adversary impersonates release server or poisons DNS to serve counterfeit updates. | **Hardware-Pinned Ed25519 Verification:** Update manifests must be signed by the private key matching the local pinned public key. Unsigned or mis-signed manifests are rejected instantly. | Verified in `test_check_for_updates_tampered_signature_rejected` |
| **Tampering** | Man-in-the-Middle modifies payload bytes during download; or corrupted network transfer. | **Dual Cryptographic Check:** 1. Manifest canonical signature. 2. SHA-256 block hash verified per artifact before activation. Mismatch aborts immediately. | Verified in `test_apply_update_corrupted_artifact_rejected` |
| **Repudiation** | Operator or system cannot determine which release caused a failure or when rollback occurred. | **Durable Audit Trail:** All state transitions and rollback reasons recorded in SQLite tables `update_jobs`, `update_events`, and `installed_release_history`. | Verified in `test_apply_update_successful_lifecycle` |
| **Information Disclosure**| Device leaks student records or parent transcripts to update server during check. | **Zero Telemetry Transmit:** Update check is an HTTP GET request with standard User-Agent. Absolutely zero student records, tokens, or logs are uploaded. | Verified by architecture audit & network isolation |
| **Denial of Service** | Oversized update payload fills microSD card, crashing SQLite WAL logging. | **Pre-Flight Disk Margin Guard:** Updater checks available free space against `required_disk_mb + 100MB` safety buffer before starting download. | Verified in `check_for_updates` storage check |
| **Elevation of Privilege**| Malicious update payload injects shell commands or deletes student profiles. | **Declarative Migrations & Read-Only Rollbacks:** Database migrations are restricted to verified declarative SQL statements. Staging directory isolated from system binaries. | Verified in `UpdateManager` migration handler |

---

## 3. Failure Modes & Automated Recovery

### 3.1 Scenario: Corrupted Artifact Download
- **Detection:** Block-level SHA-256 calculation does not match manifest hash.
- **Action:** Staging files deleted immediately; job state set to `FAILED`. No changes applied to live application or database.

### 3.2 Scenario: Post-Activation Health Check Failure
- **Detection:** Synthetic API/DB health check returns False or throws an error.
- **Action:** Automated rollback triggered. Prior `version.json` and `DATABASE/onebuk.db` snapshot restored from `DATA/backups/snapshot_<id>/`. System returned to previous version with 100% data intact.

### 3.3 Scenario: Sudden Power Interruption During Update
- **Detection:** Unfinished job in `update_jobs` where state is in-flight (`MIGRATING`, `ACTIVATING`).
- **Action:** On startup, system detects uncompleted job and verifies file integrity. If degraded, restores the verified pre-install backup snapshot.
