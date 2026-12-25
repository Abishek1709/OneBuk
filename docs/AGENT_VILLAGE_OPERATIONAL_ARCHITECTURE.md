# OneBuk / IAECLS — Agent Village Operational Architecture Specification
**Document ID:** DOC-VILLAGE-OPS-003  
**Status:** IMPLEMENTED & OPERATIONAL  
**Target Hardware:** Raspberry Pi 4 (4GB/8GB) / Offline Edge  
**Subsystem:** Agent Village Command Centre & Operational Orchestrator  

---

## 1. Executive Summary

The OneBuk Agent Village is the visible operational control plane of the learning operating system. It coordinates real backend cognitive engines, learning application factories, student context resolution, diagnostic analysis, and interactive activity generation.

### Non-Negotiable Operational Principles
1. **Real Operational State**: The frontend isometric view and HUD render actual backend state from `onebuk.db`. Agents never animate independently of executed operations.
2. **Specialist Capability Contracts**: Agents are executable capabilities governed by strict contracts, not decorative avatars or unconstrained LLM loops.
3. **Task-Driven Lifecycles**: Every operation is tracked through an atomic 14-stage lifecycle in the SQLite `village_tasks` table.
4. **Zero Duplicate Cognitive Engines**: Reuses and coordinates the existing Governor, Evidence Engine, Student Brain (BKT), Diagnostic Arbiter, and Hybrid RAG without parallel redundant logic.

---

## 2. The 12 Council Specialist Agents

The Village Council consists of 12 specialist agents organized into functional domains:

```mermaid
graph TD
    subgraph Executive & Governance
        Dean[1. Dean of Academy<br/>governor]
        Curator[2. Curator of Socratic Vault<br/>pedagogy]
        Sentinel[12. Hardware Sentinel<br/>resource_monitor]
    end

    subgraph Cognitive Twin & Diagnostic
        Mastery[4. Mastery Guardian<br/>student_brain]
        Diag[7. Diagnostic Arbiter<br/>diagnostic]
        Curric[10. Curriculum Lead<br/>knowledge_graph]
    end

    subgraph Production & Execution
        SimEng[5. Simulation Engineer<br/>simulation]
        Factory[11. Factory Overseer<br/>hardware_bridge]
        Game[6. Game Master<br/>qa]
    end

    subgraph Observability & Delivery
        Scribe[3. Chief Scribe<br/>documentation]
        Companion[8. Companion Link<br/>coach]
        Parent[9. Parent Liaison<br/>evidence_engine]
    end

    Dean --> Diag
    Dean --> Curator
    Curator --> Factory
    Factory --> SimEng
    Diag --> Mastery
    Mastery --> Parent
    Dean --> Scribe
```

### 2.1 Complete Council Agent Registry

| Slot ID | Council Title | System Agent ID | Primary Operational Responsibility |
| :--- | :--- | :--- | :--- |
| `slot_01` | **Dean of Academy** | `governor` | Central orchestration, task dispatching, lifecycle governance |
| `slot_02` | **Curator of Socratic Vault** | `pedagogy` | Pedagogical safety validation, Socratic policy enforcement |
| `slot_03` | **Chief Scribe** | `documentation` | Machine-readable audit trails, decision logging |
| `slot_04` | **Mastery Guardian** | `student_brain` | Bayesian Knowledge Tracing (BKT), state persistence |
| `slot_05` | **Simulation Engineer** | `simulation` | MNA circuit matrix solver, interactive lab configuration |
| `slot_06` | **Game Master** | `qa` | Arena challenge generation, gamified objective tracking |
| `slot_07` | **Diagnostic Arbiter** | `diagnostic` | Prerequisite gap diagnosis, misconception identification |
| `slot_08` | **Companion Link** | `coach` | Affective state detection, dialogue role modulation |
| `slot_09` | **Parent Liaison** | `evidence_engine` | Long-term evidence synthesis, growth telemetry |
| `slot_10` | **Curriculum Lead** | `knowledge_graph` | Dynamic curriculum dependency and ontology routing |
| `slot_11` | **Factory Overseer** | `hardware_bridge` | Activity factory generation, asset compilation |
| `slot_12` | **Hardware Sentinel** | `resource_monitor` | Raspberry Pi 4 CPU, RAM, and thermal budget monitoring |

---

## 3. The 14-Stage Village Task Lifecycle

