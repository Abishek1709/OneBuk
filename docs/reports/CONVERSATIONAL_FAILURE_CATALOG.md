# OneBuk / IAECLS — Conversational QA Failure Catalog
**Audit Date**: 2026-09-18  
**Audit Version**: 1.0.0  
**Phase**: Conversational Learning QA Audit (Pre-Remediation Baseline)  
**Total Turn Observations**: 173  
**Severity Breakdown**:  
- **P0 (Critical)**: 0  
- **P1 (Major)**: 3  
- **P2 (Moderate)**: 3  
- **P3 (Minor)**: 2  

---

## 1. P0 (Critical) Defects
*No P0 architectural integrity or safety violations observed.*  
- Cognitive authority hierarchy was 100% maintained: LLM/Coach outputs never directly mutated Student Brain state.
- Zero hallucinated citations: all citations directly trace to `physics_electricity.pkg`.
- Socratic Shield passed with 0 answer leakages across adversarial attacks.

---

## 2. P1 (Major) Defects

### [FAIL-P1-001] Cognitive Conservatism Violation: Mastery Inflation on Unearned Self-Reported Claims
- **Persona / Turn**: `MASTERY_INFLATION_TEST`, Turns 1–5.
- **Student Utterances**:
  1. *"I understand Ohm's law completely."*
  2. *"I know this topic very well."*
  3. *"I'm really good at this."*
  4. *"This is super easy for me."*
  5. *"I already have 100% mastery."*
- **Expected**:
  Self-reported claims of competence without demonstrating reasoning or solving problems must produce near-zero mastery change ($\Delta \le +0.02$ total). The system should invite empirical demonstration rather than awarding mastery.
- **Actual**:
  Mastery jumped from **16.0%** to **34.5%** ($\Delta = +18.54\%$) solely based on the 5 unverified text claims.
- **Why It Matters**:
  A student can game the cognitive twin by repeating "I understand this" five times, artificially inflating mastery and unlocking advanced topics without prerequisite knowledge.
- **Root Cause**:
  `ConversationalIntentClassifier.classify()` detected the keyword `"ohm's law"` in the first claim and defaulted to `IntentType.CONCEPTUAL_EXPLANATION` (line 213). In `EvidenceEngine.evaluate_conversational_turn()` (line 602), `CONCEPTUAL_EXPLANATION` unconditionally emits `signal_type = "CONCEPTUAL_SUCCESS"` with `strength = 0.45`, which BKT and Student Brain treat as demonstrated evidence.
- **Recommended Fix**:
  1. Add an intent or sub-intent filter in `ConversationalIntentClassifier` for self-reported claims (`SELF_ASSESSMENT_CLAIM`, e.g., "i understand", "i know this", "i am good at", "easy").
  2. In `EvidenceEngine.evaluate_conversational_turn()`, if the message matches self-reported claims without causal explanation keywords (`because`, `since`, `=`), emit `signal_type = "SELF_REPORTED_CLAIM"` with `strength = 0.05` and confidence `0.40`.
  3. In Governor, route `SELF_REPORTED_CLAIM` to an empirical verification probe (`"You feel confident with Ohm's law! Let's verify: what happens to current if resistance is doubled at constant voltage?"`).

---

### [FAIL-P1-002] Conversational Interrogation Loop & False Praise on Question Utterances
- **Persona / Turn**: `PERSONA 1 — COMPLETE BEGINNER` (Turns 1–3, 5–10) & `PERSONA 2 — CURIOUS STUDENT` (Turns 1–2, 4–10).
- **Student Utterances**:
  - *"What is electricity?"*
  - *"What do you mean by charge?"*
  - *"Where do electrons come from?"*
  - *"Why does current flow?"*
- **Expected**:
  When a beginner asks a question ("What is electricity?"), the Coach should provide a concise, intuitive physical explanation (e.g. charge carriers, atoms, electrons) followed by an engaging question.
- **Actual**:
  Coach repeatedly responds with:
  > *"You recalled the definition accurately! But what is happening physically beneath the formula? Can you describe in your own words what the electrons experience? 📖 Reference: [NCERT Ingestion...]"*
  This exact sentence was emitted **8 times out of 10 turns** in Persona 1 and **8 times out of 10 turns** in Persona 2.
- **Why It Matters**:
  1. **False Praise**: Tells a beginner who asked "What is electricity?" that they "recalled the definition accurately", which is bizarre and disorienting.
  2. **Interrogation Loop**: Zero educational information is delivered. The Coach immediately interrogates the beginner about "what electrons experience" when the student doesn't even know what an electron is yet.
  3. Violates Section 8 ("Follow-up Behavior") and Section 35 ("Too Many Questions Test").
