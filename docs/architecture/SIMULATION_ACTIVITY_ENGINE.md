# OneBuk — Pillar Two: Simulation & Activity Engine Specification

## 1. Overview & Objectives

The **Simulation & Activity Engine** transforms passive curricular content into verifiable, hands-on learning experiences. Rather than treating simulations as disconnected toys or iframe embeds, OneBuk structures every learning activity around a formal **5-Layer Architecture** bound to an **EvidenceContract**.

Interactive activities in OneBuk serve two primary functions:
1. Provide intuitive, physical mental models of abstract mathematical and scientific laws.
2. Emit high-fidelity behavioral and cognitive evidence back into the `StudentBrain` to measure true conceptual understanding rather than surface-level memorization.

```mermaid
graph TD
    subgraph 5-Layer Activity Architecture
        L1[Layer 1: Pedagogical Objective & Prerequisites]
        L2[Layer 2: Interactive Mechanism & Domain Engine]
        L3[Layer 3: Evidence Contract & Telemetry Schema]
        L4[Layer 4: Socratic Scaffolding & Hint Ladder]
        L5[Layer 5: State Serialization & Resumption]
    end

    subgraph Domain Engine Runtimes
        MNA[CircuitLab: Modified Nodal Analysis]
        Ray[RayOptics: Snell's Law & Matrix Optics]
        Lorentz[LorentzField: Vector Dynamics & Induction]
        Chem[ReactionKinetics: Arrhenius & Mass Action]
        Games[GamePicker: Match, Sort, Drills]
    end

    L2 --> MNA
    L2 --> Ray
    L2 --> Lorentz
    L2 --> Chem
    L2 --> Games

    L3 -->|Evidence Frames| EvidEngine[Evidence Engine]
    EvidEngine --> BKT[Bayesian Knowledge Tracing]
    EvidEngine --> Belief[Misconception Refutation]
```

---

## 2. The 5-Layer Activity Architecture

Every activity registered in OneBuk must implement the complete 5-layer contract defined in `backend/core/activity_specification.py`:

### Layer 1: Pedagogical Objective & Prerequisites
- `target_concepts`: List of primary and secondary curricular concept IDs (e.g., `["EC_04", "EC_05"]`).
- `bloom_taxonomy_level`: Target cognitive depth (`REMEMBER`, `UNDERSTAND`, `APPLY`, `ANALYZE`, `EVALUATE`, `CREATE`).
- `prerequisite_thresholds`: Minimum mastery scores required before this activity is recommended.

### Layer 2: Interactive Mechanism & Domain Engine
- `engine_type`: Selected domain runtime (`circuit`, `optics`, `magnetism`, `chemistry`, `game`, `quiz`).
- `parameters`: Configurable physical variables with valid ranges, units, and step sizes.
- `observable_phenomenon`: The primary physical feedback shown to the student (e.g., lamp brightness, refracted beam angle, chemical color change).

### Layer 3: Evidence Contract & Telemetry Schema
- `evidence_contract`: Explicit metrics emitted during execution.
- `validation_rules`: Mathematical formulas that the engine evaluates to judge correctness.
- `mastery_delta_weights`: Bayesian update weightings applied upon successful completion.

### Layer 4: Socratic Scaffolding & Hint Ladder
- `hint_ladder`: Multi-tiered progressive hints (General observation $\to$ Variable dependency $\to$ Governing law $\to$ Solution).
- `misconception_triggers`: Specific behavioral patterns that flag misconceptions (e.g., putting an ammeter in parallel).

### Layer 5: State Serialization & Resumption
- `state_schema`: JSON serializable representation of current canvas/circuit/puzzle state.
- Enables instant resumption across devices or after navigating between apps.

---

## 3. Data Schema: `ActivitySpecification` & `EvidenceContract`

```python
class EvidenceContract(BaseModel):
    required_metrics: List[str]
    success_condition: Dict[str, Any]
    mastery_credit: float = 0.15
    misconception_signatures: Dict[str, Dict[str, Any]] = Field(default_factory=dict)
    time_on_task_floor_seconds: int = 15

class ActivitySpecification(BaseModel):
    activity_id: str
    activity_type: ActivityType  # SIMULATION, QUIZ, GAME, CHALLENGE
    topic_id: str
    concept_ids: List[str]
    layer1_pedagogy: Layer1PedagogySpec
    layer2_mechanism: Layer2MechanismSpec
    layer3_evidence: EvidenceContract
    layer4_scaffolding: Layer4ScaffoldingSpec
    layer5_serialization: Layer5SerializationSpec
    status: ActivityStatus = ActivityStatus.REQUESTED
    created_at: str
    updated_at: str
```

---

## 4. Activity Lifecycle State Machine

Activities follow a deterministic lifecycle managed by `backend/core/activity_registry.py`:

```mermaid
stateDiagram-v2
    [*] --> REQUESTED: Village / Topic Switch Trigger
    REQUESTED --> PLANNING: Planner Subsystem Assigns Spec
    PLANNING --> GENERATING: Worker Synthesizes Parameters
    GENERATING --> VALIDATING: Physical Validation Gate Checks
    VALIDATING --> READY: Gate Approves (100% Invariant Pass)
    VALIDATING --> FAILED: Physical Violation / Numerical Drift
    FAILED --> PLANNING: Auto-Retry (Max 2 Attempts)
    READY --> ACTIVE: Student Launches Activity
    ACTIVE --> COMPLETED: Evidence Contract Satisfied
    COMPLETED --> [*]
```

1. **REQUESTED**: Topic context identifies an unprovisioned concept.
2. **PLANNING**: Village Planner decomposes requirements into pedagogical constraints.
3. **GENERATING**: Background worker generates parameters and configurations.
4. **VALIDATING**: `ValidationGate` executes mathematical checks (e.g., Kirchhoff's laws check on generated circuits).
5. **READY**: Cached in `DATABASE/onebuk.db` and available for instant launch.
6. **COMPLETED**: Student satisfies the target threshold, emitting evidence.

---

## 5. Domain Engines & Edge Performance

All domain simulation engines are implemented with zero external heavy physics engines to ensure sub-millisecond computation on Raspberry Pi 4:

| Domain Engine | Mathematical Basis | Latency on Pi 4 | Client Rendering |
| :--- | :--- | :--- | :--- |
| **CircuitLab** | Modified Nodal Analysis (MNA) via NumPy LU decomposition | < 1.2 ms | React Canvas 2D Schematic |
| **RayOptics** | Snell's Law ($n_1 \sin \theta_1 = n_2 \sin \theta_2$) + Matrix Optics | < 0.8 ms | Ray Tracing Vector Canvas |
| **LorentzField** | $\mathbf{F} = q(\mathbf{E} + \mathbf{v} \times \mathbf{B})$ Runge-Kutta 4 | < 1.9 ms | Vector Field & Particle Canvas |
| **ReactionKinetics** | Differential Rate Laws & Arrhenius Temperature Scaling | < 1.1 ms | Molecular Collision Canvas |
| **Game & Quiz** | Direct Graph Search & Misconception Matching | < 0.4 ms | Responsive Web Components |