Every learning intervention planned by the Village moves through an authoritative, observable 14-stage state machine:

```mermaid
stateDiagram-v2
    [*] --> REQUEST_RECEIVED: User Utterance / Signal
    REQUEST_RECEIVED --> CONTEXT_RESOLVED: Active Context Bound
    CONTEXT_RESOLVED --> NEED_ANALYSED: Diagnostic Arbiter Analysis
    NEED_ANALYSED --> PLAN_CREATED: Curator Strategy Arbitrated
    PLAN_CREATED --> TASK_ACCEPTED: Capability Assigned
    TASK_ACCEPTED --> RESOURCE_RESERVED: Sentinel Thermal / RAM Check
    RESOURCE_RESERVED --> PREPARATION_STARTED: Production Initiated
    PREPARATION_STARTED --> GENERATING_CONTENT: Activity Factory Synthesis
    GENERATING_CONTENT --> SAFETY_CHECKED: Socratic Shield Audit
    SAFETY_CHECKED --> ACTIVITY_REGISTERED: Activity Card Ready
    ACTIVITY_REGISTERED --> EXECUTION_MONITORED: Student Launched Route
    EXECUTION_MONITORED --> EVALUATION_RECORDED: Evidence Logged
    EVALUATION_RECORDED --> CONTEXT_UPDATED: BKT Mastery Updated
    CONTEXT_UPDATED --> TASK_COMPLETED: Finished Successfully
    TASK_ACCEPTED --> TASK_FAILED: Error / Abort
```

### SQLite Schema (`village_tasks` table)
```sql
CREATE TABLE IF NOT EXISTS village_tasks (
    task_id TEXT PRIMARY KEY,
    conversation_id TEXT NOT NULL,
    student_id INTEGER NOT NULL,
    request_text TEXT NOT NULL,
    reason TEXT NOT NULL,
    selected_agent TEXT NOT NULL,
    concept_id TEXT,
    book_id TEXT,
    topic_id TEXT,
    status TEXT NOT NULL,
    output_reference_json TEXT,
    error_details TEXT,
    created_at TEXT NOT NULL,
    completed_at TEXT
);
```

---

## 4. Operational Learning Intervention Planning

When the Governor identifies a student intention that requires operational support (`CONFUSION`, `MISCONCEPTION`, `SIMULATION_REQUEST`, `ACTIVITY_REQUEST`, `TEST_REQUEST`), it executes `village_council.plan_learning_intervention(...)`:

```python
# Execution Path in backend/core/village_council.py
def plan_learning_intervention(
    self,
    student_id: int,
    session_id: str,
    user_message: str,
    intent: str,
    concept_id: str,
    book_id: Optional[str] = None,
    topic_id: Optional[str] = None
) -> Dict[str, Any]:
    # 1. Dean of Academy records task (REQUEST_RECEIVED)
    # 2. Context resolved from active_context_store (CONTEXT_RESOLVED)
    # 3. Diagnostic Arbiter checks prerequisite gaps (NEED_ANALYSED)
    # 4. Curator validates safety and pedagogical constraints (PLAN_CREATED)
    # 5. Factory Overseer & Simulation Engineer verify/compile activity (ACTIVITY_REGISTERED)
    # 6. Returns structured activity card for Chat presentation
```

### Resulting Activity Card Structure
```json
{
  "activity_id": "sim_ec_05",
  "facility": "simulation",
  "route": "/simulate/EC_05",
  "status": "READY",
  "title": "Interactive Experiment: EC_05",
  "description": "Perform hands-on circuit exploration."
}
```

---

## 5. Event Bus Observability & Edge Resilience

1. **Non-Blocking Dispatching**: Council events are dispatched through `village.dispatch_event(VillageEvent(...))` and recorded to `village_events` in SQLite asynchronously.
2. **Real-Time Polling & SSE API**:
   - `GET /api/village/status`: Returns current states (`IDLE`, `ANALYSING`, `GENERATING`), latency, and last actions of all 12 agents.
   - `GET /api/village/tasks`: Returns recent operational task history.
   - `GET /api/village/events`: Returns live event log.
3. **Raspberry Pi 4 Resource Invariants**:
   - Zero background multi-agent LLM loops.
   - Sub-15ms deterministic task planning.
   - SQLite atomic transactions to eliminate file corruption on sudden power-off.
