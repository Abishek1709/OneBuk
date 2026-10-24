# OneBuk — Unified System Architecture Specification

## 1. Executive Overview

**OneBuk** (Intelligent Autonomous Educational Cognitive & Learning System — IAECLS) is an offline-first, edge-native intelligent learning operating system designed to run on resource-constrained hardware (Raspberry Pi 4 8GB) as well as modern workstations. 

The core thesis of OneBuk is that learning is neither purely passive reading nor purely conversational question-answering. Instead, OneBuk synthesizes three interconnected engineering pillars into a unified, topic-aware learning environment:
1. **The Conversation Engine**: Real-time natural dialogue, multi-turn reference resolution, adaptive Socratic teaching, and emotional scaffolding.
2. **The Simulation & Activity Engine**: Formal 5-layer interactive learning runtimes, dynamic sandboxes, and evidence-emitting activities.
3. **The 23-App Ecosystem & Village**: 23 cohesive learning workstations backed by an autonomous background agent village and an interactive 2.5D village simulation.

```mermaid
graph TD
    Client[Learner Workstation / Bramble Companion Shell]
    Gateway[FastAPI Gateway :8000]
    
    subgraph Pillar 1: Conversation Engine
        Gov[Conversational Governor]
        RefRes[Reference Resolver]
        RepSwitch[Representation Switcher]
        SocShield[Socratic Shield vs Direct Answer]
        Coach[Fast Deterministic / Gemma 3 1B Streamer]
    end

    subgraph Pillar 2: Simulation & Activity Engine
        ActReg[Activity Runtime Registry]
        ActSpec[ActivitySpecification Contract]
        EvidCont[EvidenceContract & Metric Gates]
        SimEngines[Domain Engines: Circuits, Optics, Magnetism, Kinetics]
    end

    subgraph Pillar 3: Village Production & OS
        VillageHub[Village Hub & Telemetry Bus]
        PriorityQueue[Bounded P0-P4 Priority Queue]
        GenWorker[Gemma 3 1B Background Synthesis]
        ValGate[Deterministic Physical Validation Gate]
    end

    subgraph Core Shared State & Storage
        CanonicalDB[(DATABASE/onebuk.db - WAL Mode)]
        PkgStore[(DATA/knowledge_packs/*.pkg - FTS5 + Vectors)]
        Brain[Student Brain: BKT + Multidimensional Twin]
    end

    Client -->|SSE / REST / WebSockets| Gateway
    Gateway --> Gov
    Gateway --> ActReg
    Gateway --> VillageHub

    Gov --> RefRes
    Gov --> RepSwitch
    Gov --> SocShield
    Gov --> Coach
    Gov --> Brain

    ActReg --> ActSpec
    ActReg --> EvidCont
    ActReg --> SimEngines

    VillageHub --> PriorityQueue
    PriorityQueue --> GenWorker
    GenWorker --> ValGate
    ValGate --> ActReg

    Brain --> CanonicalDB
    Gov --> PkgStore
    SimEngines --> EvidCont
    EvidCont --> Brain
```

---

## 2. Global Architectural Invariants

1. **Zero Cloud Invariant**: All LLM inference (Gemma 3 1B quantized via Ollama or llama-cpp), RAG vector search, symbolic physics solving, and database operations execute 100% locally on the device with zero outbound network calls.
2. **Deterministic Fast Path (<15ms)**: Every cognitive and instructional turn has a deterministic, sub-15ms fallback path that guarantees instant responsiveness even if the local neural model is throttled or offline.
3. **Database Unification**: All modules, services, tests, and workers bind exclusively to `DATABASE/onebuk.db` in SQLite WAL mode. No duplicate or divergent database paths exist.
4. **Autonomous Evidence Pipeline**: Every interaction across all 23 apps emits structured evidence frames conforming to `EvidenceContract`, updating the multidimensional `StudentBrain` (Knowledge Tracing, misconception belief, cognitive load).
5. **Universal Active Topic Propagation**: Changing the active curricular topic anywhere in the system atomically cascades across all 23 apps, priming the Conversation Engine, loading relevant simulation engines, and directing Village background workers.

---

## 3. Pillar Interconnections

### 3.1 Conversation Engine to Simulation Engine Handshake
When a student asks *"can you show me how it bends?"* or *"what happens if I increase the resistance?"*, the Conversation Engine's `ReferenceResolver` resolves `"it"` to the active optical ray or circuit concept, activates `RepresentationSwitcher` (progressing from Analogy to Interactive Simulation), and emits an `ORCHESTRATE_SIMULATION` action event. The client transitions seamlessly into the interactive lab with pre-configured parameters.

### 3.2 Simulation Engine to Student Brain Evidence Loop
When the student manipulates sliders or runs circuit probes, the domain engine validates physical laws (MNA equations, Snell's law, Lorentz force equations) and streams evidence items:
```json
{
  "student_id": 1,
  "concept_id": "EC_05",
  "evidence_type": "SIMULATION_OBSERVATION",
  "metrics": { "variable_manipulated": "R", "observed_law_adherence": 1.0 },
  "confidence": 0.85
}
```
The evidence engine updates Bayesian Knowledge Tracing priors and dampens misconception beliefs.

### 3.3 Village Background Production to Activity Registry
When a student opens a newly ingested textbook topic where no pre-built simulation exists, the topic context triggers `POST /api/village/request`. The Village Planner schedules a P1 production job. When the student is actively typing in the chat, the job is throttled to preserve CPU cores for conversational inference. Upon completion and validation through the `ValidationGate`, the activity is deposited into `ActivityRegistry` with status `READY`, updating the navbar badge.

---

## 4. Hardware Resource Budget (Raspberry Pi 4 8GB)

| Component | RAM Budget | Target Latency | Throttling Policy |
| :--- | :--- | :--- | :--- |
| **Gemma 3 1B (q4_k_m)** | 1,450 MB | 18–35 tok/s (prefill 120ms) | Idle during Village CPU spikes |
| **FastAPI Backend + SQLite WAL** | 180 MB | < 8 ms response | Always pinned |
| **MNA / Symbolic Physics Solvers** | 45 MB | < 2 ms execution | Pure numpy / math routines |
| **Village Background Workers** | 220 MB | Batch jobs | Yields CPU when chat is active |
| **Chromium Frontend / React UI** | 650 MB | 60 FPS UI | Hardware accelerated Canvas 2D |
| **Total System Footprint** | **~2.55 GB** | **Sub-second loop** | **> 5.4 GB RAM headroom on Pi 4** |

---

## 5. Security, Multi-Tenancy & Integrity

- **Isolated Student Profiles**: SQLite foreign keys partition student state strictly by `student_id`. Learner session history, belief maps, and mastery logs cannot cross student boundaries.
- **Socratic Defense**: The system detects prompt injections and direct answer requests (`"just tell me the answer"`, `"solve this for me"`), enforcing the pedagogical scaffold ladder without revealing raw solutions prematurely.
- **WAL Concurrency**: Synchronous `PRAGMA journal_mode=WAL`, `PRAGMA synchronous=NORMAL`, and busy timeout of 5000ms guarantee zero table lock conflicts across simultaneous FastAPI workers, background village agents, and test runners.
