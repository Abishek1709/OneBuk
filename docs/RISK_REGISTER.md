# ONEBUK / IAECLS — Risk Register & Mitigation Matrix (Phase 0.5)
**Document Version:** 1.0.0  
**Status:** Active Risk Management  
**Target Hardware:** Raspberry Pi 4 Model B (8GB RAM)  

---

## 1. Technical & Architectural Risk Matrix

| Risk ID | Description | Severity | Likelihood | Impact | Mitigation Strategy |
|---|---|---|---|---|---|
| **R-01** | **CPU Thermal Throttling on Pi 4:** Sustained 4-core LLM generation raises core temp $>75^\circ\text{C}$, dropping clock speed to 1.0GHz. | **HIGH** | High | High latency ($>30$s) | Cap LLM inference to `N_THREADS = 3`. Governor reads `/sys/class/thermal` and inserts 500ms pause if temp $>72^\circ\text{C}$. Strictly limit token budget to $\le 80$ tokens. |
| **R-02** | **MicroSD Wear & Storage I/O Stalls:** Frequent SQLite sync commits lock the event loop on slow SD cards. | **HIGH** | Medium | Micro-stuttering, SD corruption | Enable `PRAGMA journal_mode = WAL;` and `PRAGMA synchronous = NORMAL;`. Flush analytical logs in memory buffers rather than per-keystroke. |
| **R-03** | **Untrained Neural Model Corrupting State:** `tgnkt_model.py` overwrites BKT math with random numbers. | **CRITICAL**| Verified | Complete learner model failure | **Permanently disconnected** in Phase 1. Authoritative state restricted to Time-Aware BKT + NetworkX DAG risk propagation. |
| **R-04** | **LLM Answer Hallucination / Socratic Shield Breach:** Local Gemma 3 gives away the final answer instead of scaffolding. | **HIGH** | Medium | Destroys pedagogical objective | System prompt enforces "Socratic Shield". Deterministic arbitrator provides required question skeleton; Coach is checked for answer leakage. If breached, fallback to deterministic template. |
| **R-05** | **Numerical Singularity in MNA Circuit Solver:** Student connects a wire directly across battery terminals (ideal short circuit $\implies R=0$). | **MEDIUM** | High | Division by zero / crash | MNA matrix solver injects parasitic internal resistance ($r_{int} = 0.05\Omega$) into voltage sources and flags `short_circuit` error tag cleanly. |
| **R-06** | **Dual-Codebase Migration Regression:** Porting cognitive engines from Flask to FastAPI breaks endpoints. | **MEDIUM** | Medium | Broken UI flow | All 10 automated cognitive scenarios must pass via API before Gen 1 code is archived. |
| **R-07** | **Memory Thrashing / RAM Leakage:** Multiple model loads or fragmented memory pools exhaust 8GB RAM. | **HIGH** | Low | System swap freeze | Single LLM singleton instance; no PyTorch; garbage collection explicitly invoked upon book ingestion; memory pressure checked via `/api/health/memory`. |
