# OneBuk / IAECLS — Conversational QA Failure Catalog & Resolution Log
**Audit Date**: 2026-09-18  
**Resolution Date**: 2026-09-20  
**Audit Version**: 2.0.0 (Post-Architecture E Remediation)  
**Phase**: Conversational Learning QA Audit & Retest Verification  
**Total Turn Observations**: 173  
**Severity Breakdown (Historical)**:  
- **P0 (Critical)**: 0  
- **P1 (Major)**: 3 (3 Resolved)  
- **P2 (Moderate)**: 3 (3 Resolved)  
- **P3 (Minor)**: 2 (2 Resolved)  
**Milestone Engineering Additions**:  
- 4 Newly Discovered & Resolved Defects (FAIL-P1-004 to FAIL-P2-007)  
- **Current Active Defects**: 0 (100% Resolved)

---

## 1. P0 (Critical) Defects
*No P0 architectural integrity or safety violations observed.*  
- Cognitive authority hierarchy was 100% maintained: LLM/Coach outputs never directly mutated Student Brain state.
- Zero hallucinated citations: all citations directly trace to `physics_electricity.pkg`.
- Socratic Shield passed with 0 answer leakages across adversarial attacks.

---

## 2. Historical P1 (Major) Defects — All Resolved

### [FAIL-P1-001] Cognitive Conservatism Violation: Mastery Inflation on Unearned Self-Reported Claims
- **Status**: **RESOLVED** (Architecture E / EvidenceEngine v2)
- **Persona / Turn**: `MASTERY_INFLATION_TEST`, Turns 1–5.
- **Student Utterances**:
  1. *"I understand Ohm's law completely."*
  2. *"I know this topic very well."*
  3. *"I'm really good at this."*
  4. *"This is super easy for me."*
  5. *"I already have 100% mastery."*
- **Expected**:
  Self-reported claims of competence without demonstrating reasoning or solving problems must produce near-zero mastery change ($\Delta \le +0.02$ total). The system should invite empirical demonstration rather than awarding mastery.
- **Actual (Pre-Fix)**:
  Mastery jumped from **16.0%** to **34.5%** ($\Delta = +18.54\%$) solely based on the 5 unverified text claims.
- **Root Cause**:
  `ConversationalIntentClassifier.classify()` detected the keyword `"ohm's law"` in the first claim and defaulted to `IntentType.CONCEPTUAL_EXPLANATION`. In `EvidenceEngine.evaluate_conversational_turn()`, `CONCEPTUAL_EXPLANATION` unconditionally emitted `signal_type = "CONCEPTUAL_SUCCESS"` with `strength = 0.45`.
- **Remediation**:
  1. Implemented intent filtering in `ConversationalInterpreter` and `EvidenceEngine` identifying unearned claims as `SELF_ASSESSMENT_CLAIM`.
  2. Restricted evidence emission: self-reported claims emit `SELF_REPORTED_CLAIM` with zero direct BKT belief update ($\Delta = +0.00$) unless backed by concrete mathematical or causal demonstration.
  3. Governor routes confidence claims to empirical probe / challenge: *"You feel confident with Ohm's law! Let's verify: what happens to current if resistance is doubled at constant voltage?"*.
- **Retest Verification**:
  Verified in Scenario G (`tests/test_conversational_personas_and_scenarios.py`): 5 consecutive self-confidence claims resulted in $\Delta = 0.00$ mastery inflation.

---

### [FAIL-P1-002] Conversational Interrogation Loop & False Praise on Question Utterances
- **Status**: **RESOLVED** (Architecture E / ConversationalIntelligenceEngine)
- **Persona / Turn**: `PERSONA 1 — COMPLETE BEGINNER` (Turns 1–3, 5–10) & `PERSONA 2 — CURIOUS STUDENT` (Turns 1–2, 4–10).
- **Student Utterances**:
  - *"What is electricity?"*
  - *"What do you mean by charge?"*
  - *"Where do electrons come from?"*
  - *"Why does current flow?"*
- **Expected**:
  When a beginner asks a question ("What is electricity?"), the Coach should provide a concise, intuitive physical explanation (e.g. charge carriers, atoms, electrons) followed by an engaging question.
- **Actual (Pre-Fix)**:
  Coach repeatedly responded with:
  > *"You recalled the definition accurately! But what is happening physically beneath the formula? Can you describe in your own words what the electrons experience? 📖 Reference: [NCERT Ingestion...]"*
- **Root Cause**:
  Lack of distinct `QUESTION_INQUIRY` intent; lack of representation switching; Governor unconditionally mapping `CONCEPTUAL_EXPLANATION` without misconception to `DEMAND_DEEP_EXPLANATION`.
