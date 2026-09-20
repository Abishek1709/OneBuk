# Comprehensive Current State Audit: Conversational Learning Loop

**Date**: 2026-09-20  
**Baseline Git Commit**: `6debac7`  
**Branch**: `main`  
**Author**: OneBuk Engineering Village (Chief Architect, Conversation Architect, Cognitive Systems Engineer, RAG Engineer, QA Lead)

---

## 1. Trace of the Current End-to-End Conversational Path

```
Student User Utterance
  │
  ▼
[1] HTTP POST /api/chat/message/stream (or /api/chat/message)
  │  • Payload: { student_id, session_id, message, concept_id, format, circuit_state }
  │
  ▼
[2] Governor: process_conversational_turn_stream()
  │  • Records raw message to MemoryControlPlane (EPISODIC_SHORT)
  │
  ▼
[3] Intent Classifier: classify(user_message, fallback_concept_id)
  │  • Hardcoded regexes match against keywords/formula patterns
  │  • Maps to flat IntentType enum (8 values)
  │  • Fallback to fallback_concept_id or "EC_01" if regexes miss
  │
  ▼
[4] Knowledge Graph & Student Brain State Lookup
  │  • Retrieves BKT state before: state_before = brain.get_concept_state(student_id, target_concept)
  │  • Retrieves prerequisite DAG: prereqs = kg.get_prerequisites(target_concept)
  │  • Checks for prerequisite gaps (< 70% mastery)
  │
  ▼
[5] Hybrid RAG Knowledge Retrieval
  │  • active_retriever.retrieve(query=user_message, top_k=2, active_concept_id=target_concept, prerequisite_gaps=prereqs)
  │  • CRITICAL FLAW: Query is raw user_message without reference resolution or conversational expansion!
  │
  ▼
[6] Conversational Evidence Evaluation
  │  • evidence_engine.evaluate_conversational_turn(student_id, session_id, target_concept, user_message, intent, ...)
  │  • Returns Evidence object (CONFIDENCE, FORMULA_ACCURACY, etc.)
  │
  ▼
[7] Student Brain Bayesian Update
  │  • state_after = brain.apply_evidence(evidence)
  │  • Updates Bayesian Knowledge Tracing (BKT) probability P(L_t)
  │
  ▼
[8] Diagnostic Engine & Pedagogy Arbitration
  │  • diagnosis = diagnostic.diagnose(evidence, state_after, student_id)
  │  • directive = pedagogy.arbitrate(diagnosis, state_after)
  │  • Strategy reassigned via basic if-else on IntentType
  │
  ▼
[9] Dialogue Role & Affective State
  │  • dialogue_manager.detect_affective_state(user_message) (regex on "frustrated", "confused", "curious")
  │  • dialogue_manager.determine_dialogue_role(...) -> COACH, MENTOR, EXAMINER
  │  • MCP recalls procedural lab and episodic memories (top 3 via keyword match)
  │
  ▼
[10] Stage 1 Immediate Grounding Emission (< 30ms)
  │  • Emits SSE event: { concept_id, intent, dialogue_role, strategy, mental_model_anchor, citation }
  │
  ▼
[11] Stage 2 Socratic Coach Token Generation
  │  • coach_svc.generate_stream(...)
  │  • Runs construct_socratic_prompt() -> Hardcoded regex physics templates or Ollama/Llama GGUF
  │  • Streams tokens via SSE deltas
  │  • CRITICAL FLAW: Rigid Socratic Shield forces questions even when student asks for explanations/examples!
  │
  ▼
[12] Turn Finalization & Persistence
  │  • Assistant response saved to SQLite (EPISODIC_SHORT)
  │  • Governor decision record persisted to db
  │
  ▼
[13] Frontend ChatInterface.jsx
     • Displays tokens progressively
     • Shows Curricular Citation Card and Governor Trace Inspector
```

---

## 2. In-Depth Audit of the 14 Critical Dimensions

### 1. What information enters?
- Raw text message string (`user_message`).
- `student_id` (integer).
- `session_id` (string).
- Optional `concept_id` (string e.g. "EC_01", passed explicitly from the UI dropdown/button).
- Optional `circuit_state` (JSON dictionary from the Circuit Lab simulation).
- No prior turn context, no conversational goal, and no multi-turn entity registry are passed in the request.

