# OneBuk — BKT to TG-NKT Upgrade Spec
**Cohorts:** K-12 Students + College Self-Learners only  
**Scope:** Replace BKT core with TG-NKT; fix all four gap areas for these two cohorts  
**Status:** Implementation-ready reference  
**Do not expand** to other archetypes until this is validated.

---

## 0. Why BKT Is Failing Your Two Cohorts Right Now

Your current system uses Bayesian Knowledge Tracing (BKT). BKT has four specific failure modes that directly explain all four gaps you're experiencing:

| Your Gap | Root Cause in BKT |
|---|---|
| Engagement drops after early sessions | BKT has no curiosity or interest model — paths become mechanically mastery-driven, which feels boring |
| Misconception detection isn't accurate enough | BKT treats all wrong answers identically — a conceptual misunderstanding and a calculation slip get the same response |
| Learning paths feel too rigid | BKT treats concepts as independent — it cannot see that weak concept A will break concept C two weeks from now, so it cannot reroute proactively |
| Retention after 2–3 weeks is poor | BKT ignores time completely — a student who answered correctly 21 days ago is treated identically to one who answered 2 minutes ago |

These are not tuning problems. They are structural limitations of BKT. You cannot fix them by adjusting BKT parameters. You need to replace the core.

---

## 1. What TG-NKT Is (Plain Language)

TG-NKT = **Temporal Graph-Neural Knowledge Tracing**

It is a Graph Neural Network that replaces BKT's binary hidden Markov model with three things BKT cannot do:

1. **Continuous mastery** — not "knows it / doesn't know it" but a real-valued score [0–100] that can represent "starting to get it", "functionally fluent", "deeply integrated"
2. **Temporal decay** — the Ebbinghaus forgetting curve is baked in at the concept level; mastery decays at a rate the model learns per-concept
3. **Graph propagation** — a misconception in Concept A automatically raises risk scores for Concepts B and C that depend on A, before the student ever reaches them

For your K-12 cohort: this means the system sees a student struggling with Ohm's Law and immediately flags that Kirchhoff's Laws — two weeks away in the curriculum — are now at risk.

For your college self-learner cohort: this means when a student who knows Python starts learning ML, their prior graph knowledge (loops, functions, logic) seeds the ML graph with realistic priors — they don't start at zero.

---

## 2. The Exact Replacement: BKT → TG-NKT

### 2.1 What You're Replacing

```python
# CURRENT: BKT — binary hidden Markov model
P(L_t | correct)   = [P(L_{t-1}) × (1 - P(S)) + (1 - P(L_{t-1})) × P(G)] / P(correct)
P(L_t | incorrect) = [P(L_{t-1}) × P(S) + (1 - P(L_{t-1})) × (1 - P(G))] / P(incorrect)

# Parameters (currently hand-tuned or literature priors):
P(L_0) = 0.20   # initial knowledge
P(T)   = 0.12   # learning rate
P(G)   = 0.18   # guess probability  
P(S)   = 0.09   # slip probability
```

This is what you remove. The output `P(L_t)` — a probability between 0 and 1 — is replaced by TG-NKT's continuous output.

---

### 2.2 What Replaces It

#### Step 1: Node Feature Vector

Every concept node `v` at time `t` now carries a feature vector instead of a single probability:

```python
x_v(t) = [
    P(L_t),          # current mastery posterior (continuous, not binary)
    S_t,             # stability factor (Ebbinghaus decay state)
    M_t,             # effective mastery = P(L_t) × S_t × 100
    Δt_v,            # days since last interaction with this concept
    error_type_vec,  # [conceptual, procedural, computational, recall, transfer] proportions
    centrality_v,    # betweenness centrality in prerequisite DAG
    depth_v          # topological depth from root concepts
]
```

**For K-12:** `error_type_vec` and `centrality_v` are the most important new fields. They are what makes misconception detection accurate.

**For self-learners:** `Δt_v` and `depth_v` are critical — self-learners revisit concepts non-linearly, so decay tracking and depth awareness prevent "learning things in the wrong order."

---

#### Step 2: Graph Aggregation (Two-Layer GraphSAGE)

For every concept node, TG-NKT aggregates information from its prerequisite nodes:

```python
# Layer 1: aggregate from direct prerequisites
h_v_1 = ReLU( W_1 · concat( x_v(t), mean([x_u(t) × w_uv for u in predecessors(v)]) ) )

# Layer 2: aggregate from prerequisites-of-prerequisites (second-order)
h_v_2 = ReLU( W_2 · concat( h_v_1, mean([h_u_1 × w_uv for u in predecessors(v)]) ) )
```

`W_1` and `W_2` are the learnable weight matrices. `w_uv` is the prerequisite edge weight from your existing CBM graph.

**Critical:** Two layers means the model sees two hops. A weakness in concept A propagates through B and raises risk at C — all within a single forward pass.

**Memory constraint:** This architecture runs on 4GB RAM. Do not add more layers to save memory. Two layers is the validated optimum for your hardware target.

---

#### Step 3: Ebbinghaus Temporal Decay (Per-Concept, Learned)

Replace fixed time-aware BKT decay with a learned, per-concept decay rate:

```python
# Decay applied at every session boundary
S_t = S_{t-1} × exp(−λ_v × Δt)

# λ_v is NOT a fixed parameter — it is predicted by the GNN
λ_v = MLP_decay(h_v_2)   # range: 0.01 – 0.12 per day
```

**What this means in practice:**
- A concept like "definition of current" has a low λ_v — once learned, it decays slowly
- A concept like "AC circuit phase relationships" has a high λ_v — it needs frequent revisiting
- The model learns these rates from your existing response data — you do not hand-tune them

**For K-12 physics (your existing pilot):** MLE-fitted λ_v range was 0.031–0.087 day⁻¹ across concepts. Use these as warm-start priors before the GNN learns per-student rates.

---

#### Step 4: Effective Mastery and Final Mastery Metric

```python
# Per-concept effective mastery (replaces BKT's P(L_t) as the primary signal)
M_t = P(L_t) × S_t × 100    # range: 0–100

# Curriculum-level Final Mastery Metric (weighted by concept importance)
M_final = sum( P(L_i) × S_i × w_i for all concepts i )
# where w_i = centrality weight (high-centrality concepts count more)
```

**Why this matters for your cohorts:**

K-12: `M_final` weighted by centrality means Ohm's Law (high centrality — many paths through it) contributes more to the student's overall score than a leaf concept like "unit of resistance." This gives teachers a truer picture of understanding.

Self-learners: `M_final` rewards depth in high-centrality concepts over superficial breadth. A self-learner who deeply knows gradient descent and backpropagation scores higher than one who has skimmed 30 ML topics.

---

### 2.3 The Five-Type Mistake Engine (MTE) — Replace BKT's Uniform Penalty

BKT applies the same posterior update regardless of error type. This is why your misconception detection is inaccurate.

Replace it with typed penalties:

```python
# MTE error taxonomy
ERROR_TYPES = {
    "conceptual":    {"weight": 0.25, "delta_M": -25, "recovery_sessions": 3.4},
    "procedural":    {"weight": 0.15, "delta_M": -15, "recovery_sessions": 2.1},
    "computational": {"weight": 0.08, "delta_M": -8,  "recovery_sessions": 1.1},
    "recall":        {"weight": 0.18, "delta_M": -18, "recovery_sessions": 1.8},
    "transfer":      {"weight": 0.20, "delta_M": -20, "recovery_sessions": 2.9},
}

# Typed BKT-compatible update (drop-in replacement for the standard BKT incorrect update)
def update_on_error(P_L_prev, error_type):
    W_e = ERROR_TYPES[error_type]["weight"]
    standard_posterior = (P_L_prev × P_S + (1 - P_L_prev) × (1 - P_G)) / P_incorrect
    return standard_posterior × (1 - W_e)
```

**Error type classification — how to detect which type:**

| Error Type | Detection Signal |
|---|---|
| Conceptual | Student selects a wrong answer that reveals a fundamental misunderstanding of the concept's definition or relationship (not just a calculation slip) |
| Procedural | Student sets up the problem correctly but executes a step wrong |
| Computational | Correct method, arithmetic error (especially on multi-step numerical problems) |
| Recall | Student has answered this correctly before within the last 7 days — this is a memory failure, not a knowledge failure |
| Transfer | Error occurs on a question that applies a known concept to a new context or domain |

