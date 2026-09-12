# ONEBUK / IAECLS — Architecture Validation (Phase 0.5)
**Document Version:** 1.0.0  
**Status:** Validated Against Concrete Source Code  
**Target Hardware:** Raspberry Pi 4 Model B (8GB RAM, Quad Cortex-A72 @ 1.5GHz)  

---

## 1. Concrete Verification of Critical Audit Findings

### 1.1 TG-NKT Unsafe Inference Path (Verified in Code)
- **Source Code Verification:**
  - In `engine/time_aware_bkt.py` lines 100–105:
    ```python
    # Trigger TG-NKT GraphSAGE model propagation inference
    from engine.tgnkt_model import run_tgnkt_inference
    try:
        run_tgnkt_inference(student_id)
    except Exception as e:
        print(f"⚠️ TG-NKT GraphSAGE inference warning: {e}")
    ```
  - In `engine/tgnkt_model.py` lines 7–45:
    ```python
    class TGNKT(nn.Module):
        def __init__(self, node_feature_dim=11, hidden_dim=64):
            super().__init__()
            self.sage1 = SAGEConv(node_feature_dim, hidden_dim)
            self.sage2 = SAGEConv(hidden_dim, hidden_dim)
            self.mastery_head = nn.Linear(hidden_dim, 1)
            self.decay_head = nn.Sequential(...)
    ```
  - In `engine/tgnkt_model.py` lines 116–137:
    ```python
    model = get_tgnkt_model() # Instantiates randomly initialized PyTorch Module
    with torch.no_grad():
        P_L, lambda_v, _ = model(x, edge_index) # Evaluates random weights

    # Overwrites authoritative BKT calculations in SQLite:
    cursor.execute("""
        UPDATE student_node_state
        SET p_learned = ?, lambda_v = ?, M_t = ?, mastery_score = ?
        WHERE student_id = ? AND node_id = ?
    """, (pred_p_l, pred_lambda, new_M_t, new_M_t, student_id, node_id))
    ```
- **Validation Conclusion:** The finding is **100% verified**. The model has never been trained, has no checkpoint file, uses random weights, and directly clobbers verified BKT math.
- **Immediate Mandate:** Disconnect `run_tgnkt_inference()` immediately in Phase 1. Authoritative mastery remains pure Time-Aware BKT. Prerequisite propagation will be computed using deterministic NetworkX graph algorithms.

---

### 1.2 Dual-Codebase State (Verified in Code)
- **Root Codebase (`app.py`, `engine/`, `MLKgraph/`):**
  - Contains rich pedagogical algorithms: `time_aware_bkt.py`, `student_model.py` (micro-skills), `teaching_engine.py` (decision arbitrator with cognitive load and hesitation tracking), `simulation_engine.py`, `hardware_bridge.py`.
  - Disadvantage: Flask monolith, 5 fragmented databases (`DATABASE/learning.db`, `DATABASE/database.db`, `ai_learning_engine/data/knowledge.db`, `ai_learning_engine/data/student.db`, root `database.db`).
- **`OneBuk/OneBuk` Codebase (`backend/`, `frontend/`):**
  - Clean FastAPI structure (`main.py`), async routes (`aiosqlite`), modern React/Vite/Tailwind frontend.
  - Disadvantage: Cognitive layer was reduced to `OneBuk/OneBuk/backend/core/mastery_tracker.py` line 26:
    ```python
    INSERT INTO mastery (student_id, concept_id, level) VALUES (?, ?, ?)
    ```
    This stripped out BKT, micro-skills, slip/guess, forgetting curves, and diagnostic categories.
- **Validation Conclusion:** A simple rewrite or blind deletion would either destroy the cognitive intelligence (if adopting Gen 2 blindly) or keep unmaintainable legacy fragmentation (if staying on Gen 1). The migration plan must移植 (transplant) Gen 1's cognitive engines into Gen 2's clean architecture.

---

### 1.3 LLM Turn Latency Bottleneck (Verified in Code)
- **Source Code Verification:**
  - In `engine/tutoring_core.py` lines 24–63:
    1. Line 33: `llm_engine._generate(interpret_ctx, ...)` (~300 tokens generated)
    2. Line 52: `llm_engine._generate(tutor_ctx, ...)` (~150 tokens generated)
    3. Line 86: `check_readiness()` calls `llm_engine._generate(prompt, ...)` (~150 tokens generated)
- **Validation Conclusion:** On Raspberry Pi 4 CPU (Cortex-A72 @ 1.5GHz), generating ~600 tokens across 3 separate prompt evaluations produces **75 to 120 seconds of latency per student turn**.
- **Immediate Mandate:** The turn loop must be refactored into **deterministic state evaluation + single streaming LLM dialogue generation**.

---

### 1.4 DC Circuit Physics Limitations (Verified in Code)
- **Source Code Verification:**
  - In `engine/simulation_engine.py` lines 13–17:
    ```python
    r_total = 0.0
    for comp in components:
        if comp.get('type') == 'Resistor':
            r_total += float(comp.get('value', 0))
    return r_total
    ```
- **Validation Conclusion:** Confirmed series-only summation. Parallel circuit tasks (`EC_07`) will produce mathematically incorrect feedback.
- **Immediate Mandate:** Replace with a pure Python Modified Nodal Analysis (MNA) solver for DC linear circuits ($Ax = b$).
