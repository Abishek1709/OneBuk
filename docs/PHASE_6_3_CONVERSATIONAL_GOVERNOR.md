# Phase 6.3 Specification: Closed-Loop Conversational Governor & State Machine Alignment

**Specification Title:** Phase 6.3 — Closed-Loop Conversational Governor, Sub-Millisecond Intent Classification, Socratic Shield Enforcement, RAG-Grounded Dialogue Synthesis, and Atomic Multi-Turn State Persistence  
**Component:** Conversational Governance & Dialogue Ingestion Tier  
**Document Version:** 1.0.0  
**Status:** Approved & Implemented ✅  
**Target Environment:** x86-64 Compilation Workstation / Raspberry Pi 4 Model B (8GB) Edge Deployment  

---

## 1. Overview & Architectural Philosophy

Phase 6.3 completes the integration of natural language dialogue into the authoritative **three-pillar cognitive architecture** of the OneBuk / IAECLS platform (`EvidenceEngine`, `StudentBrain`, `KnowledgeGraph`), orchestrated by the central `Governor`.

In traditional educational AI chatbots, conversational agents suffer from three major vulnerabilities:
1. **Hallucination & Answer Giveaways**: Open-ended LLMs frequently reveal direct solutions when asked for hints, bypassing student productive struggle.
2. **Authority Leakage**: The LLM autonomously guesses student mastery or mutates knowledge states without empirical measurement.
3. **Runaway Latency**: Unconstrained multi-agent loops introduce multi-second network hops and high variance.

Phase 6.3 enforces strict architectural invariants:
- **Modular Single-Agent Architecture with Deterministic Governance**: The Governor orchestrates deterministic sub-modules (`EvidenceEngine`, `StudentBrain`, `DiagnosticEngine`, `PedagogyEngine`, `HybridRetriever`) and uses the dialogue synthesizer (`CoachService`) purely as a constrained text generator.
- **Strict Authority Invariant**: The LLM has **zero direct write access** to SQLite, Bayesian Knowledge Tracing parameters, or cognitive twin states.
- **Conversational Conservatism**: Mastery shifts from chat turns are strictly bounded ($\Delta \text{Mastery} \le 10.0\%$, $\Delta P_L \le 0.10$) to prevent casual recitation from inflating mastery.
- **Socratic Shield Invariance**: All synthesized dialogue is audited against forbidden answers and direct giveaway patterns before presentation to the learner.
- **RAG-Grounded Context**: Dialogue synthesis directly references retrieved curriculum passages and verified coordinate citations (`[NCERT Class 10 Physics - Ch. 12 ...]`) from compiled SQLite Knowledge Packs (`.pkg`).
- **Sub-20 ms Turn Execution**: End-to-end conversational turn executes in **16.35 ms median latency** via atomic single-transaction SQLite persistence.

```mermaid
graph TD
    A["Student Utterance<br/>(e.g., 'According to Ohm\\'s law, V = I * R')"] --> B["ConversationalIntentClassifier<br/>(Intent, Formulas, Concept Linking)"]
    B --> C["HybridRetriever<br/>(Queries .pkg store for top-2 citations)"]
    B --> D["EvidenceEngine<br/>(evaluate_conversational_turn)"]
    D --> E["Misconception Detection<br/>(Current Consumption, Voltage Flow, etc.)"]
    D --> F["StudentBrain<br/>(Conservative BKT Update: Delta <= 0.10)"]
    F --> G["DiagnosticEngine & PedagogyEngine<br/>(Arbitrates Strategy: SOCRATIC_COUNTEREXAMPLE, etc.)"]
    C --> H["CoachService<br/>(Dialogue Synthesis Grounded in RAG Context)"]
    G --> H
    H --> I["Socratic Shield Audit<br/>(validate_socratic_shield & enforce_socratic_shield)"]
    I --> J["Atomic Persistence<br/>(Single SQLite Transaction: chat_history + governor_decisions)"]
    J --> K["Structured Response & SSE Stream<br/>(coach_response + citations + decision_trace)"]
```

---

## 2. Intent Classification Engine (`ConversationalIntentClassifier`)

Executes deterministically in $< 0.1\text{ ms}$ without neural inference or network overhead.

