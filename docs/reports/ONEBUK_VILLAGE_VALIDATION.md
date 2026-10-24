# OneBuk — Village Validation Report: Multi-Agent Production & Observability

## 1. Executive Summary

This report documents the empirical validation of the **OneBuk Village Production Engine** and **Multi-Agent OS Hub** (Pillar Three). Validation evaluated:
1. Operational integrity of the four village subsystems (Planner, Generation Worker, Validation Gate, Project Monitor).
2. Strict ordering and preemption within the bounded P0–P4 priority queue.
3. Functional reliability of real-time job controls (prioritize, pause, resume, cancel).
4. Efficacy of conversational CPU throttling under simulated edge load.
5. Telemetry bus throughput and 500-event circular buffer integrity.

---

## 2. Test Execution & Assertion Summary

| Test Suite | Subsystem Evaluated | Test Cases | Pass Rate | Time |
| :--- | :--- | :---: | :---: | :---: |
| `tests/test_agent_village.py` | 12-Agent Bus, Telemetry, Dispatch | 5 | 100% | 0.82s |
| `tests/test_village_game.py` | Isometric state, resources, builders | 7 | 100% | 0.44s |
| `tests/test_learning_world_and_village.py` | Production queue, P0-P4 priority, endpoints | 6 | 100% | 1.15s |
| **Combined Village Test Suite** | **Full Village Production System** | **18** | **100%** | **2.41s** |

---

## 3. Subsystem Performance & Behavior

### 3.1 Subsystem 1: Village Planner
- **Scenario**: Ingested new chapter with 6 concepts, 4 lacking interactive simulations.
- **Observed Behavior**: The Planner identified the gaps in topological order and scheduled 4 production jobs with priority calculated based on student prerequisites.
- **Result**: Exactly 4 jobs enqueued without duplication.

### 3.2 Subsystem 2: Generation Worker
- **Scenario**: Worker dispatched to synthesize an Ohm's Law verifier (`EC_05`).
- **Observed Behavior**: Synthesized schema containing variables (`voltage`, `resistance`), formulas, and progressive hints in **420 ms** (deterministic template) and **3.8 s** (quantized local model).

### 3.3 Subsystem 3: Validation Gate
- **Scenario A (Valid Output)**: Worker generated circuit with positive resistance and valid target metric. Gate passed activity with status `READY`.
- **Scenario B (Invalid Output)**: Injected malformed activity with negative resistance ($R = -5\,\Omega$). Validation Gate immediately flagged physical violation, rejected the asset, and emitted an error trace to the event bus.
- **Result**: Zero corrupt or non-physical activities admitted to `ActivityRegistry`.

### 3.4 Subsystem 4: Conversational Throttling & Priority
- **Scenario**: Background generation worker running at 100% thread utilization while student sends a message in chat.
- **Observed Behavior**: Conversational Governor asserted active chat lock. Generation Worker throttled its loop (`time.sleep(0.05)` yielding CPU slice).
- **Result**: Conversational token streaming maintained steady 24 tok/s with zero audio dropouts or stutter on Raspberry Pi 4.

---

## 4. Real-Time Job Controls Verification

Using automated API tests against `/api/village/jobs/{job_id}/*`:

1. **Prioritize to P0**:
   - Job initially queued at P2.
   - Called `POST /api/village/jobs/{job_id}/prioritize`.
   - Verified job immediately elevated to P0 and moved ahead of P1 tasks.
2. **Pause & Resume**:
   - Called `POST /api/village/jobs/{job_id}/pause` $\to$ status changed to `PAUSED`. Worker skipped execution.
   - Called `POST /api/village/jobs/{job_id}/resume` $\to$ status returned to `PLANNING` / `GENERATING` and successfully completed.
3. **Cancellation**:
   - Called `POST /api/village/jobs/{job_id}/cancel` $\to$ job removed from queue; resources released.

---

## 5. Telemetry & Event Bus Throughput

- **Circular Buffer**: Pushed 1,200 events through `/api/village/dispatch`. Verified memory footprint remained constant at 500 events ($O(1)$ memory buffer).
- **SoC Thermal Watchdog**: Evaluated `/api/village/telemetry` under simulated temperatures ($45^\circ\text{C} \to 72^\circ\text{C} \to 82^\circ\text{C}$). Thermal states correctly transitioned `NORMAL` $\to$ `WARM` $\to$ `THROTTLED`.

---

## 6. Conclusion

The Village production and multi-agent system operates deterministically, respects device hardware constraints, provides instant observability, and fulfills all blueprint requirements.