### 2. What information leaves?
- SSE stream containing:
  - `stage1_grounding`: `decision_id`, `cycle_id`, `concept_id`, `concept_name`, `intent`, `dialogue_role`, `affective_state`, `pedagogical_strategy`, `scaffolding_level`, `mastery_score`, `mental_model_anchor`, `citation`, `citations`.
  - `token`: individual text chunks from the coach service.
  - `stage3_completion`: latency breakdown, telemetry, and final decision record.
- In non-streaming mode: complete JSON trace with `coach_message`.

### 3. What context is preserved?
- Ephemeral turn text stored in `mcp_memory_store` as `EPISODIC_SHORT`.
- Persistent Bayesian Mastery score $P(L_t)$ in `student_concept_state`.
- History of Governor decisions in `governor_decisions` table.
- History of chat turns in `chat_history` table.

### 4. What context is lost?
- **Entity Resolution / Pronoun Bindings**: If Turn 1 mentions "a 100-ohm resistor connected across a 9V battery" and Turn 2 asks "What happens if we double it?", the binding of "it" to "resistance" or "voltage" is completely lost.
- **Active Conceptual Focus**: If the student moves from Ohm's Law to Series Circuits, the system does not track the conceptual trajectory or why the transition occurred.
- **Student's Underlying Educational Goal**: Whether the student wants a causal explanation, an analogy, a derivation, a numerical example, or a direct definition is not tracked across turns.
- **Unresolved Inquiries**: If the student expressed confusion three turns ago and the coach asked a question that was not answered, that pending inquiry is completely dropped.
- **Failed Explanations**: If an analogy or explanation failed to resolve the student's confusion, the system has no memory of which representation was tried.

### 5. Where does the LLM operate?
- In `CoachService.generate_stream()`:
  - When Ollama (`llama3`) or local GGUF is available, it streams text guided by `SYSTEM_PROMPT`.
  - However, `CoachService.construct_socratic_prompt()` heavily intercepts queries with hardcoded regex templates (lines 228–308 in `coach_service.py`), causing the deterministic semantic provider to bypass the LLM for many known queries.
  - **No LLM operates during Intent Classification, Reference Resolution, Retrieval Planning, or Response Validation.**

### 6. Where does retrieval operate?
- In `Governor.process_conversational_turn_stream()` line 795:
  `retrieved_chunks = active_retriever.retrieve(query=user_message, top_k=2, active_concept_id=target_concept, prerequisite_gaps=prereq_gaps)`
- Operates directly on the raw `user_message` string against the SQLite FTS5 index and dense embeddings.

### 7. Where is previous conversation considered?
- Superficial recall only:
  - `mcp.recall(query=user_message, memory_types=[MemoryType.PROCEDURAL_LAB.value, MemoryType.EPISODIC_CONSOLIDATED.value], limit=3)`
  - Uses simple keyword lexical matching against previous stored turns.
  - Recent turn history is NOT injected into the RAG query, NOT used to resolve pronouns, and NOT passed comprehensively to the LLM prompt.

### 8. Where are references such as "it", "that", "this" resolved?
- **NOWHERE.**
- There is literally zero reference resolution logic in the entire codebase.
- If a student asks "Why does it bend?", the RAG engine searches for `"Why does it bend?"`, matches nothing relevant, and defaults to whatever concept was clicked in the UI.

### 9. Where is current topic stored?
- In `session_id` and UI state.
- In `topic_world.py`, a single global `current_topic` is stored in memory.
- There is no conversational topic stack or topic drift detection.

### 10. Where is current concept stored?
- Stored as `concept_id` in the API payload, defaulting to `"EC_01"` if unspecified.
- If `intent_classifier.py` detects a keyword matching `CONCEPT_KEYWORDS`, it overwrites `detected_concept_id`.

