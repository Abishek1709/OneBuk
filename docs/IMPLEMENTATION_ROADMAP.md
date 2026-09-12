# ONEBUK / IAECLS — Phased Implementation Roadmap (Phase 0.5)
**Document Version:** 1.0.0  
**Status:** Implementation Blueprint  
**Target Hardware:** Raspberry Pi 4 Model B (8GB RAM)  

---

## 1. Roadmap Overview

```text
┌────────────────────────────────────────────────────────────────────────┐
│ PHASE 1: CLEAN FOUNDATION & REPOSITORY PURGE                           │
│ • Update .gitignore (ai_env/, *.pyc, *.db)                             │
│ • Untrack ai_env and compiled bytecode from git                        │
│ • Create lean requirements-pi.txt (prune PyTorch, OpenCV, etc.)        │
│ • Initialize canonical SQLite database (DATABASE/onebuk.db)            │
├────────────────────────────────────────────────────────────────────────┤
│ PHASE 2: SLICE 1 — THE SMALLEST END-TO-END COGNITIVE POC               │
│ • Evidence Engine (evidence_engine.py)                                 │
│ • Student Brain (Time-Aware BKT + micro-skills + Ebbinghaus decay)     │
│ • Knowledge Graph (NetworkX DAG + dynamic topological unlocks)         │
│ • Governor (asynchronous event coordinator)                            │
│ • Diagnostic Engine (rule-based mistake analysis)                      │
│ • Pedagogy Engine (Socratic decision arbitrator)                       │
│ • Basic Coach (structured prompt generator / deterministic fallback)   │
│ • DC Circuit Physics Engine (series-parallel linear solver)            │
│ • Evaluation Test Suite (runs the 10 automated learner scenarios)      │
├────────────────────────────────────────────────────────────────────────┤
│ PHASE 3: COACH STREAMING & MODEL ABSTRACTION                           │
│ • ModelProvider interface (Gemma 3 1B baseline via llama-cpp-python)   │
│ • Single-pass streaming SSE endpoint                                  │
│ • Thermal guardrails & token budget enforcement                        │
├────────────────────────────────────────────────────────────────────────┤
│ PHASE 4: COMPLETE SIMULATION & HARDWARE FUSION                         │
│ • Interactive Web Circuit Canvas (frontend component)                  │
│ • Hardware Bridge integration (GPIO pins 17/27 with virtual fallback)  │
│ • Ambient observer event injection                                     │
├────────────────────────────────────────────────────────────────────────┤
│ PHASE 5: PHYSICAL PI-4 DEPLOYMENT & BENCHMARK VALIDATION               │
│ • Run scripts/benchmark_pi.py on physical Pi 4 hardware                │
│ • Validate cold boot, RAM headroom, TTFT, and thermal stability        │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Slice 1: The Smallest Verifiable Implementation Slice

Before building UI or complex feature routers, we construct **Slice 1** to prove the core adaptive cognitive loop:

### Files in Slice 1:
1. `backend/database.py` — SQLite manager using `DATABASE/onebuk.db` with WAL mode.
2. `backend/core/evidence_engine.py` — Emits structured Evidence records from observations.
3. `backend/core/student_brain.py` — Pure Time-Aware BKT + micro-skills + Ebbinghaus decay.
4. `backend/core/knowledge_graph.py` — NetworkX DAG loader from `DATA/electric_circuits_graph.json`.
5. `backend/core/governor.py` — Central event bus & decision orchestrator with auditable logging.
6. `backend/core/diagnostic_engine.py` — Deterministic regex/rule mistake analyzer.
7. `backend/core/pedagogy_engine.py` — Socratic strategy arbitrator from `MLKgraph`.
8. `backend/core/circuit_solver.py` — Pure Python DC circuit matrix solver (MNA).
9. `tests/test_cognitive_scenarios.py` — Automated execution of the 10 evaluation scenarios.

### Slice 1 Success Criteria:
- All 10 evaluation scenarios in `test_cognitive_scenarios.py` pass with 100% decision accuracy.
- Execution time for the entire test suite on a CPU takes $< 2.0$ seconds.
- Memory footprint during execution is $< 100$ MB.
- Zero neural network dependencies; zero uncheckpointed weights.