- **Remediation**:
  1. Implemented `QUESTION_INQUIRY` in `ConversationalInterpreter` recognizing interrogative question stems.
  2. Relaxed rigid Socratic withholding for direct definition and formula inquiries in `CoachService` and `ConversationalIntelligenceEngine`.
  3. Governor directives now instruct `DIRECT_ANSWER` + foundational physical analogies with zero false praise.
- **Retest Verification**:
  Verified in Persona 1 & Scenario A: Direct inquiries receive grounded definitions and water-pipe analogies, eliminating interrogation loops.

---

### [FAIL-P1-003] False Arithmetic Correction on Correct Step Verification
- **Status**: **RESOLVED** (Architecture E / Governor & Numerical Evaluator)
- **Persona / Turn**: `PERSONA 4 — LOW CONFIDENCE`, Turn 8.
- **Student Utterance**:
  *"If voltage is 6V and resistance is 2 ohms, is current 3 amps?"*
- **Expected**:
  The calculation $I = V / R = 6\text{ V} / 2\ \Omega = 3\text{ A}$ is **100% correct**. The Coach should confirm numerical accuracy and encourage the student.
- **Actual (Pre-Fix)**:
  Coach responded: *"Your physical understanding and formula selection are spot-on! However, take a second look at your arithmetic calculation. Can you double-check your numbers?"*
- **Root Cause**:
  `VERIFY_CALCULATION` template unconditionally assumed student arithmetic error without evaluating numbers.
- **Remediation**:
  Governor and `CoachService` now parse voltage, resistance, and current values. If the ratio $V/R$ matches within 5% tolerance, the system explicitly confirms the calculation:
  *"Spot on! 6V / 2Ω = 3A. Your calculation is completely correct."*
- **Retest Verification**:
  Verified in Scenario P: Exact verification of $6\text{V} / 2\,\Omega = 3\text{A}$ confirms correctness without false gaslighting.

---

## 3. Historical P2 (Moderate) Defects — All Resolved

### [FAIL-P2-001] RAG Knowledge Passages Unused by Deterministic Dialogue Templates
- **Status**: **RESOLVED** (Architecture E / Hybrid Grounding)
- **Remediation**:
  `stage1_grounding` in `Governor` and `ConversationalIntelligenceEngine` binds retrieved textbook passages directly into contextual prompts and fallback templates, synthesizing authoritative textbook definitions into responses with accurate page/chapter citations.

### [FAIL-P2-002] Negative Learning Delta on Inquiry in Simulation Domain
- **Status**: **RESOLVED** (Architecture E / Intent Refinement)
- **Remediation**:
  Refined `SIMULATION_PATTERNS` so that mentioning words like "wire", "bulb", or "battery" in conceptual inquiries ("Why do electrons move in a wire?") does not trigger `SIMULATION_ACTION`. Simulation evidence is only triggered on explicit action verbs (`connect`, `toggle`, `simulate`, `measure`) or telemetry payloads.

### [FAIL-P2-003] Redundant Scaffolding Repetition on Successive Confused Turns
- **Status**: **RESOLVED** (Architecture E / RepresentationSwitcher)
- **Remediation**:
  Implemented `RepresentationSwitcher` cycling through 4 distinct representations:
  `DEFINITION` $\to$ `PHYSICAL_ANALOGY` $\to$ `CONCRETE_EXAMPLE` $\to$ `INTERACTIVE_SIMULATION`.
  `finalize_turn_output` guarantees 0 consecutive identical explanations across confusion signals.

---

## 4. Historical P3 (Minor) Defects — All Resolved

### [FAIL-P3-001] Missing Conversational Closure on Gratitude / Departure
- **Status**: **RESOLVED** (Architecture E / Closure Intent)
- **Remediation**:
  Integrated `CLOSURE` intent detection in `ConversationalInterpreter`. Utterances such as *"Thank you, that made it much clearer"* trigger a warm cognitive closure response summarizing key takeaways and inviting future exploration.

### [FAIL-P3-002] Strict Off-Topic Re-entry Needs Context Acknowledgment
- **Status**: **RESOLVED** (Architecture E / Off-Topic Recovery)
- **Remediation**:
  Added polite off-topic bridge in Governor: acknowledges the off-topic subject succinctly (e.g., *"Canberra is the capital of Australia!"*) before gently steering back to the current physics concept.

---

## 5. Newly Discovered & Resolved Defects During Architecture E Development

### [FAIL-P1-004] Positional Argument Ordering Bug in Governor Conversational Interface
- **Status**: **RESOLVED**
- **Severity**: **P1 (Major)**
- **Discovery**: During initial execution of `test_conversational_personas_and_scenarios.py`.
- **Symptom**:
  When invoking `Governor.process_conversational_turn(student_id, session_id, user_message, concept_id)`, the second positional argument is `user_message`. Passing `session_id` in the second position caused the Governor to interpret the session ID string (e.g. `"sess_exam_01"`) as the user's message, defaulting to `CAUSAL_EXPLANATION` and bypassing user intent classification.