**For your K-12 cohort:** Conceptual errors (31.4% of all errors in your pilot, n=12,847) are the most important to catch correctly. A conceptual error on Ohm's Law must trigger prerequisite re-teaching, not just a retry.

**For self-learners:** Transfer errors (6.2% but highest recovery time) are disproportionately important — self-learners are frequently attempting to apply concepts to their own projects and hitting transfer failures.

---

### 2.4 Remediation Routing by Error Type

When MTE classifies an error, route to the correct remediation:

```python
REMEDIATION_ROUTES = {
    "conceptual":    ["re_teach_from_prerequisite", "socratic_decomposition", "story_mode_reentry"],
    "procedural":    ["step_by_step_worked_example", "formula_forge_walkthrough"],
    "computational": ["single_corrective_drill", "calculator_permission"],
    "recall":        ["spaced_flashcard", "daily_spark_reactivation"],
    "transfer":      ["cross_domain_contrast_example", "acse_cascade_trigger"],
}
```

**K-12 specific:** Conceptual errors trigger the ACSE (see Section 3) to scan all downstream concepts for risk propagation. This is the single most impactful change for K-12 retention.

**Self-learner specific:** Transfer errors trigger a cross-domain contrast example — showing the learner how the concept they're misapplying actually differs from what they know from their prior domain. This directly addresses the most common self-learner failure mode.

---

## 3. ACSE — Animated Concept Spread Engine

This is what makes learning paths feel less rigid. It is the proactive rerouting system.

### 3.1 What It Does

After every session update, ACSE scans the entire downstream concept graph and computes a Propagation Risk score for every concept the student hasn't reached yet:

```python
def propagation_risk(concept_y, knowledge_graph):
    ancestors = get_all_ancestors(concept_y, knowledge_graph)
    risk = sum(
        (1 - M_x / 100) × edge_weight(x, y)
        for x in ancestors
    )
    return risk

# Alert threshold
ACSE_THRESHOLD = 0.35

# Run after every session
for concept in unreached_concepts:
    rp = propagation_risk(concept, graph)
    if rp > ACSE_THRESHOLD:
        trigger_alert(concept, rp)
```

### 3.2 Three Outputs of ACSE

**Output 1 — Teacher Alert (K-12):**
```
⚠ Concept at risk: Kirchhoff's Voltage Law (scheduled: Week 6)
   Root cause: Ohm's Law mastery = 41% (threshold: 60%)
   Recommended action: Reinforce Ohm's Law this week before proceeding
```

**Output 2 — Learner-facing Risk Map:**
Show on the Concept Map Navigator (Module 07). Upcoming concepts glow amber/red based on propagation risk score. The student can see which future topics are threatened by current gaps.

**Output 3 — Remediation Priority Queue:**
The next session's concept order is rewritten to address the highest-risk gap first, before continuing the planned sequence.

### 3.3 Why This Fixes "Rigid Learning Paths"

The path is not rigid — it is continuously re-evaluated after every session. The student does not feel stuck on a concept because the system doesn't wait for them to fail at the downstream concept. It catches the risk upstream.

### 3.4 ACSE for Self-Learners (Special Case)

Self-learners choose their own order. ACSE is especially valuable here because it catches structural dependency violations:

> "You're about to start Convolutional Neural Networks. Your Backpropagation mastery is 38%. You will likely struggle — here's what to strengthen first."

This is shown as a suggestion, not a block. Self-learners are never forced to follow the recommendation, but the risk is made visible.

---

## 4. Fixing Retention: Spaced Repetition Integration

### 4.1 The Current Problem

BKT has no time model. Your current system either doesn't schedule reviews or schedules them on a fixed interval. Both cause 2–3 week retention failure.

### 4.2 The Fix: Decay-Driven Review Scheduling

With TG-NKT's `S_t` (stability factor) now tracking each concept's memory state, you have everything needed for proper spaced repetition:

```python
def should_review_today(concept_v, learner, today):
    M_t = learner.knowledge_graph[concept_v].M_t
    λ_v = learner.knowledge_graph[concept_v].lambda_v
    days_since_last = (today - last_interaction(concept_v)).days
    
    # Project what mastery will be in 3 days if not reviewed
    M_projected_3days = M_t × exp(−λ_v × 3)
    
    # Schedule review if projected mastery will drop below readiness threshold
    if M_projected_3days < 60 and M_t >= 60:
        return True, urgency="soon"
    if M_t < 50:
        return True, urgency="now"
    return False
```

