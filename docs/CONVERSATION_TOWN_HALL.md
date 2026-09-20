# OneBuk Engineering Village Town Hall: The Continuous Conversational Learning Loop

**Date**: 2026-09-20  
**Location**: OneBuk Virtual Town Hall  
**Presiding**: Chief Architect & Conversation Architect  
**Participants**:
1. **Chief Architect** (System Integrity & Authority Boundary)
2. **Conversation Architect** (Dialogue State, Turn Planning & Repair)
3. **LLM Engineer** (Prompt Architecture, In-Context Learning & Inference Optimization)
4. **RAG Engineer** (Hybrid Retrieval, Query Expansion & Provenance)
5. **Backend Engineer** (FastAPI, SQLite Schema & Event Orchestration)
6. **Cognitive Systems Engineer** (Student Brain, BKT & Misconception Models)
7. **Educational Scientist** (Pedagogy, Representation Switching & Socratic Shield)
8. **QA Lead** (Test Harness, Multi-Turn Verification & Invariants)
9. **Student Simulator** (Persona Emulation, Edge Cases & Error Generation)
10. **UX Engineer** (Conversational Surface, Latency Perception & Micro-Interactions)
11. **Raspberry Pi Engineer** (Edge Constraints, ARM64 CPU, RAM Ceiling & Offline Mode)
12. **Performance Engineer** (TTFT, Token Streaming & Event Bus Latency)
13. **Security Engineer** (Prompt Injection Defense, Cognitive Safety & Data Isolation)
14. **Red Team Lead** (Adversarial Testing, Failure Pattern Hunting & Hallucination Audits)
15. **Innovation Engineer** (Multimodal Cross-System Bridges & OS Integration)

---

## 1. Opening Statement by Chief Architect

> **Chief Architect**: "Welcome team. We have a clear mandate from the Project Manager: *When a student uploads a textbook and simply talks, OneBuk must understand the conversation continuously, retrieve from the book, resolve references, detect goals, switch representations when the student is confused, recover when misunderstood, and act as the gateway into the entire OneBuk learning OS.*
> 
> Our audit (`docs/CONVERSATION_CURRENT_STATE_AUDIT.md`) delivered a harsh truth: our existing system passed synthetic single-turn unit tests, but fails on Turn 2 in a real conversation.
>
> Before we debate solutions, our **Absolute Authority Hierarchy** remains non-negotiable:
> - **Authoritative**: Evidence Engine, Student Brain, Knowledge Graph
> - **Decision**: Diagnostic Engine, Governor, Pedagogy Engine
> - **Surface**: Coach, LLM, UI
>
> The LLM must become more intelligent in interpretation, reference resolution, and synthesis, but **MUST NEVER directly write to authoritative learner state**. Now let's address the 17 core questions and compare architectural proposals."

---

## 2. Deliberation on the 17 Town Hall Inquiries

### Q1: Is our current intent classifier too shallow?
- **Conversation Architect**: "Painfully so. It has 8 flat enums and relies entirely on regexes for Electricity. It cannot distinguish between asking for a definition, asking for an analogy, asking for a derivation, asking for a real-world example, or asking for practice."
- **Educational Scientist**: "And worse, it cannot recognize cognitive failure modes like 'That's not what I asked' or repeated confusion after an explanation."
- **Consensus**: We need a deep, structured **Conversational Interpretation Layer** that parses intent, educational goal, question type, student affect, requested depth, and reference bindings in a unified semantic representation.

### Q2: Is retrieval happening before understanding?
- **RAG Engineer**: "Yes! In `governor.py` line 795, `active_retriever.retrieve(query=user_message)` executes raw lexical/dense search before anyone has resolved what 'it' or 'that' refers to! If the student asks 'Why does it bend?', we search for 'Why does it bend?' instead of 'Why does light ray bend during refraction in glass'. It is catastrophic retrieval blindness."
- **Consensus**: **Retrieval MUST follow understanding.** We must expand and rewrite the retrieval query based on resolved references and active conceptual focus.

### Q3: Does the LLM have enough context?
- **LLM Engineer**: "No. The LLM was receiving only the immediate single prompt or a raw template. It did not see the rolling dialog turns, the active discussion commitments, or what representations were previously attempted."
- **Consensus**: The LLM must receive a structured 7-layer context window including recent dialogue turns, current conceptual commitments, and active book chunk excerpts.

### Q4 & Q5: Are we giving the LLM too little or too much responsibility?
- **Chief Architect**: "Currently, we gave it too little responsibility where it excels (language understanding, reference resolution, empathy, adaptive re-explanation) and we relied on brittle regexes. Conversely, some developers attempted to let LLMs rate mastery directly, which violates our core invariants. The rule: LLM interprets and proposes; deterministic engines govern and record."

### Q6: Is conversation state first-class?
- **Backend Engineer**: "Currently it's just raw strings in SQLite `mcp_memory_store`. There is no structured entity representing the active thread, open questions, unresolved misconceptions, or conversational commitments."
- **Consensus**: We must establish a first-class `ConversationContext` dataclass persisted in SQLite.

### Q7: Is the current RAG actually conversational?
- **RAG Engineer**: "No. It is purely document-isolated single-turn RAG. A conversational RAG must support: (1) coreference query rewriting, (2) thread-based semantic scoping, (3) provenance preservation across turns, and (4) selective retrieval (only retrieve if the current turn actually needs new document evidence)."

### Q8: How should references ("it", "this", "that") be resolved?
- **Conversation Architect**: "By maintaining an active Entity Registry in the `ConversationContext`. When a turn introduces a concept (e.g. 'refraction'), entity ('light ray'), or component ('100-ohm resistor'), it is registered. An NLP/LLM coreference resolver maps anaphoric pronouns to the most salient entity."

