# ONEBUK / IAECLS — Agent Village & Governor Architecture (Phase 0)
**Document Version:** 1.0.0  
**Target Hardware:** Raspberry Pi 4 Model B (8GB RAM)  
**Status:** Architectural Blueprint  

---

## 1. The Core Philosophy: "Lightweight Village, Heavyweight Intelligence"

A fatal mistake on edge devices like the Raspberry Pi 4 is spawning a dozen independent LLM agents that chat with each other in unbounded loops. That would consume 100% of the 4 CPU cores and exhaust memory within seconds.

The OneBuk **Agent Village** follows strict engineering discipline:

> **Agents are specialized computational modules (deterministic functions, rule engines, graph traversals, and state trackers) that share a structured event bus.**
> 
> **An LLM is invoked ONLY by the Coach Agent for natural language synthesis, and ONLY when deterministic responses are pedagogically insufficient.**

---

## 2. The Internal Educational Agent Village

```text
                               ┌─────────────────────────┐
                               │        GOVERNOR         │
                               │  (Central Orchestrator) │
                               └───────────┬─────────────┘
                                           │
         ┌─────────────────────────────────┼─────────────────────────────────┐
         │                                 │                                 │
         ▼                                 ▼                                 ▼
┌──────────────────┐             ┌──────────────────┐             ┌──────────────────┐
│  STUDENT BRAIN   │             │ KNOWLEDGE GRAPH  │             │ RESOURCE MONITOR │
│      AGENT       │             │      AGENT       │             │      AGENT       │
│  (BKT + Forgetting│             │ (Prerequisite    │             │ (RAM, CPU, Temp  │
│   + Micro-Skills)│             │  DAG + Unlocks)  │             │  Throttling)     │
└────────┬─────────┘             └────────┬─────────┘             └────────┬─────────┘
         │                                │                                │
         └────────────────────────────────┼────────────────────────────────┘
                                          │
                                          ▼
                               ┌─────────────────────┐
                               │  DIAGNOSTIC AGENT   │
                               │(Misconception Rules │
                               │ + Signal Extraction)│
                               └──────────┬──────────┘
                                          │
                                          ▼
                               ┌─────────────────────┐
                               │   PEDAGOGY AGENT    │
                               │(Socratic Arbitrator │
                               │  & Jump-Back Decider│
                               └──────────┬──────────┘
                                          │
              ┌───────────────────────────┴───────────────────────────┐
              ▼                                                       ▼
   ┌──────────────────────┐                                ┌──────────────────────┐
   │     COACH AGENT      │                                │   SIMULATION AGENT   │
   │  (Gemma 3 1B LLM     │                                │ (MNA Circuit Solver  │
   │   Single-Pass Stream)│                                │  & Virtual/HW Bridge)│
   └──────────────────────┘                                └──────────────────────┘
```

---

## 3. Agent Responsibilities & Implementation Types

| Agent | Responsibility | Implementation Type | Pi 4 Footprint |
|---|---|---|---|
| **Governor** | Routes events, resolves conflicts, enforces circuit-breakers, tracks agent health. | Async Event Dispatcher (Python) | $< 5$ MB, $< 1$ ms |
| **Student Brain** | Maintains $P(L_t)$, micro-skills, slip/guess, and Ebbinghaus memory stability ($S_t$). | SQLite + Math equations (BKT) | $< 10$ MB, $< 2$ ms |
| **Knowledge Graph** | Checks prerequisite completion, computes topological unlock paths, manages DAG. | NetworkX DiGraph | $< 15$ MB, $< 1$ ms |
| **Diagnostic** | Analyzes wrong answers, categorizes errors (calculation vs. concept inversion). | Regex + Rule Catalog | $< 5$ MB, $< 3$ ms |
| **Pedagogy** | Decides learning strategy (Socratic question, hint, analogy, jump-back, sim task). | Decision Arbitrator (MLKgraph) | $< 5$ MB, $< 1$ ms |
| **Coach** | Synthesizes pedagogical dialogue constrained by student state and pedagogy directive. | Gemma 3 1B Q4_K_M (llama-cpp) | $\sim 950$ MB RAM, $12$s stream |
| **Simulation** | Solves DC circuit network equations, validates component setups, checks Kirchhoff laws. | Pure Python / NumPy MNA solver | $< 8$ MB, $< 4$ ms |
| **Hardware Observer**| Polls GPIO continuity pins on Pi; gracefully degrades to virtual state. | Background Daemon Thread | Negligible CPU, $< 2$ MB |
| **Resource Monitor** | Reads `/proc/meminfo` and `/sys/class/thermal`; throttles inference if hot ($>72^\circ\text{C}$). | OS metric reader | Negligible |

---

## 4. The Shared Knowledge Event Bus

All communication between agents is structured, auditable, and logged:

```json
{
  "event_id": "evt_98427104",
  "timestamp": "2026-09-12T17:15:30Z",
  "event_type": "DIAGNOSTIC_EVALUATION_COMPLETED",
  "student_id": 1,
  "concept_id": "EC_07",
  "concept_name": "Parallel Circuits",
  "payload": {
    "student_answer": "Current is identical in all parallel branches",
    "is_correct": false,
    "error_category": "CONCEPT_INVERSION",
    "misconception_id": "parallel_circuit_confusion",
    "confidence": 0.88,
    "recommended_intervention": "JUMP_BACK",
    "target_prerequisite": "EC_04"
  },
  "source_agent": "diagnostic_agent"
}
```

---

## 5. Town Hall & Safe Self-Improvement System

1. **Town Hall Council:**
   - Runs periodically (e.g., end of session or daily maintenance).
   - Aggregates telemetry: student struggle patterns, rule trigger frequencies, hint utilization rates, and response latency.
2. **Strict Guardrail Against Uncontrolled Self-Modification:**
   - Agents **CANNOT** modify their own source code.
   - Agents can submit **Proposals** (e.g., prompt template adjustments, threshold calibrations, new misconception regex patterns).
   - Every proposal is tested against a regression test suite before being submitted to the human Project Manager for approval.

---

## 6. The Documentation Team & Engineering Report Custody

To guarantee full visibility, reproducibility, and auditability across milestones, the **Documentation Team** operates as the authoritative custodian of all engineering records:

1. **Mandatory Report Storage:**
   - Every major update, validation gate, architecture hardening pass, or feature slice delivery must generate a structured Markdown report stored on the computer in `docs/reports/`.
   - File naming convention strictly requires: `YYYY-MM-DD_<Descriptive_Title>.md`.
   - Standard frontmatter must capture: `Report Title`, `Date`, `Author / Team`, `Document Version`, `Status / Verdict`, and `Target Environment`.
2. **Master Report Registry (`docs/reports/REPORT_REGISTRY.md`):**
   - Maintained continuously as the single source of truth for all milestone deliveries.
   - Summarizes scope, empirical findings, and validation verdicts.
3. **Automated Continuous Monitoring:**
   - The Documentation Team runs `python scripts/monitor_reports.py` to audit file compliance, metadata consistency, and registry synchronization.
   - Any report lacking date, title, or registry linkage triggers an immediate governance violation.