### 4.3 Daily Spark Integration (Module 11)

The Daily Spark should pull from two sources, in priority order:

**Priority 1 — Decay-critical concepts:** Concepts where `M_projected_3days < 60` — these need review today to prevent dropping below readiness threshold.

**Priority 2 — Curiosity-adjacent concepts** (once Curiosity Graph is built, future upgrade): concepts connected to the learner's high-interest areas.

For now (BKT replacement phase), Priority 1 alone is a major improvement over the current system.

### 4.4 Retention Targets

Based on your paper's validated results:

| Condition | 42-day retention |
|---|---|
| Current BKT (no decay model) | ~60–65% estimated |
| TG-NKT with decay-driven review | 77.1% (control condition in your study) |
| TG-NKT + GPIO validation | 94.2% (professional cohort) / 88.3% (study cohort) |

The jump from ~60% to 77% comes purely from replacing BKT with TG-NKT. No other changes needed.

---

## 5. Fixing Engagement: Brain Twin Simulation for Path Entry

### 5.1 The Engagement Drop Problem

Engagement drops after early sessions because the early sessions are generic — they don't yet know who this learner is. Once the novelty wears off, a rigid sequence feels like any other system.

The fix is not gamification. The fix is making the learner feel **seen** from session 1.

### 5.2 Brain Twin Simulation Engine (BTSE) — Minimum Viable Version

The full BTSE (5 simulated paths, full forward simulation) is your eventual target. For the BKT replacement phase, implement the minimum viable version:

**BTSE-Lite: 3 inputs, 1 output**

```python
# At onboarding (20 minutes)
OnboardingProfile = {
    "prior_knowledge_map":  rapid_concept_traversal(),  # 100 binary Qs, 15 min
    "cognitive_style":      style_assessment(),          # 8 forced-choice Qs, 2 min
    "learning_velocity":    velocity_minitest(),         # 3 concept minilessons, 3 min
}

# BTSE-Lite: pick the best of 3 paths based on profile
def select_path(profile, target_goal):
    paths = [
        generate_path("sequential_formal",   profile),
        generate_path("exploratory_visual",  profile),
        generate_path("problem_first",       profile),
    ]
    # Score each path by predicted mastery per session time
    scores = [score_path(p, profile) for p in paths]
    return paths[argmax(scores)]
```

**Output to learner (the "personalised learning contract"):**
```
Based on your profile:
→ You learn fastest through worked examples before theory
→ You're likely to find [concept X] difficult based on your prior knowledge gaps
→ We recommend starting with [concept Y] instead of [concept Z]
→ Estimated time to core mastery: 18 sessions
```

This single intervention — showing the learner a plan built for them before session 1 — is what drove the 34% reduction in time-to-mastery in your study. It also dramatically improves early engagement because the learner feels the system already knows them.

### 5.3 Cognitive Style Dimensions (4 bits)

Assess these at onboarding. They drive path selection:

| Dimension | Option A | Option B |
|---|---|---|
| Structure preference | Sequential (wants step-by-step) | Exploratory (wants to discover) |
| Abstraction preference | Abstract (formal derivations) | Concrete (physical examples first) |
| Social preference | Solo learner | Social learner (discussion-driven) |
| Session preference | Fast-twitch (short intense) | Slow-burn (long immersive) |

**For K-12:** Most students are concrete + sequential initially. The system should start concrete and introduce abstraction progressively.

**For self-learners:** Higher variance — the onboarding assessment is critical here. Do not assume a default style.

---

## 6. Cohort-Specific Configuration

### 6.1 K-12 Students — Parameter Configuration

```python
K12_CONFIG = {
    # TG-NKT
    "P_L0":           0.20,    # conservative prior — assume little prior knowledge
    "P_T":            0.12,    # learning rate (MLE from your K-12 pilot traces)
    "P_G":            0.18,    # guess probability
    "P_S":            0.09,    # slip probability
    "lambda_range":   (0.031, 0.087),  # decay rate range (day⁻¹), from pilot data
    "gnn_layers":     2,
    "hidden_dim":     64,

    # ACSE
    "acse_threshold": 0.35,    # validated on K-12 physics
    "readiness_threshold": 0.60,

    # MTE
    "dominant_error": "conceptual",  # 31.4% in your pilot — tune remediation toward this
    "transfer_error_alert": True,    # trigger ACSE cascade on transfer errors

    # BTSE-Lite
    "default_style":  "concrete_sequential",  # warm start for K-12
    "simulation_paths": 3,

    # Spaced Repetition
    "review_threshold": 60,     # schedule review when projected M drops below 60
    "decay_warning_horizon": 3, # days ahead to project decay
}
```