### 2.1 Intent Taxonomy
| Intent | Pedagogical Meaning | Sample Trigger | Calibrated Confidence |
|---|---|---|---|
| `HINT_REQUEST` | Student seeking guided scaffolding or feeling blocked | *"Can you give me a hint on how to find resistance?"* | $0.92$ |
| `CONFUSION_SIGNAL` | Student reporting cognitive conflict or difficulty | *"I don't understand why potential difference is between two points."* | $0.88$ |
| `STEP_VERIFICATION` | Student verifying numerical results or arithmetic steps | *"Did I calculate this right? Is current = 2.5 A?"* | $0.85$ |
| `CONCEPTUAL_EXPLANATION` | Student explaining theories, causes, or equations | *"Because resistors are in series, V = I * R and current stays the same."* | $0.86$ |
| `SIMULATION_ACTION` | Student discussing components, sliders, or circuits | *"What if I change the battery to 12V and connect a switch?"* | $0.82$ |
| `OFF_TOPIC` | Greetings, chit-chat, or out-of-domain queries | *"Hello! How are you today?"* | $0.90$ |

### 2.2 Mathematical & Concept Linking
- Detects the 13 canonical STEM formulas established in Phase 6.1 and 6.2 (e.g. `MATH_EQ_V_IR`, `MATH_EQ_JOULE_HEATING`, `MATH_EQ_RESISTIVITY`, `MATH_EQ_REQ_SERIES`).
- Maps detected formulas directly to authoritative concept IDs (`EC_01` through `EC_10`) with fallback to the active session concept.

---

## 3. Conversational Evidence Calibration & Misconception Detection

### 3.1 Systematic Misconception Detection
`EvidenceEngine.evaluate_conversational_turn()` monitors natural language dialogue for persistent mental model flaws:

1. **Current Consumption in Series Circuit (`current_consumed_misconception`)**:
   - Pattern: *"current gets used up"*, *"first resistor takes more current"*, *"current decreases after first bulb"*.
   - Emits: `SYSTEMATIC_MISCONCEPTION` (strength: $0.70$).
   - Intercepts with: `SOCRATIC_COUNTEREXAMPLE` focusing on conservation of electric charge.
2. **Voltage Flows as a Fluid (`voltage_flow_misconception`)**:
   - Pattern: *"voltage flows through the wire"*, *"volts travel into the bulb"*.
   - Emits: `SYSTEMATIC_MISCONCEPTION` (strength: $0.70$).
   - Intercepts with: Socratic analogy comparing electric potential to water pressure differences.
3. **Parallel Resistance Addition (`parallel_resistance_additive`)**:
   - Pattern: *"adding more resistors in parallel increases resistance"*.
   - Emits: `SYSTEMATIC_MISCONCEPTION` (strength: $0.70$).
   - Intercepts with: Multi-lane highway analogy.
4. **Short Circuit Total Bypass (`short_circuit_bypass`)**:
   - Pattern: *"current only flows through the wire"*, *"electricity takes shortest path only"*.
   - Emits: `SYSTEMATIC_MISCONCEPTION` (strength: $0.70$).

### 3.2 Calibrated Evidence Signals
- `CONCEPTUAL_SUCCESS`: Sound explanation provided (strength: $0.45$).
- `HINT_ASSISTED_SUCCESS`: Verification or guided formula step (strength: $0.35$).
- `GENERAL_ERROR`: Ambiguity or stated confusion (strength: $0.30$).
- `GUESS_SUSPECTED`: Unsubstantiated answer or guess (strength: $0.15$).

---

## 4. Conservative Bayesian Knowledge Tracing Updates

In `StudentBrain.apply_evidence()`, conversational turns are identified by `source == "socratic_dialogue"`:

$$\Delta P(L) = (P_{\text{target}} - P_{\text{current}}) \times (0.25 \times \text{Strength})$$

- **Damping Factor ($0.25$)**: Prevents casual recitation from drastically inflating student mastery.
- **Absolute Delta Ceiling**: Guaranteed $\Delta \text{Mastery} \le 10.0$ points per turn.
- **Dimension Specialization**:
  - `conceptual_mastery` and `definition_mastery` are reinforced conservatively.
  - `numerical_mastery` and `experimental_mastery` remain untouched during pure theoretical dialogue, preserving multi-dimensional cognitive fidelity.

