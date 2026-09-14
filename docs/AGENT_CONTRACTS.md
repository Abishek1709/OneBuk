# ONEBUK / IAECLS — Agent Contracts & Event Specifications (Phase 0.5)
**Document Version:** 1.0.0  
**Status:** Formal Interface Contract  
**Target Hardware:** Raspberry Pi 4 Model B (8GB RAM)  

---

## 1. Inter-Agent Communication Rules

1. **No Agent-to-Agent Chat:** Agents never speak directly in unconstrained natural language.
2. **Typed Event Payloads:** All communication occurs via structured Pydantic / JSON event objects.
3. **Synchronous Core, Asynchronous I/O:** Critical state calculations (BKT, DAG traversal, MNA physics) run synchronously in sub-milliseconds; LLM dialogue generation and GPIO polling run asynchronously.
4. **Deterministic Fallbacks:** If an agent times out or crashes, the Governor falls back to a deterministic rule immediately.

---

## 2. Core Agent Contracts

### 2.1 Governor
- **Input:** Any bus event (e.g., `EVIDENCE_EXTRACTED`, `RESOURCE_PRESSURE`).
- **Invariants:** Max delegation depth = 3; Timeout = 2.0s; Loop detection via visited state set.
- **Output:** `GOVERNOR_DECISION_EMITTED`
  ```json
  {
    "event_type": "GOVERNOR_DECISION_EMITTED",
    "student_id": 1,
    "session_id": "sess_1024",
    "decision": "JUMP_BACK",
    "target_concept": "EC_04",
    "rationale": ["critical_micro_skill_failure", "prerequisite_unmastered"],
    "confidence": 0.88,
    "next_agent": "pedagogy_agent"
  }
  ```

---

### 2.2 Evidence Engine
- **Input:** `RAW_INTERACTION_RECEIVED` (student input, latency, hint count, task payload).
- **Processing:** Rule evaluation, regex extraction, circuit simulation checks.
- **Output:** `EVIDENCE_EMITTED`
  ```json
  {
    "event_type": "EVIDENCE_EMITTED",
    "evidence_id": "ev_48102",
    "student_id": 1,
    "concept_id": "EC_05",
    "signal_type": "SYSTEMATIC_MISCONCEPTION",
    "observation": "Student stated current is consumed by first resistor",
    "strength": 0.80,
    "confidence": 0.85
  }
  ```

---

### 2.3 Student Brain Agent
- **Input:** `EVIDENCE_EMITTED`.
- **Processing:** Applies Ebbinghaus forgetting decay $\Delta t$, computes Time-Aware BKT, updates micro-skills, checks DAG unlock thresholds.
- **Output:** `STUDENT_STATE_UPDATED`
  ```json
  {
    "event_type": "STUDENT_STATE_UPDATED",
    "student_id": 1,
    "concept_id": "EC_05",
    "p_learned": 0.38,
    "memory_stability": 0.72,
    "mastery_score": 27.36,
    "micro_skill_impacts": {"resistance_relation": 0.28},
    "status": "AT_RISK"
  }
  ```

---

### 2.4 Diagnostic Engine
- **Input:** `STUDENT_STATE_UPDATED` + Raw Input.
- **Processing:** Matches against `misconception_catalog`. Flags calculation slip vs. conceptual gap vs. prerequisite gap.
- **Output:** `DIAGNOSTIC_COMPLETED`
  ```json
  {
    "event_type": "DIAGNOSTIC_COMPLETED",
    "student_id": 1,
    "concept_id": "EC_05",
    "diagnosis": "PREREQUISITE_WEAKNESS",
    "root_cause_concept": "EC_04",
    "misconception_id": "inverse_relation_error",
    "confidence": 0.82
  }
  ```

---

### 2.5 Pedagogy Engine
- **Input:** `DIAGNOSTIC_COMPLETED`.
- **Processing:** Socratic decision arbitration (retrieval practice, analogy, counterexample, hint chain, jump-back).
- **Output:** `PEDAGOGICAL_DIRECTIVE_EMITTED`
  ```json
  {
    "event_type": "PEDAGOGICAL_DIRECTIVE_EMITTED",
    "student_id": 1,
    "strategy": "SOCRATIC_COUNTEREXAMPLE",
    "pedagogical_goal": "Disprove that current is consumed in series",
    "target_concept": "EC_06",
    "allow_direct_answer": false,
    "difficulty_level": 0.4
  }
  ```

---

### 2.6 Coach Agent
- **Input:** `PEDAGOGICAL_DIRECTIVE_EMITTED` + Student State.
- **Processing:** Constructs structured prompt for local Gemma 3 1B IT. Calls `generate_streaming()`.
- **Invariants:** Max tokens = 80; Stop sequences = `["\n\n", "User:"]`; Temperature = 0.3.
- **Fallback:** If LLM is unavailable or takes $>5$s, serves deterministic template from `MLKgraph/teaching/teaching_templates.py`.
- **Output:** Stream of text chunks via SSE directly to the UI.

---

### 2.7 Simulation Agent
- **Input:** `SIMULATION_CIRCUIT_SUBMITTED` (list of components, wire topology, target current).
- **Processing:** Runs Modified Nodal Analysis (MNA) matrix solver ($Ax = b$).
- **Output:** `SIMULATION_EVALUATED`
  ```json
  {
    "event_type": "SIMULATION_EVALUATED",
    "student_id": 1,
    "is_correct": false,
    "voltage": 12.0,
    "equivalent_resistance": 20.0,
    "actual_current": 0.60,
    "target_current": 1.20,
    "error_tag": "excessive_resistance",
    "kirchhoff_verified": true
  }
  ```

---

### 2.8 Documentation & Compliance Agent
- **Input:** `MILESTONE_DELIVERED`, `VALIDATION_GATE_COMPLETED`, or `ARCHITECTURE_HARDENED`.
- **Processing:** Validates that the corresponding report file exists in `docs/reports/` with naming `YYYY-MM-DD_<Title>.md`, checks required metadata headers (`Title`, `Date`, `Author`, `Status`), and registers entry in `docs/reports/REPORT_REGISTRY.md`.
- **Execution Script:** `python scripts/monitor_reports.py`
- **Output:** `DOCUMENTATION_AUDIT_COMPLETED`
  ```json
  {
    "event_type": "DOCUMENTATION_AUDIT_COMPLETED",
    "report_id": "REP-20260914-01",
    "report_file": "docs/reports/2026-09-14_Pi4_Validation_Gate_Report.md",
    "status": "PASS",
    "registry_synchronized": true
  }
  ```

