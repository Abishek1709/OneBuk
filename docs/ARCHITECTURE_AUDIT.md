# ONEBUK / IAECLS — Comprehensive Architecture Audit (Phase 0)
**Document Version:** 1.0.0  
**Target Hardware:** Raspberry Pi 4 Model B (8GB RAM, Broadcom BCM2711 Quad-core Cortex-A72 @ 1.5GHz)  
**Status:** Baseline Established  

---

## 1. Executive Summary & Repository Reality

A deep-dive analysis of the repository reveals that **OneBuk / IAECLS is currently in a transitional split-state between two distinct generations of software**:

1. **Generation 1: The Root IAECLS System (Flask + Multi-DB + Electric Circuits Focus)**
   - Entry point: `app.py` (Flask 1,499 lines with ~35 HTTP endpoints)
   - Core engines: Located in `engine/` (51 Python modules) and `MLKgraph/`
   - Knowledge base: Static `DATA/electric_circuits_graph.json` and `MLKgraph/graphs/*.json`
   - Frontend: Flask Jinja templates (`templates/index.html`, `brain_map.html`, `knowledge_inspector.html`)
   - Data storage: Fragmented across `DATABASE/learning.db`, `DATABASE/database.db`, `ai_learning_engine/data/knowledge.db`, `ai_learning_engine/data/student.db`, and root `database.db`.

2. **Generation 2: The OneBuk OS Rewrite (`OneBuk/OneBuk/` — FastAPI + React + Spec Driven)**
   - Entry point: `OneBuk/OneBuk/backend/main.py` (FastAPI with ~18 feature routers: `f01` through `f20`)
   - Frontend: Modern React + Vite + Tailwind SPA in `OneBuk/OneBuk/frontend/`
   - Data storage: Single async database `backend/onebuk.db` via `aiosqlite`
   - Design specs: Backed by `ONEBUK_MASTER.md`, `ONEBUK_TECHNICAL_SPEC.md`, `ONEBUK_SMART_GRAPH.md`
   - **Crucial finding:** In this Generation 2 rewrite, the deep cognitive modeling from Gen 1 (`time_aware_bkt.py`, `student_model.py` micro-skills) was largely replaced by a stubbed `mastery_tracker.py` that stores a single scalar float (`level: float`), and many `f01`–`f20` routers are shells with mock responses.

3. **Accidental Artifacts & Polluted Git History:**
   - A Windows virtual environment `ai_env/` (762 files) hardcoded to a developer's local machine (`C:\Users\abish\...`) was committed to Git.
   - Over 320 compiled `.pyc` files in `__pycache__` directories are tracked in version control.
   - `requirements.txt` contains 127 packages (~4GB uncompressed footprint), including heavy unneeded dependencies like `torch`, `torchvision`, `torch_geometric`, `opencv-python`, `transformers`, `spacy`, `asyncpg`, `redis`, and `alembic`.

---

## 2. Component-by-Component Architectural Inventory

### 2.1 The Knowledge Backbone (`MLKgraph/`, `DATA/`, `backend/core/knowledge_graph.py`)
- **What Exists:**
  - `MultiLayerGraph` (`MLKgraph/graph_engine/graph_engine.py`): Supports layered concept structures (concepts, formulas, experiments, misconceptions).
  - NetworkX directed acyclic graphs: `ConceptGraph` in `OneBuk/OneBuk/backend/core/knowledge_graph.py` models prerequisites ($A \to B$) and computes topological unlocks when prerequisite mastery $\ge 0.6$.
  - Dynamic graphs: Generated from textbook PDFs via `ai_learning_engine/` and cached in `DATA/cache_*.json` and `DATA/dynamic_graph.json`.
- **Architectural Strength:** The graph-based prerequisite topology is sound, mathematical, and lightweight. NetworkX operations take $<1$ms and consume $<10$MB RAM.

### 2.2 Student Brain & Cognitive Modeling
- **What Exists:**
  - **Time-Aware BKT** (`engine/time_aware_bkt.py`): Models knowledge strength $P(L_t)$, guess $P(G)$, slip $P(S)$, and transition $P(T)$ with exponential forgetting curves:
    $$S_t = S_0 \cdot e^{-\lambda \cdot \Delta t}$$
  - **Cognitive Digital Twin** (`engine/student_model.py`): Maps specific misconception types to micro-skills (e.g., `inverse_relation_error` $\to$ `resistance_relation` $-0.20$), triggering automated **Jump-Backs** to prerequisite nodes when micro-skill score drops below $0.3$.
  - **TG-NKT GNN** (`engine/tgnkt_model.py`): A 2-layer GraphSAGE PyTorch neural network.
    - *Critical Audit Finding:* The GNN has **no trained weights** and **no training checkpoint**. It initializes random weights in memory and overwrites the BKT student state with random numbers! It imports heavy PyTorch packages which freeze the Pi.
  - **Student Cognitive Model** (`MLKgraph/teaching/student_cognitive_model.py`): An independent cognitive tracker estimating clarity score, learning velocity, and confusion matrices, saving to a local JSON file (`student_profiles.json`).
- **Architectural Strength:** The mathematical combination of **Time-Aware BKT + Deterministic Micro-Skill Diagnostics + Prerequisite Jump-Back** is exceptionally strong and fully operable without heavy neural networks.

