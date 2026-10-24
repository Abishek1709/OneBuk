# OneBuk — Pillar Three: Village Orchestration & Autonomous Production

## 1. Overview & Objectives

The **Village** in OneBuk is both an autonomous multi-agent production system and a gamified 2.5D visual metaphor. While the learner interacts with lessons, games, and simulations, the Village operates continuously in the background to ensure every required learning asset is pre-synthesized, validated, and ready for instant zero-latency retrieval.

```mermaid
graph TD
    subgraph Village Production Engine
        Planner[Subsystem 1: Village Planner]
        Queue[Bounded Priority Queue P0-P4]
        Worker[Subsystem 2: Generation Worker]
        Gate[Subsystem 3: Validation Gate]
        Monitor[Subsystem 4: Project Monitor & Health]
    end

    TopicSwitch[Active Topic Switch / User Request] --> Planner
    Planner -->|Schedule Job| Queue
    Queue -->|De-queue Job| Worker
    Worker -->|Draft Activity Spec| Gate
    Gate -->|Approved| ActReg[Activity Registry / DB]
    Gate -->|Rejected| Queue
    Monitor -->|CPU / Thermal Throttling| Worker

    subgraph Observability & UI
        Navbar[Compact Navbar Activity Indicator]
        Hub[Village Hub Pipeline & Job Queue]
        Canvas[Isometric 2.5D Village Canvas]
    end

    Monitor --> Navbar
    Queue --> Hub
    ActReg --> Canvas
```

---

## 2. The Four Village Subsystems

### Subsystem 1: Village Planner
- Inspects the active curricular topic and queries the `ActivityRegistry` for missing assets (Simulations, Quizzes, Games, Misconception Probes).
- Generates dependency-ordered production plans based on Bloom's taxonomy.
- Assigns priority based on student proximity to concepts.

### Subsystem 2: Generation Worker
- Executes offline generative routines (using quantized Gemma 3 1B or deterministic schema templates).
- Constructs complete 5-layer `ActivitySpecification` payloads (parameters, hints, validation constraints).
- Operates under strict timeout limits (max 30s per activity draft).

### Subsystem 3: Validation Gate
- Serves as the invariant watchdog ensuring AI-generated activities are pedagogically and physically sound.
- Executes automated deterministic validation passes:
  1. **Schema Integrity**: Verifies all required fields in `ActivitySpecification` and `EvidenceContract`.
  2. **Physical Solvability**: Runs domain equations (e.g., confirms circuit is non-degenerate and satisfies Kirchhoff's laws; confirms refractive index $n \ge 1.0$).
  3. **Cognitive Soundness**: Ensures multiple-choice distractors are distinct and mapped to documented misconceptions.
- Activities failing any validation check are immediately rejected and re-queued.

### Subsystem 4: Project Monitor & Edge Throttler
- Monitors CPU load, RAM allocation, and SoC thermal state (`/api/village/telemetry`).
- Enforces the **Conversational Priority Rule**: When the student sends a message, background generation workers yield CPU execution immediately so conversational inference never experiences stutter or latency.

---

## 3. Bounded Priority Queue (P0–P4)

Jobs in `VillageProductionEngine` are strictly prioritized:

| Priority | Level | Trigger Condition | Max Concurrency | Preemption Policy |
| :---: | :--- | :--- | :---: | :--- |
| **P0** | **Urgent Foreground** | Student explicitly opened an unready activity or requested simulation in chat | 1 | Preempts all lower jobs; maximum CPU allocation |
| **P1** | **Active Topic** | Current topic needs missing core simulations or quizzes | 1 | Runs while student is reading |
| **P2** | **Near Topic** | Direct prerequisite or successor concepts in the Knowledge Graph | 1 | Yields to active chat turns |
| **P3** | **Next Chapter** | Lookahead curricular chapters in the active textbook | 1 | Low priority background |
| **P4** | **Idle Synthesis** | Broad curriculum synthesis during device idle periods | 1 | Suspended during any user activity |

---

## 4. Real-Time Job Controls & API Endpoints

The system provides complete operational transparency and real-time control via REST endpoints:

- `GET /api/village/active-jobs`: Returns all pending and in-flight production jobs with queue positions and status.
- `GET /api/village/completed`: Lists recently verified and published learning activities ready for instant launch.
- `POST /api/village/jobs/{job_id}/prioritize`: Elevates an existing job to **P0**, moving it to the head of the execution queue.
- `POST /api/village/jobs/{job_id}/pause`: Temporarily halts execution of a long-running generation job.
- `POST /api/village/jobs/{job_id}/resume`: Resumes a paused job from its last checkpointed step.
- `POST /api/village/jobs/{job_id}/cancel`: Aborts a job and clears its queue slot.

---

## 5. UI Observability: Navbar & Village Hub

1. **Compact Navbar Indicator**: A lightweight badge in the top workstation header displays real-time production status (`"Village preparing"` with pulsing indicator) whenever the active topic has pending jobs.
2. **Village Hub Pipeline Monitor**: A full management console inside the Village view where educators and advanced learners can inspect:
   - Live P0–P4 queue table with action buttons (P0 Top, Pause, Resume, Cancel).
   - Completed artifacts gallery with direct "Launch Activity" routing.
   - Real-time CPU, RAM, and thermal telemetry cards.
   - Live event bus trace stream.