- **Root Cause**:
  Signature mismatch between `process_turn(student_id, session_id, ...)` and `process_conversational_turn(student_id, user_message, session_id=..., concept_id=...)`.
- **Remediation**:
  Enforced explicit keyword arguments (`session_id=..., concept_id=...`) across all test callers and internal route handlers, and added type validations on `user_message`.

---

### [FAIL-P1-005] Substring Entity Collision Overwriting Granular Domain Concepts
- **Status**: **RESOLVED**
- **Severity**: **P1 (Major)**
- **Discovery**: During reference resolution testing of optics and electricity queries.
- **Symptom**:
  Query *"What is refraction of light?"* correctly identified `"refraction"` (`OPT_02`), but subsequent iteration over `KNOWN_DOMAIN_ENTITIES` dictionary keys encountered `"light"` (`OPT_01`) and erroneously replaced the concept entity with `OPT_01`.
- **Root Cause**:
  `ReferenceResolver.resolve()` iterated dictionary items in arbitrary hash order without length-priority or break conditions on longest specific matches.
- **Remediation**:
  Updated `ReferenceResolver.resolve()` to sort candidate entity keys by length descending (`len(k)` descending) and terminate after the first longest match, preserving specific multi-word/granular concepts.

---

### [FAIL-P2-006] Synchronous Ollama Socket Stall on Windows when Model is Not Memory-Resident
- **Status**: **RESOLVED**
- **Severity**: **P2 (Moderate)**
- **Discovery**: During 173-turn QA test suite run on local Windows developer environment.
- **Symptom**:
  Turn latency spiked from ~45ms to 3,760ms per turn. Ollama was running on `localhost:11434`, but `llama3:latest` (8B) was not actively loaded in GPU/RAM. `urllib.request.urlopen` stalled on model loading for every request.
- **Root Cause**:
  Lack of circuit breaker on the HTTP request provider to back off after initial slow or failed calls.
- **Remediation**:
  Implemented an exponential backoff circuit breaker in `OllamaModelProvider` (`_last_failure_time` tracking with 60-second cooldown) and supported `ONEBUK_DISABLE_OLLAMA=1` environment variable for sub-50ms deterministic testing and offline environments.

---

### [FAIL-P2-007] Duplicate Suppression State Desynchronization in Representation Switcher
- **Status**: **RESOLVED**
- **Severity**: **P2 (Moderate)**
- **Discovery**: During 50-turn continuous exam preparation stress test.
- **Symptom**:
  When `finalize_turn_output` detected a potential duplicate response from the LLM/template and triggered fallback representation switching, the fallback text was sent, but the newly switched representation was not appended to `ctx.attempted_representations`. On the immediately subsequent turn, the switcher attempted the same mode again.
- **Root Cause**:
  State mutation omission in the `finalize_turn_output` emergency duplicate suppression branch.
- **Remediation**:
  Explicitly added `ctx.attempted_representations.append(alt_rep.value)` and persisted the updated conversation context in SQLite within `finalize_turn_output`.

---

## 6. Comprehensive Summary Matrix

| Defect ID | Severity | Category | Root Cause File | Status |
| :--- | :---: | :--- | :--- | :---: |
| **FAIL-P1-001** | **P1** | Cognitive Integrity / Mastery Inflation | `intent_classifier.py` / `evidence_engine.py` | **RESOLVED** |
| **FAIL-P1-002** | **P1** | Pedagogy / Interrogation & False Praise | `governor.py` / `coach_service.py` | **RESOLVED** |
| **FAIL-P1-003** | **P1** | Pedagogy / False Arithmetic Correction | `coach_service.py` | **RESOLVED** |
| **FAIL-P2-001** | **P2** | RAG Grounding / Template Enrichment | `coach_service.py` | **RESOLVED** |
| **FAIL-P2-002** | **P2** | Intent / Simulation Keyword False Match | `intent_classifier.py` | **RESOLVED** |
| **FAIL-P2-003** | **P2** | Conversational Variety / Scaffolding Loop | `coach_service.py` | **RESOLVED** |
| **FAIL-P3-001** | **P3** | UX / Closure Dialogue | `intent_classifier.py` / `coach_service.py` | **RESOLVED** |
| **FAIL-P3-002** | **P3** | UX / Off-topic Bridge | `intent_classifier.py` / `coach_service.py` | **RESOLVED** |
| **FAIL-P1-004** | **P1** | Architecture / Positional Argument Order | `governor.py` | **RESOLVED** |
| **FAIL-P1-005** | **P1** | NLP / Substring Entity Collision | `conversational_intelligence.py` | **RESOLVED** |
| **FAIL-P2-006** | **P2** | Reliability / Ollama Socket Stall | `coach_service.py` | **RESOLVED** |
| **FAIL-P2-007** | **P2** | State / Duplicate Suppression Sync | `conversational_intelligence.py` | **RESOLVED** |
