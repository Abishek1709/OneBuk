# ONEBUK / IAECLS — Student Brain Specification (Phase 0.5)
**Document Version:** 1.0.0  
**Status:** Canonical Model Specification  
**Target Hardware:** Raspberry Pi 4 Model B (8GB RAM)  

---

## 1. Multi-Dimensional Cognitive Model

The Student Brain rejects the reduction of human understanding to a single scalar float.
For every student $s$ and concept $c$, the Student Brain maintains a multi-dimensional state vector:

```text
┌────────────────────────────────────────────────────────────────────────┐
│ STUDENT BRAIN STATE: Concept (c) for Student (s)                       │
├──────────────────────────┬─────────────────────────────────────────────┤
│ 1. Epistemic Probability │ P(L_t) ∈ [0.01, 0.99] (BKT Knowledge State) │
│ 2. Memory Stability      │ S_t ∈ [0.10, 1.00] (Ebbinghaus Decay)       │
│ 3. Effective Mastery     │ M_t = P(L_t) × S_t × 100 ∈ [1, 99]          │
│ 4. Uncertainty / Bounds  │ σ_t ∈ [0.01, 0.50] (Confidence Interval)    │
│ 5. Cognitive Dimensions  │ • Definition / Recall Mastery ∈ [0, 100]    │
│                          │ • Conceptual Mastery ∈ [0, 100]             │
│                          │ • Numerical / Calculation Mastery ∈ [0, 100]│
│                          │ • Application Mastery ∈ [0, 100]            │
│                          │ • Experimental / Simulation Mastery ∈ [0..] │
│ 6. Behavior & Latency    │ • Attempt count, Streak, Hint count         │
│                          │ • Response Latency EWMA (seconds)           │
│ 7. Micro-Skill Vector    │ Dictionary of granular sub-skill scores     │
│ 8. Active Misconceptions │ Catalog of identified misconception flags   │
└──────────────────────────┴─────────────────────────────────────────────┘
```

---

## 2. Mathematical Update Formulation

### 2.1 Ebbinghaus Temporal Memory Decay
Before processing a new interaction at timestamp $t_{now}$, the memory stability of the concept decays based on elapsed time:
$$\Delta t = \frac{\text{seconds}(t_{now} - t_{last})}{3600 \times 24} \quad (\text{days})$$
$$S_t = \max\left(0.10, \, S_{t-1} \cdot e^{-\lambda_c \cdot \Delta t}\right)$$
Where $\lambda_c$ is the per-concept decay rate (default: $0.05$ day$^{-1}$; half-life $\approx 14$ days).

---

### 2.2 Time-Aware Bayesian Knowledge Tracing (BKT) Update

When an interaction produces evidence of correctness $Y \in \{1, 0\}$:

#### Case A: Student Answers Correctly ($Y = 1$)
1. **Prior Odds Update:**
   $$P(L_t | Y=1) = \frac{P(L_{t-1}) \cdot (1 - P(S))}{P(L_{t-1}) \cdot (1 - P(S)) + (1 - P(L_{t-1})) \cdot P(G)}$$
2. **Transition / Learning Step:**
   $$P(L_t) = P(L_t | Y=1) + (1 - P(L_t | Y=1)) \cdot P(T)$$
   Clamped to $[0.01, 0.99]$.
3. **Memory Stability Reinforcement:**
   $$S_t = \min(1.00, \, S_t + 0.05 \cdot (1.0 - S_t))$$

#### Case B: Student Answers Incorrectly ($Y = 0$)
1. **Categorized Error Penalty (MTE - Mistake Type Engine):**
   Instead of penalizing all errors identically, the update modulates $P(S)$ and $P(L_t)$ based on error type:
   - **Calculation Slip:** $P(S)$ assumed high ($0.30$), small penalty to $P(L_t)$ ($-0.03$).
   - **Conceptual Misunderstanding:** Standard BKT penalty:
     $$P(L_t | Y=0) = \frac{P(L_{t-1}) \cdot P(S)}{P(L_{t-1}) \cdot P(S) + (1 - P(L_{t-1})) \cdot (1 - P(G))}$$
     $$P(L_t) = P(L_t | Y=0) + (1 - P(L_t | Y=0)) \cdot P(T)$$
   - **Critical Prerequisite Failure:** $P(L_t)$ penalized and downstream alert triggered.

#### Effective Mastery Calculation
$$M_t = P(L_t) \cdot S_t \cdot 100$$

---