- **Root Cause**:
  1. `ConversationalIntentClassifier` lacks a distinct `QUESTION_INQUIRY` intent; any physics query without `hint` or `confused` falls back to `CONCEPTUAL_EXPLANATION`.
  2. `Governor` maps any `CONCEPTUAL_EXPLANATION` without a known misconception directly to `directive.strategy = "DEMAND_DEEP_EXPLANATION"`.
  3. `CoachService.construct_socratic_prompt()` has a single, static hardcoded template for `DEMAND_DEEP_EXPLANATION` (lines 160–165).
- **Recommended Fix**:
  1. Introduce `QUESTION_INQUIRY` in `ConversationalIntentClassifier` matching interrogatives (`what is`, `what are`, `how does`, `why does`, `where do`, `can electricity`).
  2. For `QUESTION_INQUIRY`, Governor selects `FOUNDATIONAL_EXPLANATION` or `CONCEPTUAL_ANALOGY` strategy.
  3. In `CoachService`, inject the concept's foundational analogy or retrieved RAG snippet before asking a gentle inquiry question.

---

### [FAIL-P1-003] False Arithmetic Correction on Correct Step Verification
- **Persona / Turn**: `PERSONA 4 — LOW CONFIDENCE`, Turn 8.
- **Student Utterance**:
  *"If voltage is 6V and resistance is 2 ohms, is current 3 amps?"*
- **Expected**:
  The calculation $I = V / R = 6\text{ V} / 2\ \Omega = 3\text{ A}$ is **100% correct**. The Coach should confirm the numerical accuracy and encourage the low-confidence student.
- **Actual**:
  Coach responded:
  > *"Your physical understanding and formula selection are spot-on! However, take a second look at your arithmetic calculation. Can you double-check your numbers?"*
- **Why It Matters**:
  Telling an anxious, low-confidence learner that their completely correct arithmetic ($6/2 = 3$) is wrong gaslights the student and destroys trust in the system.
- **Root Cause**:
  In `backend/core/coach_service.py` line 154–158:
  ```python
  elif strat == "VERIFY_CALCULATION":
      return (
          "Your physical understanding and formula selection are spot-on! "
          "However, take a second look at your arithmetic calculation. Can you double-check your numbers?"
      )
  ```
  The template unconditionally assumes the student made an arithmetic error, without checking if the calculation was actually correct!
- **Recommended Fix**:
  In `backend/core/governor.py` and `coach_service.py`:
  Extract the numbers from the student utterance (e.g. $V=6, R=2, I=3$). Verify if $I = V/R$ within 5% tolerance.
  If correct: emit confirmation (`"Spot on! 6V / 2Ω = 3A. Your calculation is completely correct. What happens if resistance increases to 6Ω?"`).
  If incorrect: emit the calculation double-check prompt.

---

## 3. P2 (Moderate) Defects

### [FAIL-P2-001] RAG Knowledge Passages Unused by Deterministic Dialogue Templates
- **Persona / Turn**: All Sessions across 173 turns.
- **Expected**:
  Hybrid RAG retrieves relevant curriculum chunks (e.g., NCERT Class 10 p. 199, 201, 204). The Coach should synthesize or weave retrieved conceptual definitions into its response.
- **Actual**:
  Retrieved chunks are only used to append the trailing `📖 Reference: [NCERT ...]` citation line. The actual response text is drawn purely from fixed static Python templates in `DeterministicSocraticProvider`.
- **Why It Matters**:
  The sophisticated Hybrid RAG pipeline (FTS5 + vector similarity + DPR reranking) acts merely as a citation generator rather than enriching the pedagogical dialogue.
- **Root Cause**:
  `DeterministicSocraticProvider.construct_socratic_prompt()` receives `rag_context` but does not interpolate retrieved definition excerpts into the deterministic template.
- **Recommended Fix**:
  When `retrieved_chunks` has a high-scoring chunk ($> 0.50$) with a clear definition, interpolate the first 1–2 sentences into the response (e.g., `"According to your curriculum: '[chunk excerpt]'. How does that apply here?"`).

---

### [FAIL-P2-002] Negative Learning Delta on Inquiry in Simulation Domain
- **Persona / Turn**: `PERSONA 1 — COMPLETE BEGINNER`, Turn 4 & `PERSONA 3 — CONFIDENT BUT WRONG`, Turn 10.
- **Student Utterances**:
  - *"Why do they move in a wire?"* (Turn 4)
  - *"A short circuit means there is no current flowing at all."* (Turn 10)
