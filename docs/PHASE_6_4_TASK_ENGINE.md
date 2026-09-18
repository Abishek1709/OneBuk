# Phase 6.4 Specification: State-Machine Task Engine & Contextual Suggestions

**Document Version:** 1.0.0  
**Phase:** 6.4 — State-Machine Task Engine & Contextual Suggestion Hardening  
**Target Environment:** x86-64 Workstation / Raspberry Pi 4 Model B (8GB) Edge Deployment  
**Status:** **ACTIVE / VERIFIED** ✅  

---

## 1. Overview & Architectural Motivation

In educational learning platforms, learner activity often oscillates between exploratory dialogue, diagnostic assessments, and hands-on investigative tasks. Without a formal state-machine coordinator, task progression degrades into loosely tracked UI states vulnerable to drift, lost multi-session context, and untimely interruptions during high-focus flow states.

Phase 6.4 provides:
1. **Authoritative Finite-State Machine (TaskEngine)**: A strictly bounded FSM governing task lifecycle states (`CREATED`, `ACTIVE`, `IN_PROGRESS`, `PAUSED`, `BLOCKED`, `COMPLETED`, `ABANDONED`) with terminal state immutability.
2. **Empirical Step-Wise Progress Tracking**: Supports structured scientific workflows (Hypothesis $\rightarrow$ Build $\rightarrow$ Measure $\rightarrow$ Reflect) with atomic step payload recording and percentage progress calculations.
3. **Cognitive Block & Scaffolding Modulation**: Automatically escalates scaffolding levels to `HIGH` when students stumble into repeated errors, and moderates back to `MODERATE` upon unblocking.
4. **Multi-Session Pause and Resume**: Enables seamless pausing and resumption across multi-session learning trajectories in SQLite table `task_instances`.
5. **Contextual Suggestion Framework (SuggestionEngine)**: Generates prioritized recommendations across four distinct pedagogical vectors:
   - Spaced retrieval practice (`DUE_REVIEW`, Priority 0.90)
   - Misconception remediation (`REMEDIATE_MISCONCEPTION`, Priority 0.85)
   - Practical circuit simulation challenges (`CIRCUIT_CHALLENGE`, Priority 0.80)
   - Curriculum topological unlocks (`UNLOCK_CONCEPT`, Priority 0.75)
6. **Fatigue & Flow-State Suppression Guards**: Prevents unsolicited cognitive friction:
   - Non-interference during active task execution.
   - 60-second breathing room cooldown following errors or misconceptions.
   - Flow-state preservation during rapid, fluent interaction streaks.
7. **Administrative Anomaly Auditor**: Offline CLI script scanning for persistent friction and populating machine-readable `improvement_proposals`.

---

## 2. Finite-State Machine Transition Matrix

The `TaskEngine` enforces the following formal transition matrix:

```mermaid
stateDiagram-v2
    [*] --> CREATED
    CREATED --> ACTIVE: START
    CREATED --> ABANDONED: ABANDON

    ACTIVE --> IN_PROGRESS: EXECUTE_STEP
    ACTIVE --> PAUSED: PAUSE
    ACTIVE --> BLOCKED: BLOCK
    ACTIVE --> COMPLETED: COMPLETE
    ACTIVE --> ABANDONED: ABANDON

    IN_PROGRESS --> IN_PROGRESS: EXECUTE_STEP
    IN_PROGRESS --> PAUSED: PAUSE
    IN_PROGRESS --> BLOCKED: BLOCK
    IN_PROGRESS --> COMPLETED: COMPLETE
    IN_PROGRESS --> ABANDONED: ABANDON

    BLOCKED --> IN_PROGRESS: UNBLOCK
    BLOCKED --> PAUSED: PAUSE
    BLOCKED --> ABANDONED: ABANDON

    PAUSED --> IN_PROGRESS: RESUME
    PAUSED --> ABANDONED: ABANDON

    COMPLETED --> [*]
    ABANDONED --> [*]
```

### Transition Invariants
- **Terminal Immutability**: `COMPLETED` and `ABANDONED` have empty allowed transition sets (`[]`). Any attempt to transition out of a terminal state raises a descriptive `ValueError`.
- **Illegal Transition Guards**: Transitions such as `CREATED` $\rightarrow$ `COMPLETE` or `CREATED` $\rightarrow$ `EXECUTE_STEP` are strictly rejected.
- **Auto-Completion on Final Step**: When `step_num >= instance.total_steps` during `EXECUTE_STEP`, the state machine automatically transitions to `COMPLETED`, locks progress at `100.0%`, and sets `completed_at`.

---

## 3. SQLite Persistence & Schema Architecture

Task state is stored in `task_instances` within `DATABASE/onebuk.db`:

