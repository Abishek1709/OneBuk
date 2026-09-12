# ONEBUK / IAECLS — Technical Debt & Codebase Audit (Phase 0)
**Document Version:** 1.0.0  
**Status:** Actionable Findings  

---

## 1. Critical Architectural Debt

### 🔴 1.1 Dual-Codebase Bifurcation (Root Flask vs. `OneBuk/OneBuk` FastAPI)
- **The Issue:** The repository contains two parallel, unintegrated software stacks:
  - *Stack A (Root):* Flask-based monolith (`app.py`), rich cognitive engines (`time_aware_bkt.py`, `student_model.py`, `MLKgraph/teaching/teaching_engine.py`), but fragmented across 5 SQLite databases.
  - *Stack B (`OneBuk/OneBuk`):* Modern FastAPI backend + React Vite frontend, but with cognitive intelligence stripped down to a single float (`level` in `mastery_tracker.py`) and speculative shell routers (`f01`–`f20`).
- **Remedy:** Consolidate onto a single, clean backend architecture. Transplant the deep cognitive engines from Stack A into the modern API and pipeline of Stack B, unifying the database schema.

---

### 🔴 1.2 Untrained Neural Network Overwriting Valid BKT State (`engine/tgnkt_model.py`)
- **The Issue:** `run_tgnkt_inference()` initializes a 2-layer GraphSAGE network with **random PyTorch weights** (no trained checkpoint exists). On every single question attempt, this random network forward pass executes and **overwrites** the calculated Bayesian Knowledge Tracing scores (`p_learned`, `M_t`) in the SQLite database with random noise!
- **Additional Cost:** Requires `torch==2.12.0` and `torch-geometric==2.7.0` (~750MB RAM on Raspberry Pi).
- **Remedy:** Replace the untrained GNN with an **analytical, deterministic Graph Propagation algorithm** using NetworkX that computes prerequisite risk and knowledge decay in $<2$ milliseconds with $0$MB neural overhead.

---

### 🔴 1.3 Database Fragmentation & Inconsistent Schema Paths
- **The Issue:** State is scattered across at least 5 different SQLite files:
  1. `DATABASE/learning.db` (Student states, BKT, attempts)
  2. `DATABASE/database.db` (Legacy mistakes)
  3. `ai_learning_engine/data/knowledge.db` (Ingested MCQs)
  4. `ai_learning_engine/data/student.db` (Companion state)
  5. `OneBuk/OneBuk/backend/onebuk.db` (FastAPI user accounts & simple mastery)
  6. Hardcoded path in `scratch/check_database.py`: `c:\Users\abish\OneDrive\Desktop\Offline_Ai\database.db`
- **Remedy:** Unify all tables into a single normalized SQLite database (`DATABASE/onebuk.db`) with clear foreign key constraints and WAL mode enabled.

---

### 🟡 1.4 Git Repository Contamination (Committed `ai_env` & `__pycache__`)
- **The Issue:**
  - 762 files belonging to a developer's Windows virtual environment (`ai_env/`) were committed to Git. The environment contains hardcoded pointers to `C:\Users\abish\...` and cannot run on other machines or Raspberry Pi.
  - 322 compiled `.pyc` files are committed into the repository.
- **Remedy:**
  1. Add `ai_env/` and all virtualenv variants to `.gitignore`.
  2. Remove `ai_env/` and `__pycache__` from git tracking via `git rm -r --cached`.

---

### 🟡 1.5 Bloated & Unused Dependencies in `requirements.txt`
- **The Issue:** `requirements.txt` has 127 packages (~4GB on disk). Many packages have zero references in the codebase:
  - `opencv-python` (0 usages)
  - `torchvision` (0 usages)
  - `redis` (0 usages)
  - `asyncpg` (0 usages)
  - `alembic` (0 usages)
  - `paramiko` (0 usages)
  - `torch` & `torch-geometric` (only used by the untrained GNN)
- **Remedy:** Create a lean, optimized `requirements-pi.txt` containing only the true runtime dependencies:
  - `fastapi`, `uvicorn`, `aiosqlite`, `networkx`, `pydantic`, `llama-cpp-python`, `numpy`, `PyMuPDF`, `jinja2`.

---

### 🟡 1.6 Sequential LLM Latency Spike in `TutoringCore`
- **The Issue:** `TutoringCore.process_turn()` performs:
  1. LLM call to interpret student response and update text narrative (~300 tokens)
  2. LLM call to generate tutor response (~150 tokens)
  3. LLM call to check readiness (~150 tokens)
  - Total: 3 sequential LLM passes per message $\implies$ **75–120 seconds latency on a Pi 4 CPU**!
- **Remedy:** 
  - Use deterministic rule checks for readiness and interpretation.
  - Make exactly **one single streaming LLM call** per turn for conversational response.

---

### 🟡 1.7 Oversimplified Circuit Simulation
- **The Issue:** `SimulationEngine` only sums resistors in series: `r_total += comp.value`. It cannot calculate parallel circuits, branch currents, or Kirchhoff’s Laws, even though the knowledge graph includes Parallel Circuits (`EC_07`).
- **Remedy:** Implement a standard nodal analysis solver for DC circuits (Modified Nodal Analysis - MNA) using basic NumPy or pure Python linear equations ($Ax = b$), enabling full series-parallel simulation.

---

### 🟡 1.8 Hardcoded Prerequisite Lookups in `StudentBrainModel`
- **The Issue:** In `engine/student_model.py`, `PREREQUISITE_MAP` hardcodes Electric Circuit nodes:
  `{"resistance_relation": "EC_04", "charge_physics": "EC_01"}`
  If a student learns any other chapter or subject from a PDF, jump-backs fail completely.
- **Remedy:** Query the dynamic `ConceptGraph` DAG in memory to determine immediate or deepest unmastered prerequisites.