### Q9: How should ambiguity be handled?
- **Conversation Architect**: "If the confidence of reference resolution is low (e.g. 'What if we double it?' when both voltage and resistance were discussed equally), the system must **ask a targeted clarification question** instead of hallucinating certainty."

### Q10: How should the system know when it failed to answer the question?
- **QA Lead**: "Through the **Response Validator** (Section 11) and by monitoring conversational repair signals ('That's not what I asked', 'You didn't understand me', 'You're repeating yourself')."

### Q11: How should conversation invoke the rest of OneBuk?
- **Innovation Engineer**: "The conversation must produce structured OS Action Directives:
  `{ "action": "LAUNCH_SIMULATION", "facility": "ray_optics", "params": {...} }`
  or `{ "action": "START_QUIZ", "concept_id": "EC_05" }`.
  The UI intercepts these actions and transitions smoothly."

### Q12: Can this work offline on Pi 4?
- **Raspberry Pi Engineer**: "Yes, provided we are disciplined:
  1. Use deterministic fast-paths for reference resolution and pattern matching where possible.
  2. Keep prompt sizes clamped (< 512 tokens).
  3. Support hybrid local models (e.g. `gemma:2b` or quantized llama-cpp GGUF) and graceful high-fidelity deterministic fallbacks when neural inference is throttled."

### Q13: What should be cached?
- **Performance Engineer**: "Compiled Knowledge Pack chunk indices, active concept DAG paths, recent turn interpretations, and tokenized query expansions."

### Q14 & Q15: What belongs in deterministic code vs. the LLM?
- **Chief Architect**:
  - **Deterministic**: BKT mastery updates, misconception diagnostic graphs, prerequisite checks, token rate limiting, citation verification, Socratic policy enforcement, database transactions.
  - **LLM**: Coreference resolution, natural language intent disambiguation, analogy synthesis, conversational empathy, adaptive re-framing.

### Q16 & Q17: What should be persisted vs. never persisted as authoritative truth?
- **Cognitive Systems Engineer**:
  - **Persisted as Authoritative**: Calibrated Evidence items, Student Brain BKT probabilities, documented prerequisite mastery, audited decision records.
  - **NEVER Persisted as Authoritative**: Raw LLM claims of student mastery, hallucinated grades, or ungrounded factual assertions.

---

## 3. Evaluation of Candidate Architectures

| Criteria | Arch A: Current Architecture | Arch B: Conversation-First Orchestrator | Arch C: 2-Pass (LLM Plan → Det → LLM Generate) | Arch D: Parallel State / Retrieval Planner | Arch E: Hybrid Fast-Path + Adaptive LLM (Recommended) |
|---|---|---|---|---|---|
| **Question Understanding** | ❌ Poor (8 regexes) | 🟡 Moderate | ✅ High (LLM deep) | ✅ High | ✅ **Superior (Hybrid semantic + LLM)** |
| **Reference Resolution** | ❌ None | 🟡 Basic heuristics | ✅ Full coreference | ✅ Full coreference | ✅ **Robust (Fast-path + LLM fallback)** |
| **Retrieval Precision** | ❌ Blind to context | 🟡 Medium | ✅ Rewritten query | ✅ Scoped RAG | ✅ **Targeted (Retrieval Planner)** |
| **Pi 4 Edge Latency** | ✅ Fast (<30ms) | 🟡 ~200ms | ❌ Slow (2 full LLM passes) | 🟡 ~450ms | ✅ **Sub-40ms fast-path / <800ms full** |
| **Zero-LLM Offline Mode** | ✅ Yes | ❌ No | ❌ No | ❌ No | ✅ **Full offline capability** |
| **Cognitive Safety** | ✅ High (rigid) | 🟡 Medium | ✅ Strict Governor | ✅ Strict Governor | ✅ **Absolute Authority Preserved** |
| **Adaptive Explanation** | ❌ Rigid Repeater | 🟡 Moderate | ✅ Good | ✅ High | ✅ **Full Representation Switcher** |
| **Cross-System Actions** | ❌ None | 🟡 Basic | ✅ Yes | ✅ Structured | ✅ **First-class Action Gateway** |

---

## 4. Unanimous Decision: Architecture E (Hybrid Fast-Path + Adaptive Conversational Engine)

The Engineering Village unanimously approves **Architecture E**:
1. **Conversational Interpretation Layer**:
   - Parses turn into a structured `TurnInterpretation` (intent, goal, topic, concept, question_type, affect, depth, resolved_references, requires_retrieval, response_mode, cross_system_action).
   - Fast-path deterministic parsing runs in < 2ms for canonical patterns.
   - LLM coreference resolution runs when ambiguity or complex multi-turn context is detected.
2. **First-Class 7-Layer `ConversationContext`**:
   - Tracks Immediate turns, Active Discussion, Document Provenance, Learner State, Longitudinal Memory, Active OS Actions, and Open Commitments.
3. **Retrieval Planner**:
   - Determines *if* retrieval is necessary.
   - Rewrites search queries using resolved entities and concepts.
   - Restricts retrieval to minimum sufficient context from the uploaded Knowledge Pack.
4. **Adaptive Response Planner**:
   - Selects pedagogical response mode (`DIRECT_ANSWER`, `ANALOGY`, `CONCRETE_EXAMPLE`, `COUNTEREXAMPLE`, `STEP_BY_STEP`, `SOCRATIC_GUIDANCE`, `REPRESENTATION_SWITCH`).
   - Tracks failed representations to prevent repetition.
5. **Response Validator**:
   - 15-point verification before emitting response to student.
6. **Cross-System Action Gateway**:
   - Emits structured commands to launch Simulation Lab, Challenge Arena, Brain Map, or Diagnostic Practice.
