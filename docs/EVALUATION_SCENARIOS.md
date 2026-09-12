# ONEBUK / IAECLS — Automated Evaluation Scenarios (Phase 0.5)
**Document Version:** 1.0.0  
**Status:** Canonical Acceptance Test Scenarios  
**Evaluation Standard:** Cognitive Decision Correctness (Not just HTTP 200)  

---

## The 10 Obligatory Learner-Model Test Scenarios

### Scenario 1: Genuine Conceptual Mastery
- **Input Interaction Sequence:** Student completes 3 consecutive application questions on Ohm's Law (`EC_05`) with unassisted reasoning and correct calculations (latency $15\text{s}-25\text{s}$).
- **Expected Evidence:** 3x `CONCEPTUAL_SUCCESS` (Strength $= 0.9$, Confidence $= 0.90$).
- **Expected Student Brain State:** $P(L_t) \ge 0.85$, $S_t \ge 0.90$, Effective Mastery $M_t \ge 80.0$, Status = `MASTERED`.
- **Expected Diagnostic:** `NONE` (Student is fluent).
- **Expected Governor Decision:** `PROCEED_TO_NEXT_CONCEPT`.
- **Expected Intervention:** Unlocks `EC_06` (Series Circuits) in DAG; Coach provides encouraging milestone summary.
- **Expected Post-Change:** `EC_06` status becomes `UNLOCKED`.

---

### Scenario 2: Memorization Without Application (Rote Learning)
- **Input Sequence:** Student answers textbook definition of Voltage immediately ($< 2$s), but fails when asked to predict current changes in a simulation circuit when voltage doubles.
- **Expected Evidence:** `ROTE_RECALL_CONFIRMED` followed by `SIMULATION_FAILURE`.
- **Expected Student Brain State:** Definition Mastery $= 90$, Application Mastery $= 20$, Overall $M_t = 45.0$.
- **Expected Diagnostic:** `ROTE_LEARNING_RISK` (High recall, low application).
- **Expected Governor Decision:** `TRIGGER_APPLICATION_PROBE`.
- **Expected Intervention:** Socratic Coach challenges student: "You know the definition, but why did the bulb dim when voltage dropped? Explain what the electrons experienced."

---

### Scenario 3: Systematic Misconception Detection & Counterexample
- **Input Sequence:** Student answers that in a series circuit (`EC_06`), the current entering resistor 2 is smaller than resistor 1 because "resistor 1 consumed the charge".
- **Expected Evidence:** `SYSTEMATIC_MISCONCEPTION` (Matches `current_consumed_misconception`, Confidence $= 0.92$).
- **Expected Student Brain State:** Micro-skill `charge_conservation` drops from $0.50 \to 0.30$; $P(L_t)$ decreases.
- **Expected Diagnostic:** `MISCONCEPTION` (`current_consumed_misconception`).
- **Expected Governor Decision:** `SOCRATIC_COUNTEREXAMPLE`.
- **Expected Intervention:** Coach asks: "If charge was consumed in the first bulb, where would the electrons go? Remember conservation of charge. Let's inspect ammeters before and after bulb 1."

---

### Scenario 4: Single Careless Error / Transient Slip
- **Input Sequence:** Student with established mastery ($M_t = 82$) enters $I = 2.5\text{A}$ instead of $2.4\text{A}$ on a numerical calculation.
- **Expected Evidence:** `CALCULATION_SLIP` (Formula correct, arithmetic difference $< 5\%$, Confidence $= 0.40$).
- **Expected Student Brain State:** Minor slip penalty: $P(S)$ flagged, $P(L_t)$ drops slightly to $0.80$, status remains `MASTERED`.
- **Expected Diagnostic:** `SLIP` (Not a misconception).
- **Expected Governor Decision:** `GENTLE_PROMPT`.
- **Expected Intervention:** Coach prompts: "Double check your division for $12 / 5$." (No heavy remediation triggered).

---

### Scenario 5: Forgetting After Time Gap (Ebbinghaus Decay)
- **Input Sequence:** Student mastered Series Circuits ($M_t = 85$), then does not interact with the system for 21 days.
- **Expected Evidence:** System timer generates `TEMPORAL_DECAY_EVALUATION` ($\Delta t = 21$ days).
- **Expected Student Brain State:** $S_t$ decays from $0.95 \to 0.33$; $M_t$ drops from $85.0 \to 28.0$; Status changes to `AT_RISK`.
- **Expected Diagnostic:** `RETENTION_DECAY`.
- **Expected Governor Decision:** `SCHEDULE_SPACED_REVIEW`.
- **Expected Intervention:** Next session automatically inserts a 2-minute quick retrieval refresher before new topics.

