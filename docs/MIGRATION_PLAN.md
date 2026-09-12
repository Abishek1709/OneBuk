# ONEBUK / IAECLS — Migration Plan & Component Mapping (Phase 0.5)
**Document Version:** 1.0.0  
**Status:** Approved Migration Blueprint  
**Target Hardware:** Raspberry Pi 4 Model B (8GB RAM)  

---

## 1. Migration Strategy: "Transplant Intelligence into Modern Chassis"

1. **Retain the Cognitive Core:** All mathematically sound algorithms from Gen 1 (`time_aware_bkt.py`, `student_model.py`, `MLKgraph/teaching/teaching_engine.py`, `hardware_bridge.py`) are preserved and adapted to the unified database.
2. **Adopt the Modern Chassis:** FastAPI (`OneBuk/OneBuk/backend`) and the React/Vite frontend (`OneBuk/OneBuk/frontend`) become the single production service.
3. **Purge the Corrupted & Bloated:** The untrained neural model (`tgnkt_model.py`), tracked virtual environment (`ai_env/`), committed `.pyc` files, and 70+ unused pip packages are permanently excised.

---

## 2. Component Migration Mapping Table

| Current Component | Target Component | Action | Reason | Risk | Required Test |
|---|---|---|---|---|---|
| `engine/time_aware_bkt.py` | `backend/core/bkt_engine.py` | **ADAPT** | Math is sound; needs integration with canonical SQLite schema. | Minor formula discrepancy | `test_bkt_updates()` |
| `engine/tgnkt_model.py` | `backend/core/graph_risk.py` | **REPLACE** | Untrained GNN overwrites BKT with random noise. Replaced with analytical NetworkX DAG risk propagation. | None (improves stability) | `test_dag_risk_propagation()` |
| `engine/student_model.py` | `backend/core/student_brain.py` | **ADAPT** | Replace hardcoded `PREREQUISITE_MAP` with dynamic DAG traversal. | Graph lookup failure | `test_jump_back_dynamic()` |
| `MLKgraph/teaching/teaching_engine.py` | `backend/core/pedagogy_engine.py` | **RETAIN & ADAPT** | Deterministic Socratic arbitrator with cognitive load and hesitation tracking is production-ready. | Event bus format mismatch | `test_pedagogical_arbitration()` |
| `engine/tutoring_core.py` | `backend/core/coach_service.py` | **REPLACE** | 3 sequential LLM calls per turn cause 90s latency. Replace with single streaming prompt. | Prompt engineering quality | `test_coach_single_pass_stream()` |
| `engine/simulation_engine.py` | `backend/core/simulation_engine.py` | **REPLACE** | Current engine only sums resistors in series. Replace with Modified Nodal Analysis (MNA) solver for series-parallel & Kirchhoff laws. | Division by zero on shorts | `test_mna_circuit_solver()` |
| `engine/hardware_bridge.py` | `backend/core/hardware_bridge.py` | **RETAIN** | Clean GPIO/virtual abstraction with graceful fallback. | None | `test_hardware_virtual_toggle()` |
| `app.py` (Flask monolith) | `backend/main.py` (FastAPI) | **MIGRATE** | Eliminate dual-backend split. Mount React frontend build on FastAPI. | Endpoint URL drift | `test_api_contract_routes()` |
| 5 Fragmented SQLite DBs | `DATABASE/onebuk.db` | **CONSOLIDATE** | Unify state into a single normalized database with WAL mode enabled. | Schema migration bug | `test_db_migration_integrity()` |
| `ai_env/` (Committed virtualenv) | Removed from Git | **DELETE FROM GIT** | 762 files hardcoded to developer's PC breaking clones. | None | `git status -s` |
| `__pycache__` (322 files) | Removed from Git | **DELETE FROM GIT** | Bytecode pollution in repository. | None | `git status -s` |
| `requirements.txt` (127 packages) | `requirements-pi.txt` (14 packages) | **PRUNE** | Remove PyTorch, Torch Geometric, OpenCV, Redis, Asyncpg, Alembic. | Missing sub-package | `test_clean_venv_startup()` |

---

## 3. Step-by-Step Migration Sequence

```text
STEP 1: GIT & DEPENDENCY PURGE
  ├── Update .gitignore (ai_env/, *.pyc, database.db)
  ├── git rm -r --cached ai_env
  ├── git rm -r --cached (all __pycache__ files)
  └── Create lean requirements-pi.txt

STEP 2: DATABASE CANONICALIZATION
  ├── Execute DATABASE_SCHEMA.sql -> creates DATABASE/onebuk.db
  └── Seed core concepts from DATA/electric_circuits_graph.json

STEP 3: COGNITIVE ENGINE TRANSPLANT
  ├── Extract Time-Aware BKT (disconnect tgnkt_model.py)
  ├── Extract Student Brain & Micro-Skills (connect to NetworkX DAG)
  ├── Extract Teaching Arbitrator from MLKgraph
  └── Implement pure Python MNA Circuit Solver

STEP 4: GOVERNOR & FASTAPI UNIFICATION
  ├── Implement Governor event bus
  ├── Wire FastAPI endpoints to Governor
  └── Mount built React frontend

STEP 5: VERIFICATION
  └── Run 10 automated learner-model evaluation scenarios
```