### 11. Where is student confusion represented?
- In `intent_classifier.py` as `IntentType.CONFUSION_SIGNAL` (regex: "confused", "don't understand", "doesn't make sense").
- In `dialogue_manager.py` as `AffectiveState.CONFUSED`.
- In `student_concept_state` as an increase in uncertainty or evidence of misconception.
- **Defect**: Confusion is treated as a transient single-turn state rather than a persistent hurdle requiring a shift in pedagogical representation.

### 12. Where are unresolved questions represented?
- **NOWHERE.**
- The system has no data structure representing open student questions, unanswered coach prompts, or pending conversational commitments.

### 13. Where can the system invoke another OneBuk subsystem?
- The intent classifier has an enum `SIMULATION_ACTION`, but it does NOT trigger any API or UI transition. It simply outputs text mentioning the simulation.
- There is no structured action dispatch mechanism (e.g. `{ "action": "LAUNCH_SIMULATION", "target": "ray_optics" }`).

### 14. Where can the system accidentally answer the wrong question?
- **Retrieval Blindness**: When the student asks a short or follow-up question ("Why?", "What about glass?", "Give me an example"), the raw query fails to retrieve the correct book section.
- **Concept Misattribution**: Regex keyword matching in `intent_classifier.py` latches onto the first matching word. For example, in "Does voltage stay the same in a parallel circuit?", it might latch onto "voltage" (`EC_03`) rather than "parallel circuit" (`EC_07`).
- **Socratic Overreach / Interrogator Pattern**: When a student asks for a straightforward factual definition ("What is Snell's law?"), the Socratic Coach refuses to answer and asks "What do you think happens to light?", frustrating the student.
- **Repeater Pattern**: When a student says "I still don't understand", the system executes the exact same retrieval and repeats the foundational analogy without switching representations.

---

## 3. Concrete Failure Matrix: Observed Current Behaviors

| Test Turn | Current System Interpretation | Current System Action | Actual Student Need | Root Cause |
|---|---|---|---|---|
| "What is refraction?" | `QUESTION_INQUIRY` on `EC_01` (if electricity default) | Socratic counter-question: *"Let's examine foundational principles..."* | Direct, clear explanation grounded in the textbook | Socratic Overreach; rigid prompt directive |
| "Why does the light bend?" | `QUESTION_INQUIRY`, RAG queries `"Why does the light bend?"` | Retrieves irrelevant chunks; asks student about charge | Reference resolution missing; "the light" not bound to previous turn | No reference resolution layer |
| "Give me an example." | `HINT_REQUEST` or `OFF_TOPIC` | Generic hint prompt: *"Consider what happens physically..."* | Concrete real-world or numerical example from textbook | Intent taxonomy lacks `REQUEST_EXAMPLE` |
| "Can you show me?" | `OFF_TOPIC` or `CONFUSION_SIGNAL` | *"It is completely natural to find this tricky..."* | Cross-system action to launch Simulation Lab or Arena | No cross-system action dispatcher |
| "I still don't understand." | `CONFUSION_SIGNAL`, strategy `RETEACH_PREREQUISITE` | Repeats the exact same water pipe analogy | Representation switch (analogy → concrete diagram → guided breakdown) | No adaptive representation switcher |
| "That's not what I asked." | `CONFUSION_SIGNAL` or `OFF_TOPIC` | Asks the student another question about the same wrong concept | Conversation repair: apologize, reset focus, ask for clarification | No conversation repair handler |
| "Quiz me on this." | `OFF_TOPIC` | *"You've done excellent thinking today. What next?"* | Transition to Task Engine / Diagnostic Quiz | No conversational task gateway |

---

## 4. Audit Conclusion & Mandate

The current conversational stack is **turn-isolated, regex-bound, Socratic-rigid, and retrieval-blind for conversational context**. 

Passing previous unit tests gave a false sense of security because tests evaluated single synthetic turns with explicit `concept_id="EC_04"` passed in the request. In real human conversation with an uploaded PDF, **the conversational loop fails at turn 2**.

The system requires a **Conversational Interpretation Layer**, a **First-Class 7-Layer ConversationContext**, **Reference Resolution**, a **Retrieval Planner**, an **Adaptive Response Planner**, a **Response Validator**, and a **Cross-System Action Gateway**.