```sql
CREATE TABLE IF NOT EXISTS task_instances (
    instance_id TEXT PRIMARY KEY,
    task_id TEXT NOT NULL,
    student_id INTEGER NOT NULL,
    session_id TEXT NOT NULL,
    state TEXT NOT NULL,
    current_step INTEGER DEFAULT 1,
    total_steps INTEGER DEFAULT 4,
    progress_pct REAL DEFAULT 0.0,
    step_data_json TEXT,
    scaffolding_level TEXT DEFAULT 'NONE',
    block_reason TEXT,
    started_at DATETIME,
    updated_at DATETIME,
    completed_at DATETIME,
    FOREIGN KEY(student_id) REFERENCES students(student_id)
);

CREATE INDEX IF NOT EXISTS idx_task_inst_student ON task_instances(student_id, state);
CREATE INDEX IF NOT EXISTS idx_task_inst_session ON task_instances(session_id);
```

### High-Throughput SQLite Caching
To achieve sub-millisecond execution latency on edge hardware, `TaskEngine` maintains a cached connection configured with:
- `PRAGMA journal_mode = WAL;` (Write-Ahead Logging)
- `PRAGMA synchronous = NORMAL;` (Eliminates redundant disk flushes during atomic writes)
- `PRAGMA foreign_keys = ON;` (Strict integrity enforcement)
- `PRAGMA busy_timeout = 5000;` (Contention handling)

---

## 4. Contextual Suggestion Engine & Flow Suppression

Recommendations are arbitrated by `SuggestionEngine`, prioritizing pedagogical urgency while strictly guarding learner flow state:

### 4.1 Recommendation Hierarchy
| Type | Priority Score | Source | Rationale |
|---|---|---|---|
| `DUE_REVIEW` | **0.90** | `StudentBrain.get_due_reviews()` | Ebbinghaus decay indicates memory stability has decayed; rapid 1-minute retrieval warmup restores retention. |
| `REMEDIATE_MISCONCEPTION` | **0.85** | `student_active_misconceptions` | Active systematic misconception requires targeted counterexample lab or inquiry. |
| `CIRCUIT_CHALLENGE` | **0.80** | `simulation_tasks` | Concept is unlocked/in-progress; hands-on circuit simulation solidifies empirical mental model. |
| `UNLOCK_CONCEPT` | **0.75** | `KnowledgeGraph.get_all_concepts()` | Prerequisites mastered; frontier concept unlocked and ready for introduction. |

### 4.2 Flow-State & Fatigue Suppression Rules
Suggestions are checked against three non-intrusive flow rules before being returned:
1. **Rule 1: In-Progress Task Non-Interference**: If the learner is currently in state `ACTIVE` or `IN_PROGRESS` (and not blocked), unsolicited suggestions are suppressed:
   > *"Learner actively engaged in task execution; unsolicited suggestions suppressed."*
2. **Rule 2: Recent Error Cooldown (60s)**: If an error or misconception signal was logged within the past 60 seconds (accounting for ISO timestamp normalization), suggestions are suppressed:
   > *"Recent error cooldown active; suppressing interruptions to preserve focus."*
3. **Rule 3: Rapid Flow-State Suppression**: If the learner completed 3+ rapid successful interactions with response latency $< 8.0\text{s}$ within the past 120 seconds:
   > *"Learner in rapid fluent flow state; interruptions suppressed."*

Learners or teachers can explicitly bypass suppression via `force_unsuppressed=True`.

---

## 5. Administrative Anomaly Auditor

The CLI tool `scripts/audit_system_anomalies.py` scans system telemetry for learning friction:
- **Persistent Misconception Loops**: Students triggering $\ge 3$ errors on the same misconception without resolution $\rightarrow$ generates a `SCAFFOLDING_REVISION` proposal in `improvement_proposals`.
- **Stagnant Mastery Streaks**: $\ge 5$ attempts with mastery remaining $< 40.0\%$.
- **Lingering Dormant Sessions**: Unclosed sessions older than 24 hours are automatically marked as `AUTO_CLOSED_DORMANT`.

---

## 6. Performance Benchmarks

Measured on host workstation running `scripts/benchmark_task_engine.py` over 50 iterations:

| Operation | Median Latency | p95 Latency | Acceptance Gate | Status |
|---|---|---|---|---|
| Task Creation & DB Insert | **0.11 ms** | **0.27 ms** | $< 5.0\text{ ms}$ | **PASS** ✅ |
| FSM State Transitions | **0.09 ms** | **0.14 ms** | $< 5.0\text{ ms}$ | **PASS** ✅ |
| Flow Suppression Evaluation | **0.08 ms** | **0.19 ms** | $< 5.0\text{ ms}$ | **PASS** ✅ |
| Contextual Suggestion Generation | **0.28 ms** | **0.93 ms** | $< 5.0\text{ ms}$ | **PASS** ✅ |

---

## 7. API Gateway Specifications

- `GET /api/v1/tasks/{student_id}/current`: Retrieves the active non-terminal task instance.
- `POST /api/v1/tasks/start`: Creates and starts a task instance.
- `POST /api/v1/tasks/{instance_id}/transition`: Executes a state-machine transition with payload.
- `GET /api/v1/suggestions/{student_id}`: Retrieves contextual suggestions governed by flow suppression rules.