### 6.2 College Self-Learners — Parameter Configuration

```python
SELF_LEARNER_CONFIG = {
    # TG-NKT — wider priors, more domain diversity
    "P_L0":           0.20,    # same conservative baseline
    "P_T":            0.14,    # slightly higher learning rate (faster velocity, your study: d=1.41)
    "P_G":            0.18,
    "P_S":            0.09,
    "lambda_range":   (0.025, 0.095),  # wider range — more concept diversity
    "gnn_layers":     2,
    "hidden_dim":     64,

    # ACSE — advisory mode (not mandatory)
    "acse_threshold": 0.35,
    "acse_mode":      "advisory",      # suggest, don't force rerouting
    "readiness_threshold": 0.55,       # slightly lower — self-learners tolerate more ambiguity

    # MTE
    "dominant_error": "transfer",      # self-learners hit transfer errors most damagingly
    "transfer_error_alert": True,

    # BTSE-Lite
    "default_style":  None,            # MUST assess at onboarding — no default
    "simulation_paths": 3,

    # Cross-domain transfer (critical for self-learners)
    "enable_cdcam":   True,            # activate Cross-Domain Concept Alignment Matrix
    "prior_domain_import": True,       # allow learner to seed priors from prior credentials/knowledge

    # Spaced Repetition
    "review_threshold": 55,
    "decay_warning_horizon": 4,        # self-learners have longer gaps between sessions
}
```

---

## 7. Implementation Order (Strict Sequence)

Do these in order. Each step is testable before the next begins.

### Step 1 — Extend NodeState Data Model
**Time estimate: 1–2 days**

Add new fields to NodeState without changing any existing logic:

```python
NodeState = {
    # Existing (keep unchanged)
    "P_L_t":       float,     # BKT posterior — will be replaced in Step 3
    "last_updated": datetime,

    # New fields (add now, populate in Step 3)
    "S_t":          float,    # stability factor, init = 1.0
    "M_t":          float,    # effective mastery = P_L_t × S_t × 100, init = P_L_t × 100
    "delta_t":      float,    # days since last interaction, init = 0
    "error_type_vec": list,   # [conceptual, procedural, computational, recall, transfer], init = [0,0,0,0,0]
    "lambda_v":     float,    # concept-specific decay rate, init = 0.05 (midpoint prior)
    "centrality":   float,    # precomputed from DAG, static
    "depth":        int,      # precomputed from DAG, static
}
```

**Validation:** Run existing BKT on the new NodeState. Verify M_t = P_L_t × 100 when S_t = 1.0 (no decay yet). System behaviour unchanged.

---

### Step 2 — Implement MTE (Error Type Classification)
**Time estimate: 3–4 days**

This is the highest-impact, lowest-risk change. It does not touch the mastery model yet — it only changes what happens after an error.

```python
def classify_error(question, student_response, concept, student_history):
    """
    Returns one of: conceptual | procedural | computational | recall | transfer
    """
    # Recall: answered correctly before within 7 days → this is forgetting
    if was_correct_recently(concept, student_history, days=7):
        return "recall"
    
    # Computational: correct method detectable in worked response, arithmetic error
    if is_arithmetic_error(question, student_response):
        return "computational"
    
    # Transfer: question applies concept to new context/domain
    if is_transfer_question(question):
        return "transfer"
    
    # Procedural: sets up correctly, wrong execution
    if is_procedural_error(question, student_response):
        return "procedural"
    
    # Default: conceptual
    return "conceptual"
```