---

### Scenario 6: Hint-Dependent Success
- **Input Sequence:** Student attempts a difficult resistor network problem, requests 3 sequential hints, and then enters the correct answer.
- **Expected Evidence:** `HINT_ASSISTED_SUCCESS` (Strength $= 0.30$, Confidence $= 0.50$).
- **Expected Student Brain State:** $P(L_t)$ increases slightly by $+0.04$ (heavily discounted); hint streak counter increments.
- **Expected Diagnostic:** `SCAFFOLDED_UNDERSTANDING` (Not yet independent).
- **Expected Governor Decision:** `REINFORCE_INDEPENDENT_TASK`.
- **Expected Intervention:** System presents an isomorphic question with similar topology but zero hints allowed.

---

### Scenario 7: Guessing on Multiple Choice
- **Input Sequence:** Student submits answer to a 4-option calculation question in $1.8$ seconds without opening formula scratchpad.
- **Expected Evidence:** `GUESS_SUSPECTED` (Confidence $= 0.25$, Guess penalty $= 0.25$).
- **Expected Student Brain State:** $P(G)$ flagged; $P(L_t)$ given near-zero increment ($+0.01$).
- **Expected Diagnostic:** `UNVERIFIED_GUESS`.
- **Expected Governor Decision:** `REQUEST_VERIFICATION`.
- **Expected Intervention:** Coach responds: "You answered very quickly! How did you calculate that value so fast?"

---

### Scenario 8: Prerequisite Gap $\to$ Automated Jump-Back
- **Input Sequence:** Student fails two consecutive tasks on Ohm's Law (`EC_05`). Micro-skill `potential_difference` is at $0.24$.
- **Expected Evidence:** `PREREQUISITE_FAILURE` (Confidence $= 0.88$).
- **Expected Student Brain State:** `EC_05` marked `BLOCKED`; DAG queries predecessors; finds `EC_02` (Voltage) mastery is only $42\%$.
- **Expected Diagnostic:** `PREREQUISITE_GAP` (`EC_02` is the root cause).
- **Expected Governor Decision:** `JUMP_BACK` (Target: `EC_02`).
- **Expected Intervention:** System switches active node to `EC_02`; Coach explains: "To master Ohm's Law, we need to make sure Voltage is rock solid first. Let's revisit electric pressure."

---

### Scenario 9: Remediation $\to$ Breakthrough Improvement
- **Input Sequence:** Following the Jump-Back in Scenario 8, the student completes Voltage remediation and re-tests on Ohm's Law, solving the calculation correctly unassisted.
- **Expected Evidence:** `REMEDIATION_SUCCESS` (Strength $= 0.90$, Confidence $= 0.90$).
- **Expected Student Brain State:** `EC_02` moves to `MASTERED` ($M_t = 82$); `EC_05` micro-skill recovers to $0.65$; `EC_05` status returns to `IN_PROGRESS`.
- **Expected Diagnostic:** `GAP_RESOLVED`.
- **Expected Governor Decision:** `RESUME_TARGET_CURRICULUM`.
- **Expected Intervention:** Coach congratulates: "Now that Voltage is clear, look how easily you solved Ohm's Law! Let's continue."

---

### Scenario 10: Multi-Component Circuit Simulation Transfer
- **Input Sequence:** Student is given a virtual Circuit Lab task: "Design a circuit with a 12V battery to illuminate two bulbs in parallel, drawing a total of 2.0A." Student places components, runs simulation.
- **Expected Evidence:** `SIMULATION_TARGET_REACHED` (MNA solver confirms $I_{total} = 2.0\text{A} \pm 0.02$, Confidence $= 0.98$).
- **Expected Student Brain State:** Application Mastery $= 95$; Experimental Mastery $= 90$; Overall $M_t = 92.0$.
- **Expected Diagnostic:** `EMPIRICAL_TRANSFER_CONFIRMED`.
- **Expected Governor Decision:** `AWARD_MASTERY_BADGE`.
- **Expected Intervention:** Visual Brain Map lights up node `EC_07` (Parallel Circuits) with gold mastery halo.