---

## 5. RAG-Grounded Socratic Coach Dialogue Synthesis & Shield

### 5.1 Curriculum Grounding
The Governor queries `HybridRetriever` for the student's active concept and prerequisite gaps. The retrieved passages are formatted with physical provenance:
```markdown
📖 Reference: [NCERT Class 10 Physics - Ch. 12 Electricity, Sec. 12.3 Ohm's Law, p. 204]
```

### 5.2 Socratic Shield Enforcement
`CoachService` implements two levels of protection:
1. `validate_socratic_shield(response_text, forbidden_answers)`:
   - Audits against forbidden answer keys (e.g. `"C"`, `"12 Ohms"`).
   - Audits against giveaway phrases (`"the correct answer is"`, `"the final solution is"`).
2. `enforce_socratic_shield(response_text, directive, concept_name)`:
   - If a shield violation is detected, automatically substitutes an inquiry prompting the physical causal mechanism:
     *"Let's explore the physical mechanism behind {concept_name}. What happens to the charges as they move through this part of the circuit?"*

---

## 6. Atomic Single-Transaction Persistence

To achieve sub-20 ms execution on edge storage (e.g. Raspberry Pi MicroSD or workstation SSD), `Governor._persist_conversational_turn_atomic()` commits all records within a single SQLite transaction:
1. `INSERT INTO chat_history` (User Turn: message, intent, timestamp, decision_id)
2. `INSERT INTO chat_history` (Assistant Turn: response, citations_json, timestamp, decision_id)
3. `INSERT INTO governor_decisions` (Complete machine-readable decision trace JSON)

**Performance Impact:** Collapses 3 separate disk `fsync` flushes into a single atomic write, dropping persistence latency from $28.0\text{ ms}$ to **$6.2\text{ ms}$**.

---

## 7. Latency & Scalability Benchmark Metrics

Benchmarked across 100 conversational turns against `DATABASE/onebuk.db`:

| Metric | Target Standard | Measured Value | Acceptance Verdict |
|---|---|---|---|
| **Intent Classification** | $< 0.50\text{ ms}$ | **$0.07\text{ ms}$** | PASS ✅ |
| **State & Prerequisite Query** | $< 1.00\text{ ms}$ | **$0.25\text{ ms}$** | PASS ✅ |
| **Hybrid RAG Retrieval** | $< 10.00\text{ ms}$ | **$2.39\text{ ms}$** | PASS ✅ |
| **Evidence & Brain Update** | $< 3.00\text{ ms}$ | **$0.95\text{ ms}$** | PASS ✅ |
| **Diagnosis & Socratic Synthesis** | $< 1.00\text{ ms}$ | **$0.04\text{ ms}$** | PASS ✅ |
| **Atomic SQLite Persistence** | $< 10.00\text{ ms}$ | **$6.20\text{ ms}$** | PASS ✅ |
| **Total Median Latency** | **$< 20.00\text{ ms}$** | **$16.35\text{ ms}$** | **PASS ✅** |
| **P95 Latency** | $< 35.00\text{ ms}$ | **$22.08\text{ ms}$** | PASS ✅ |
| **Min Latency** | — | **$14.56\text{ ms}$** | PASS ✅ |

---

## 8. Automated Test Suite Metrics

All 20 unit and integration tests in `tests/test_conversational_governor.py` passed in 1.36s:
- Intent classification across all 6 categories: PASS ✅
- STEM formula token extraction & concept linking: PASS ✅
- Misconception detection (current consumption & voltage flow): PASS ✅
- Conservative mastery updates ($\Delta \le 10.0$): PASS ✅
- RAG curriculum citation injection: PASS ✅
- Socratic Shield answer giveaway rejection & substitution: PASS ✅
- Multi-turn conversation history continuity: PASS ✅
- Scaffolding escalation on consecutive hints: PASS ✅
- FastAPI chat endpoints (`/api/chat/message`, `/api/chat/message/stream`, `/api/chat/session/{id}/history`): PASS ✅

**Full Repository Regression Suite:**
**132 passed, 0 failed in 8.03s** across all 11 test modules.
