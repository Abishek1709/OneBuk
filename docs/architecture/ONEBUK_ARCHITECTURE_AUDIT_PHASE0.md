# OneBuk — Phase 0 Architecture Audit: Remote Update & Parent Portal Foundations

**Date:** 2026-10-19  
**Target Hardware:** Raspberry Pi 4 Model B (8 GB RAM, 64-bit Raspberry Pi OS Bookworm)  
**Target Runtime:** Python 3.12, FastAPI, SQLite WAL, React 18, Gemma 3 1B quantized locally  

---

## 1. Executive Summary

This architecture audit evaluates the existing OneBuk codebase to ground the implementation of the **Remote Update Platform**, the **LAN-only Parent Portal**, and the **On-Device Parent AI**.

All systems in OneBuk must strictly adhere to the project invariants:
1. **Offline & Edge-Native**: No dependencies on external cloud APIs; zero telemetry leakage.
2. **Canonical Persistence**: Unified database at `DATABASE/onebuk.db` in SQLite WAL mode.
3. **Evidence Authority**: The `StudentBrain` and `EvidenceEngine` remain the sole authoritative arbiters of student mastery. The Parent AI is strictly read-only.
4. **Stable Updates Only**: Updates are owner-initiated, signed cryptographically (Ed25519), transactionally backed up, and atomically applied with automated rollback.

---

## 2. Comprehensive Inventory of Existing Subsystems

### 2.1 Backend Framework & Entry Points
- **Primary Gateway**: `backend/main.py` initializes FastAPI (`OneBuk / IAECLS Cognitive API Gateway`).
- **Network Binding**: Default binding is `127.0.0.1:8000` for appliance mode, accessible over home LAN via `0.0.0.0:8000` or reverse proxy.
- **Lifespan Initialization**: Initializes `Governor` and `CoachService` during startup.
- **Frontend SPA Mount**: Mounts `/assets` from `OneBuk/frontend/dist/assets` and serves `dist/index.html` as the SPA fallback on unknown routes.

### 2.2 Existing Authentication & Multi-Student Profiles
- **Routes in `backend/main.py`**:
  - `GET /api/auth/profiles` — Lists registered learner profiles with mastery averages.
  - `POST /api/auth/select-profile` — Resumes student session, generates token (`tok_<hex>`).
  - `POST /api/auth/login` — Student name-based profile login.
  - `POST /api/auth/register` — Creates new student profile.
- **Limitation**: Currently student authentication is peer-to-peer / local station based without passwords or role-based access control. Parent authentication requires strong password hashing (bcrypt), secure session tokens, and strict per-student relationship binding.

### 2.3 Frontend Routes & Shell
- **Router Configuration**: `OneBuk/frontend/src/App.jsx` wraps routes in `<TopicProvider>` and `<ProtectedRoute>`.
- **Workstation Layout**: `features/workstation/WorkstationLayout.jsx` provides top `WorkstationNavbar` and bottom navigation tabs.
- **Existing Update Screen**: `features/f21_update_engine/UpdateEngine.jsx` mounted at `/system`.
- **Existing Parent Screen**: `features/f12_parent_window/ParentView.jsx` mounted at `/parent`.

### 2.4 Database & Schema Conventions
- **Canonical Database**: `DATABASE/onebuk.db` (SQLite 3).
- **WAL Concurrency**: All engines execute with `PRAGMA journal_mode = WAL` and `PRAGMA synchronous = NORMAL`.
- **Existing Tables (51 tables total)**:
  - Student & Learner State: `students`, `mastery`, `belief_map`, `learning_evidence`, `learning_sessions`, `learning_interactions`, `student_concept_state`.
  - Curriculum: `concepts`, `prerequisites`, `micro_skills`, `dynamic_nodes`, `dynamic_edges`, `topic_worlds`.
  - Content & RAG: `book_sources`, `book_chunks`, `ingest_jobs`.
  - Multi-Agent Village: `activity_registry`, `village_buildings`, `village_residents`, `village_resources`.
- **Missing Tables**: No tables exist for `update_releases`, `update_jobs`, `parent_accounts`, `parent_student_relationships`, `parent_sessions`, `parent_pairing_tokens`, `parent_conversations`, or `parent_messages`.

### 2.5 Local LLM & Model Lifecycle
- **Runtime**: Local Gemma 3 1B quantized (or llama.cpp / Ollama) via `OllamaModelProvider` in `backend/core/coach_service.py`.
- **Fallback**: Zero-latency deterministic semantic provider (`DeterministicSocraticProvider`).
- **Concurrency**: Single-stream execution clamped to 80–120 tokens per turn. Parent AI must reuse this single runtime and serialize requests to avoid exceeding the Pi 4's RAM budget.

### 2.6 Deployment & Service Management
- **Systemd Units**:
  - `deploy/systemd/onebuk-backend.service`: Runs uvicorn on port 8000.
  - `deploy/systemd/onebuk-ollama.service`: Runs local LLM daemon on port 11434.
  - `deploy/systemd/onebuk-kiosk.service`: Runs Wayland Cage kiosk.
  - `deploy/systemd/onebuk-watchdog.service`: Monitors SoC temperature and backend health.
- **Target Raspberry Pi Runner**: `scripts/pi_runner.py` configured for target Pi at `192.168.29.90`.

---

## 3. Component Mapping & Gap Analysis

| Target Capability | Existing Repository Component | Status | Required Changes |
| :--- | :--- | :---: | :--- |
| **Stable Update Client** | `features/f21_update_engine/routes.py` | Mock / Stub | Replace mock sneakernet with real `UpdateManager` (manifest verification, backup, staging, atomic activation, health check). |
| **Manifest Signing** | None | Missing | Implement Ed25519 signature generator and validator with pinned trusted public key. |
| **Update UI** | `features/f21_update_engine/UpdateEngine.jsx` | Static Mock | Rewire to `/api/update/*`, separate "Check for updates" and "Update now", real lifecycle progress. |
| **Parent Authentication** | None | Missing | Implement `parent_accounts`, bcrypt password hashing, secure session management, and CSRF/rate limiting. |
| **Student Pairing** | None | Missing | Implement high-entropy, single-use, 15-minute pairing tokens initiated by owner/student. |
| **Parent Dashboard** | `features/f12_parent_window/ParentView.jsx` | Hardcoded Elena mock | Replace with real evidence aggregations querying `learning_evidence`, `mastery`, `belief_map`, and session history. |
| **Parent AI Assistant** | None | Missing | Implement `ParentAIService` using existing `ModelProvider` with strict read-only prompt grounding. |
| **Parent Chat Isolation** | None | Missing | Store parent conversations in `parent_conversations` separate from student chats. |

---

## 4. Key Architectural Invariants for This Phase

1. **Zero Public Cloud Exposure**: Parent portal runs strictly on the local home network (`http://onebuk.local:8000/parent` or device IP). No cloud relays.
2. **Read-Only Parent AI**: Parent questions never emit learning evidence; parent chat never mutates student mastery or prerequisites.
3. **Owner-Controlled Updates**: Checking for updates never installs them. Installations require explicit user click.
4. **Non-Destructive Content Updates**: Content updates must never overwrite user-uploaded textbook PDFs or student annotations.
5. **Atomic Rollback**: If an update fails health checks or corrupts dependencies, the previous release is restored automatically.