## 3. Micro-Skills & Prerequisite Jump-Back Algorithm

A concept node $C$ is broken into granular **Micro-Skills** $K_i$.
When a misconception $M$ is detected, the associated micro-skill is updated:

$$K_i \leftarrow \max(0.0, \, \min(1.0, \, K_i + \Delta_{M}))$$

### Dynamic Graph Jump-Back Decision
```python
def evaluate_jump_back(student_id: int, current_node: str, micro_skill: str, graph: nx.DiGraph) -> dict | None:
    """
    Checks if a student's micro-skill score requires a jump-back to a prerequisite.
    No hardcoded mappings: queries the DAG topology directly.
    """
    score = get_micro_skill_score(student_id, current_node, micro_skill)
    if score >= 0.30:
        return None # No critical failure

    # Query DAG for direct prerequisites of the current node
    prerequisites = list(graph.predecessors(current_node))
    if not prerequisites:
        return None

    # Find the prerequisite with the lowest effective mastery (M_t)
    weakest_prereq = min(prerequisites, key=lambda p: get_effective_mastery(student_id, p))
    weakest_mastery = get_effective_mastery(student_id, weakest_prereq)

    if weakest_mastery < 70.0:
        return {
            "type": "JUMP_BACK",
            "source_node": current_node,
            "target_node": weakest_prereq,
            "reason": f"Prerequisite gap detected in '{weakest_prereq}' while studying '{current_node}'.",
            "micro_skill": micro_skill,
            "confidence": 0.85
        }
    return None
```

---

## 4. Deterministic Prerequisite Downstream Risk Propagation

To replace the uncheckpointed neural network without losing graph intelligence, OneBuk uses an analytical graph risk propagation algorithm:

When mastery of prerequisite node $A$ drops below $50\%$:
1. Traverse all successor nodes $B$ reachable from $A$ in the DAG ($A \to \dots \to B$).
2. For each successor node $B$ at topological depth $d$:
   $$\text{Risk}(B) = (1.0 - \frac{M_t(A)}{100}) \cdot \gamma^d \quad (\gamma = 0.75)$$
3. If $\text{Risk}(B) > 0.40$, flag node $B$ with status `AT_RISK_DEPENDENCY_WEAK` in the visual Brain Map and session planner.
4. Execution time: $< 1$ millisecond on Cortex-A72. Zero neural network parameters.

---

## 5. Longitudinal Trajectories & Spaced Review Protocol (Phase 5.1)

To support long-term learner development across arbitrary calendar timelines, the Student Brain implements multi-session persistence and automated due-review detection:

### 5.1 Multi-Student Profile Isolation
* Distinct student records in `students` with isolated cognitive states in `student_concept_state` and `student_micro_skill_state`.
* Zero cross-learner state contamination; attempts, decays, and streaks are fully partitioned by `student_id`.

### 5.2 Session Lifecycles (`learning_sessions`)
* Tracks session boundaries (`started_at`, `ended_at`), session type (`LEARNING`, `WARMUP`, `REMEDIATION`), and summary performance.
* Allows auditing learner evolution across days, weeks, and terms.

### 5.3 Versioned & Configurable Retention Parameters (`ebbinghaus_config`)
Ebbinghaus decay parameters are treated as configurable and calibratable parameters, stored in `ebbinghaus_config`:
* $\lambda_{\text{default}}$: Base exponential decay rate (default: $0.05$).
* $M_{\text{threshold}}$: Review urgency trigger threshold (default: $65.0\%$).
* Spaced intervals: Tiered review intervals in days: $[1.0, 3.0, 7.0, 14.0, 30.0]$.
* Stability reinforcement boost: Incremental memory consolidation upon retrieval practice (default: $+0.20$).

### 5.4 Automated Due-Review & Spaced Retrieval Warmup
1. **Startup Evaluation:** On `evaluate_session_start()`, Governor projects decayed effective mastery $M(t) = P(L_t) \cdot S_0 e^{-\lambda \Delta t} \cdot 100$ without modifying database state.
2. **Interception:** If elapsed time exceeds review intervals or $M(t) < M_{\text{threshold}}$, Governor intercepts new content and issues a `SPACED_RETRIEVAL_WARMUP` directive.
3. **Memory Consolidation:** Passing the retrieval warmup reinforces stability:
   $$S_t \leftarrow \min(1.0, \, S_t + \beta \cdot (1 - S_t))$$
   The Governor records the consolidation and transitions the learner back to curriculum progression.