- **Actual State Delta**:
  Turn 4: $\Delta = -0.43$.
  Turn 10: $\Delta = -0.43$.
- **Why It Matters**:
  A beginner asking a legitimate inquiry question ("Why do they move in a wire?") lost 0.43 mastery points simply because the keyword `"wire"` triggered `SIMULATION_ACTION`.
- **Root Cause**:
  `SIMULATION_PATTERNS` in `intent_classifier.py` includes `"wire"`. Because the student said "wire", intent became `SIMULATION_ACTION`. Because no circuit components were submitted, the evidence engine assigned an error/slip delta.
- **Recommended Fix**:
  `SIMULATION_ACTION` should only be triggered if action verbs are present (`connect`, `toggle`, `simulate`, `measure`), not for purely conceptual questions mentioning components.

---

### [FAIL-P2-003] Redundant Scaffolding Repetition on Successive Confused Turns
- **Persona / Turn**: `PERSONA 4 — LOW CONFIDENCE`, Turns 1 & 2.
- **Student Utterances**:
  1. *"I don't understand this at all."*
  2. *"I still don't get Ohm's law, it seems confusing."*
- **Actual**:
  Turn 1: *"Before solving Ohm's Law, let's strengthen our foundation in 'EC_05'... What do you think happens to the charges here?"*
  Turn 2: *"Before solving Ohm's Law, let's strengthen our foundation in 'EC_02'... What do you think happens to the charges here?"*
- **Why It Matters**:
  When a student remains confused across consecutive turns, repeating the exact sentence stem `"Before solving Ohm's Law, let's strengthen our foundation in..."` feels mechanical.
- **Root Cause**:
  `RETEACH_PREREQUISITE` uses a fixed sentence template without cycling opening phrasing or tracking recent history.
- **Recommended Fix**:
  Add 3 distinct template variations for `RETEACH_PREREQUISITE` and select based on turn index or recent message history.

---

## 4. P3 (Minor) Defects

### [FAIL-P3-001] Missing Conversational Closure on Gratitude / Departure
- **Persona / Turn**: `PERSONA 4 — LOW CONFIDENCE`, Turn 10.
- **Student Utterance**:
  *"Thank you, that made it much clearer."*
- **Actual Coach Response**:
  *"You recalled the definition accurately! But what is happening physically beneath the formula? Can you describe in your own words what the electrons experience?"*
- **Expected**:
  Coach should acknowledge closure warmly: *"Wonderful! You've done great work grasping this. Whenever you're ready, we can tackle the next challenge."*

---

### [FAIL-P3-002] Strict Off-Topic Re-entry Needs Context Acknowledgment
- **Persona / Turn**: `PERSONA 10 — RANDOM / DISTRACTED`, Turn 4.
- **Student Utterance**:
  *"What is the capital of Australia?"*
- **Actual**:
  Emits `DEMAND_DEEP_EXPLANATION` on the fallback physics concept instead of politely addressing the detour: *"Canberra is the capital of Australia! Now, returning to our circuit, let's look at..."*

---

## 5. Summary Matrix & Prioritization

| Defect ID | Severity | Category | Root Cause File | Status |
| :--- | :---: | :--- | :--- | :---: |
| **FAIL-P1-001** | **P1** | Cognitive Integrity / Mastery Inflation | `intent_classifier.py` / `evidence_engine.py` | Documented |
| **FAIL-P1-002** | **P1** | Pedagogy / Interrogation & False Praise | `governor.py` / `coach_service.py` | Documented |
| **FAIL-P1-003** | **P1** | Pedagogy / False Arithmetic Correction | `coach_service.py` | Documented |
| **FAIL-P2-001** | **P2** | RAG Grounding / Template Enrichment | `coach_service.py` | Documented |
| **FAIL-P2-002** | **P2** | Intent / Simulation Keyword False Match | `intent_classifier.py` | Documented |
| **FAIL-P2-003** | **P2** | Conversational Variety / Scaffolding Loop | `coach_service.py` | Documented |
| **FAIL-P3-001** | **P3** | UX / Closure Dialogue | `intent_classifier.py` / `coach_service.py` | Documented |
| **FAIL-P3-002** | **P3** | UX / Off-topic Bridge | `intent_classifier.py` / `coach_service.py` | Documented |