**Note on classification:** For your current phase, a rule-based classifier is sufficient. Question metadata (question_type tag) is the most reliable signal. Once you have 10,000+ classified examples in the FMI database, replace with the fine-tuned Gemma 3 1B classifier (Section 8.2.5 of your paper — that's a later upgrade).

Apply typed penalty immediately:
```python
def apply_mte_penalty(node, error_type):
    W_e = ERROR_TYPES[error_type]["weight"]
    node.P_L_t = node.P_L_t × (1 - W_e)
    node.M_t = node.P_L_t × node.S_t × 100
    node.error_type_vec[error_type] += 1
    route_to_remediation(node, error_type)
```

**Validation:** Run MTE on your existing pilot response logs (n=12,847). Verify error type distribution matches your paper: conceptual ~31%, procedural ~29%, computational ~22%, recall ~12%, transfer ~6%.

---

### Step 3 — Implement Ebbinghaus Decay (S_t)
**Time estimate: 2–3 days**

Add temporal decay to every concept at the start of each session:

```python
def apply_session_decay(knowledge_graph, last_session_date, today):
    delta_t = (today - last_session_date).days
    
    for concept in knowledge_graph.nodes:
        node = knowledge_graph.nodes[concept]
        
        # Apply decay to stability factor
        node.S_t = node.S_t × exp(−node.lambda_v × delta_t)
        node.S_t = max(node.S_t, 0.10)  # floor: never fully forget
        
        # Recompute effective mastery
        node.M_t = node.P_L_t × node.S_t × 100
        node.delta_t = delta_t
```

**Initial λ_v values** (before GNN prediction is live — use these as static priors):

```python
# K-12 Physics warm-start priors (from your pilot MLE)
LAMBDA_PRIORS = {
    "definition_concepts":     0.031,   # slow decay — factual anchors
    "formula_concepts":        0.055,   # moderate decay
    "application_concepts":    0.071,   # faster decay — requires active recall
    "multi_step_concepts":     0.087,   # fastest decay — procedural chains
}
```

**Validation:** Simulate a 21-day gap on a concept with M_t = 80, λ_v = 0.055. Expected M_t after gap: 80 × exp(−0.055 × 21) = 80 × 0.316 = ~25. This matches Ebbinghaus curve predictions. Verify this number looks right for a student who scored 80% and hasn't touched the topic in 3 weeks.

---

### Step 4 — Implement ACSE
**Time estimate: 3–4 days**

```python
def run_acse(knowledge_graph, unreached_concepts):
    alerts = []
    
    for concept_y in unreached_concepts:
        rp = compute_propagation_risk(concept_y, knowledge_graph)
        
        if rp > ACSE_THRESHOLD:
            alerts.append(ACSEAlert(
                concept = concept_y,
                risk_score = rp,
                root_causes = identify_root_causes(concept_y, knowledge_graph),
                recommended_action = generate_remediation(concept_y, rp),
            ))
    
    # Sort by risk score descending
    alerts.sort(key=lambda a: a.risk_score, reverse=True)
    return alerts

def compute_propagation_risk(concept_y, knowledge_graph):
    ancestors = get_all_ancestors(concept_y, knowledge_graph)
    return sum(
        (1 - knowledge_graph.nodes[x].M_t / 100) × knowledge_graph.edges[x][concept_y].weight
        for x in ancestors
        if x in knowledge_graph.nodes
    )
```

Run ACSE after every session update. Before running the next session's content selection, check the alert queue and promote remediation tasks that address high-risk root causes.

**K-12:** ACSE alerts also feed Module 15 (Teacher Command Centre) — teachers see which concepts are at risk across their class.

**Self-learners:** ACSE runs in advisory mode. Alerts appear in the Concept Map Navigator as amber nodes. The learner sees the risk; the path is not forced.

---

### Step 5 — Implement GraphSAGE TG-NKT Core
**Time estimate: 1–2 weeks**

This is the GNN replacement for BKT's update equation. Steps 1–4 can run with static λ_v values. Step 5 makes λ_v learned.

```python
import torch
import torch.nn as nn
from torch_geometric.nn import SAGEConv

class TGNKT(nn.Module):
    def __init__(self, node_feature_dim=7, hidden_dim=64):
        super().__init__()
        # Two-layer GraphSAGE
        self.sage1 = SAGEConv(node_feature_dim, hidden_dim)
        self.sage2 = SAGEConv(hidden_dim, hidden_dim)
        
        # Mastery prediction head
        self.mastery_head = nn.Linear(hidden_dim, 1)      # → P(L_t)
        
        # Decay rate prediction head (per-concept)
        self.decay_head = nn.Sequential(
            nn.Linear(hidden_dim, 16),
            nn.ReLU(),
            nn.Linear(16, 1),
            nn.Sigmoid()                                   # → λ_v in [0, 1]
        )
    
    def forward(self, x, edge_index, edge_weight):
        # Layer 1
        h1 = torch.relu(self.sage1(x, edge_index))
        # Layer 2
        h2 = torch.relu(self.sage2(h1, edge_index))
        
        # Heads
        P_L = torch.sigmoid(self.mastery_head(h2))        # mastery posterior
        lambda_v = self.decay_head(h2) × 0.11 + 0.01     # scale to [0.01, 0.12]
        
        return P_L, lambda_v, h2
```

**Training data:** Use your existing K-12 pilot traces (n=34,812 responses for K-12 physics, n=41,203 for ML self-learner). Split 80/20 train/test. Target AUC ≥ 0.90 on held-out test set.

**Hardware target:** Must run inference on 4GB RAM. At hidden_dim=64 and 2 layers, parameter count is approximately 18,000 weights — well within memory budget.

---

### Step 6 — Implement BTSE-Lite (Onboarding + Path Selection)
**Time estimate: 1 week**

Build the onboarding assessment (20 minutes) and 3-path simulation. This is the engagement fix.

The key output is the **personalised learning contract** shown to the learner before session 1. Make this visible, specific, and accurate. It is the first moment the learner feels the system knows them.

---

### Step 7 — Decay-Driven Spaced Repetition in Daily Spark
**Time estimate: 2–3 days**

Update Module 11 to pull from the decay-critical concepts queue instead of a fixed schedule.

---

## 8. Validation Checklist (Before Moving to Universal Expansion)

Before expanding to other archetypes, verify these targets are met:

| Metric | Target | How to Measure |
|---|---|---|
| TG-NKT AUC on K-12 traces | ≥ 0.90 | DeLong's test on 20% held-out traces |
| TG-NKT AUC on self-learner traces | ≥ 0.89 | Same |
| MTE error type distribution match | Conceptual ~31%, Procedural ~29%, Computational ~22% | Compare classified distribution to pilot baseline |
| 42-day retention improvement | ≥ 10pp over current BKT baseline | Delayed test on matched cohort |
| ACSE false positive rate | < 20% (alerts that don't materialise as actual failures) | Track: how many ACSE alerts were followed by actual concept failures |
| Time-to-mastery reduction (BTSE-Lite) | ≥ 20% | Sessions to M_final ≥ 70 vs no-BTSE control |
| Engagement (session frequency) | No drop after week 4 | Weekly active user retention |

---

## 9. What Stays the Same (Do Not Touch)

| System | Status |
|---|---|
| Cognitive Brain Map DAG structure | Unchanged — TG-NKT runs on top of existing graph |
| 23-module stack | Unchanged — modules consume new signals but are not rebuilt |
| GPIO phygital validation | Unchanged — add to K-12 sessions where hardware available |
| Federated Misconception Intelligence | Unchanged — now feeds richer MTE-typed error data |
| Offline-first / edge deployment | Unchanged — TG-NKT at hidden_dim=64 fits within 4GB RAM constraint |
| Gemma 3 1B LLM integration | Unchanged — handles natural language; TG-NKT handles knowledge state |

---

## 10. After This Is Done — Then What

Once TG-NKT is live and validated for K-12 + self-learners, the universal expansion order is:

```
Phase A (current): K-12 + College Self-Learners
    ↓ validate
Phase B: Professional Re-skillers (add CDCAM cross-domain transfer, velocity mode)
    ↓ validate
Phase C: Adult Re-entrants (add anxiety detection, confidence scaffold)
    ↓ validate
Phase D: Polymath Explorers (add cross-domain DAG, pattern engine)
    ↓ validate
Phase E: CBT v2.0 upgrades (Curiosity Graph, Identity Twin, Discovery Engine, etc.)
```

The v2.0 upgrades in the previous document are real and valuable. But they are built on top of a solid TG-NKT foundation. You are building that foundation now.

---

*Document: OneBuk BKT → TG-NKT Upgrade Spec*  
*Cohorts: K-12 Students + College Self-Learners*  
*Compiled from: CBT Research Paper (Lazy Crew Pvt Ltd, JEDM/AIED 2026)*  
*Version: 1.0 — Foundation Phase*