### 2.3 Diagnostic & Misconception Engine (`MLKgraph/misconceptions/`, `engine/mistake_engine.py`)
- **What Exists:**
  - `MisconceptionEngine`: Analyzes student answers against known linguistic patterns and error catalogs (`misconception_rules.py`).
  - Distinguishes between calculation errors, formula confusion, sign confusion, and fundamental physical inversions.
  - Generates diagnostic signals consumed by the teaching arbitrator.
- **Architectural Strength:** Deterministic, fast, explainable, and zero-GPU/zero-LLM overhead.

### 2.4 AI Coach / Companion (`engine/companion_model.py`, `MLKgraph/teaching/`, `engine/tutoring_core.py`)
- **What Exists:**
  - **CompanionBrain** (`engine/companion_model.py`): A "Mirror Model" tracking its own pedagogical mastery per concept. Its mastery grows when the student succeeds or when a student doubt is resolved.
  - **TeachingEngine & Decision Arbitrator** (`MLKgraph/teaching/`): Pure deterministic Socratic tutor. Evaluates student hesitation, repeated failures, and cognitive load to choose pedagogical strategies (`RETEACH_PREREQUISITE`, `TARGETED_EXPLANATION`, `PROGRESSIVE_HINT_CHAIN`, `ANALOGY`, `CONTRASTIVE_LEARNING`).
  - **TutoringCore** (`engine/tutoring_core.py`): Per-turn LLM loop that executes 2-3 sequential LLM inference calls per turn (`interpret` $\to$ `tutor` $\to$ `readiness_check`).
- **Architectural Bottleneck:** Generating 3 sequential LLM passes per turn on a Raspberry Pi 4 CPU causes a 2-3 minute latency per chat message.

### 2.5 Simulation Engine (`engine/simulation_engine.py`, `engine/simulation_schema.py`)
- **What Exists:**
  - `SimulationEngine`: Physics engine for DC circuits. Evaluates user-placed components (batteries, resistors, wires) against target current ($I = V/R$).
  - Maps physical errors (`no_power_source`, `short_circuit`, `insufficient_resistance`, `excessive_resistance`) to pedagogical explanations.
- **Architectural Limitation:** It currently only performs basic series resistor summation ($R_{eq} = \sum R_i$). Parallel branch calculations ($1/R_{eq} = \sum 1/R_i$) and Kirchhoff's Laws are stubbed or missing.

### 2.6 Hardware Bridge & Ambient Observer (`engine/hardware_bridge.py`, `engine/observer_service.py`)
- **What Exists:**
  - `HardwareBridge`: Interacts with Raspberry Pi GPIO (BCM mode, pins 17 and 27) with graceful fallback to `VIRTUAL` mode on non-Pi environments.
  - `AmbientObserver`: Daemon background thread polling GPIO continuity every 2 seconds, logging state changes into an event queue.
- **Architectural Strength:** Clean abstraction; fails gracefully to simulation when physical hardware is detached.

### 2.7 Ingestion Pipeline (`ai_learning_engine/`)
- **What Exists:**
  - Ingests textbook PDFs, chunks text using PyMuPDF, extracts concepts and formulas via Gemma 3 1B prompts, and builds dynamic JSON dependency graphs.
- **Status:** Functional for offline content generation, but high memory usage during PDF chunking and LLM generation passes.

---

## 3. Data Flow Diagram: Current vs. Target

### Current Fragmentation
```text
Student Action
    ├──> app.py (Flask)
    ├──> time_aware_bkt.py  ──> writes to DATABASE/learning.db (student_node_state)
    ├──> tgnkt_model.py     ──> OVERWRITES with random GNN numbers!
    ├──> student_model.py   ──> writes to DATABASE/learning.db (student_micro_understandings)
    ├──> companion_model.py ──> writes to ai_learning_engine/data/student.db
    ├──> cognitive_model.py ──> writes to student_profiles.json
    └──> tutoring_core.py   ──> 3x LLM calls (latency spike)
```

### Unified Target Architecture (Pi-First Engineered)
```text
                         LEARNER INTERACTION
                                 │
                                 ▼
                         SHARED EVENT BUS
                                 │
                                 ▼
                             GOVERNOR
                                 │
     ┌───────────────────────────┼───────────────────────────┐
     ▼                           ▼                           ▼
EVIDENCE ENGINE            KNOWLEDGE GRAPH            RESOURCE MONITOR
(Evaluates signals)     (Prerequisite DAG)         (Tracks RAM, CPU, Temp)
     │                           │                           │
     ▼                           │                           │
STUDENT BRAIN (Single DB)        │                           │
- Time-Aware BKT                 │                           │
- Micro-Skill Tracker            │                           │
- Prerequisite Jump-Back         │                           │
     │                           │                           │
     └───────────────────────────┼───────────────────────────┘
                                 │
                                 ▼
                     PEDAGOGICAL ARBITRATOR
                     (Selects next intervention)
                                 │
          ┌──────────────────────┼──────────────────────┐
          ▼                      ▼                      ▼
      SOCRATIC COACH         QUESTION              SIMULATION
    (Single LLM or          GENERATOR             (DC Circuit
     Deterministic)                           Kirchhoff Engine)
```
