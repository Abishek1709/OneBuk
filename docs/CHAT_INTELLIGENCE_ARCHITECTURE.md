# OneBuk / IAECLS — Chat Intelligence Architecture Specification
**Document ID:** DOC-CHAT-INTEL-002  
**Status:** IMPLEMENTED & VERIFIED  
**Target Hardware:** Raspberry Pi 4 (4GB/8GB) / Offline Edge  
**Companion Character:** Pip (AI Learning Companion) & Nova (Orchestration Signal)  

---

## 1. Executive Overview

The Chat Area in OneBuk / IAECLS is not a standalone chatbot. It is the real-time cognitive interface of an adaptive educational operating system. Every conversational turn executes a closed-loop pedagogical arbitration pipeline governed by Bayesian Knowledge Tracing (BKT), multi-turn conversation memory (MCP Episodic Buffer), Hybrid RAG retrieval from genuine curriculum textbooks, and the 12-member Council of Specialist Agents.

### Core Architectural Pillars
1. **Unified Intent Understanding (21 Canonical Categories)**: Real-time classification distinguishing direct questions, conceptual confusions, simulation demands, test requests, curriculum inquiries, and topic switches.
2. **Authoritative Active Context (`ActiveLearningContext`)**: Single source of truth tracking student ID, session ID, active book, chapter, topic, concept, and pedagogical mode.
3. **Staged Progressive Cognitive Streaming**:
   - **Stage 1: Pedagogical Grounding (< 30 ms)**: Deterministic emission of intent, target concept, BKT mastery, pedagogical strategy, textbook citation, and mental-model anchor.
   - **Stage 2: Progressive Socratic Elaboration**: Low-latency token generation with sliding-window Socratic Shield enforcement.
   - **Stage 3: Turn Finalization**: Atomic SQLite persistence, telemetry recording, and cross-system event dispatching to Agent Village.
4. **Adaptive Scaffolding Policy**: Low mastery students requesting explanations receive **direct, foundational explanations** (`FOUNDATIONAL_EXPLANATION`, `scaffolding_level="LOW"`). Socratic counterexamples are applied exclusively to active misconceptions and confusion signals, preventing student frustration.

---

## 2. Intent Understanding Engine

The `ConversationalIntentClassifier` (`backend/core/intent_classifier.py`) provides unified intent detection across 21 canonical categories with backward compatibility for legacy callers.

```mermaid
graph TD
    A[Student Utterance] --> B{Exact / Fast Path?}
    B -->|Greeting| C[Intent: GREETING -> Zero-LLM Fast Path]
    B -->|Gratitude/Closure| D[Intent: CLOSURE_OR_THANKS -> Zero-LLM]
    B -->|Topic Switch| E[Intent: TOPIC_SWITCH -> Context Switch]
    B -->|No| F[Multi-Domain Entity Resolution]
    F --> G[Dynamic DB Concept Lookup: dynamic_nodes / concepts]
    G --> H[21-Category Regex & Keyword Classifier]
    H --> I[IntentResult: canonical_intent, confidence, detected_concept_id]
```

### 2.1 The 21 Canonical Intent Categories

| Category | Description | Pedagogical Move | Scaffolding |
| :--- | :--- | :--- | :--- |
| `GREETING` | Salutations ("hi", "hello") | `GREETING` | Low (Bypassed) |
| `CURRICULUM_OVERVIEW` | Syllabus inquiry ("what is in this chapter") | `ROADMAP_OVERVIEW` | Low |
| `CONCEPT_EXPLANATION` | Direct inquiry ("what is electric current") | `FOUNDATIONAL_EXPLANATION` | Low |
| `DEEP_EXPLANATION` | Causal mechanism / derivation | `CAUSAL_MECHANISM` | Low |
| `CONCEPT_CLARIFICATION` | Clarifying specific relationship | `FOUNDATIONAL_EXPLANATION` | Low |
| `CONFUSION` | Confusion signal ("I am totally lost") | `RETEACH_PREREQUISITE` | High |
| `MISCONCEPTION` | Erroneous conceptual assertion | `SOCRATIC_COUNTEREXAMPLE` | High |
| `EXAMPLE_REQUEST` | Demand for real-world concrete application | `ANALOGY` | Low |
| `NUMERICAL_PROBLEM` | Calculation assistance inquiry | `SOLVE_PROBLEM` | Low |
| `PROBLEM_GUIDANCE` | Step-by-step problem coaching | `GUIDED_PRACTICE` | Moderate |
| `PRACTICE_REQUEST` | Practice exercise demand | `GUIDED_PRACTICE` | Low |
| `TEST_REQUEST` | Diagnostic test request | `DIAGNOSTIC_CHALLENGE` | Low |
| `ACTIVITY_REQUEST` | Hands-on activity demand | `SUGGEST_ACTIVITY` | Low |
| `SIMULATION_REQUEST` | Virtual laboratory simulation demand | `SUGGEST_ACTIVITY` | Low |
| `REVISION_REQUEST` | Spaced retrieval revision inquiry | `SPACED_REVIEW` | Low |
| `PROGRESS_REQUEST` | Mastery and progress check | `MASTERY_REVIEW` | Low |
| `TOPIC_SWITCH` | Switch to new chapter or domain | `TOPIC_SWITCH` | Low (Instant) |
| `BOOK_SWITCH` | Open different book | `BOOK_SWITCH` | Low (Instant) |
| `CONTEXT_CONTINUATION` | Advance to next logical concept | `FOUNDATIONAL_EXPLANATION` | Low |
| `FEEDBACK` | Feedback on explanation quality | `REPAIR_MODE` | Moderate |
| `GENERAL_QUESTION` | General non-curricular inquiry | `DIRECT_ANSWER` | Low |

---

## 3. Active Learning Context Lifecycle

The `ActiveContextStore` (`backend/core/active_context.py`) maintains persistent, SQLite-backed state (`active_learning_contexts` table) and exposes strict lifecycle methods:

```mermaid
stateDiagram-v2
    [*] --> READY: Context Initialized
    READY --> ACTIVE: activate_context()
    ACTIVE --> SUSPENDED: suspend_context() (Saved to suspended_learning_contexts)
    SUSPENDED --> ACTIVE: restore_context()
    ACTIVE --> ACTIVE: switch_topic() (New Topic / Book)
    ACTIVE --> ACTIVE: update_teaching_state() (Turn Execution)
    ACTIVE --> [*]: clear_invalid_context()
```

### Context Isolation Guarantee
When a learner switches from Physics (Electricity) to Chemistry (Matter in Our Surroundings), `switch_topic`:
1. Atomically resets the active `book_id`, `topic_id`, and `topic_label`.
2. Resolves the first concept of the new topic from `dynamic_nodes`.
3. Isolates RAG retrieval scope (`retrieval_scope = {"book_id": "39", "topic_id": "matter"}`).
4. Completely prevents physics citations (e.g., Ohm's law, circuits) from leaking into chemistry responses.

---

## 4. Staged Progressive Cognitive Streaming Pipeline

Each student query processed by `Governor.process_conversational_turn_stream` follows an authoritative 3-stage pipeline:

```mermaid
sequenceDiagram
    autonumber
    actor S as Student
    participant UI as ChatInterface (Frontend)
    participant Gov as Conversational Governor
    participant IC as Intent Classifier
    participant VC as Village Council
    participant Coach as CoachService
    participant DB as SQLite (onebuk.db)

    S->>UI: Types "What is electric current?"
    UI->>Gov: POST /api/chat/message/stream (SSE)
    Gov->>IC: classify(user_message)
    IC-->>Gov: IntentResult (CONCEPT_EXPLANATION, confidence=0.98)
    Gov->>Gov: resolve_concept_metadata(concept_id="EC_01")
    Gov->>Gov: Arbitrate Directive (FOUNDATIONAL_EXPLANATION, Scaffolding=LOW)
    Gov-->>UI: event: stage1_grounding (teaching_move, BKT score, citation, mental_model) [< 30ms]
    UI-->>S: Displays Pedagogical Grounding Card immediately
    
    alt If Intervention Required (Confusion / Simulation)
        Gov->>VC: plan_learning_intervention(intent, concept_id)
        VC-->>Gov: village_task + activity_card (/simulate/EC_01)
        Gov-->>UI: event: stage1_grounding includes village_task & activity_card
    end

    Gov->>Coach: generate_stream(directive, concept, rag_context)
    loop Token Streaming
        Coach-->>Gov: token
        Gov-->>UI: event: token (data: {"token": token})
        UI-->>S: Real-time word-by-word streaming
    end

    Gov->>DB: Atomic persistence (chat_history, governor_decisions)
    Gov->>VC: dispatch_event(TURN_COMPLETED)
    Gov-->>UI: event: done (TurnContract, decision_trace, telemetry)
```

---

## 5. Zero-LLM Fast Paths

To maximize Raspberry Pi 4 responsiveness and completely eliminate LLM hallucination and latency on conversational meta-actions, dedicated Zero-LLM fast paths are implemented:

1. **Greeting Fast Path (`IntentType.GREETING`)**:
   - Matches: `"hi"`, `"hello"`, `"good morning"`, `"hey Pip"`.
   - Action: Streams friendly greeting from Pip, invites inquiry, bypasses RAG and neural inference.
   - Latency: `< 2.5 ms`.
2. **Topic Switch Fast Path (`IntentType.TOPIC_SWITCH`)**:
   - Matches: `"Switch topic to Matter in Our Surroundings"`, `"Let's learn Magnetism instead"`.
   - Action: Switches `ActiveLearningContext`, initializes target concept, confirms switch without token delay.
   - Latency: `< 12 ms`.
3. **Gratitude & Closure (`IntentType.CLOSURE_OR_THANKS`)**:
   - Matches: `"thank you"`, `"thanks"`, `"got it now"`, `"bye"`.
   - Action: Warm closing affirmation, resets check-question state.
   - Latency: `< 2.0 ms`.

---

## 6. Socratic Shield Integrity

The Socratic Shield enforces strict pedagogical safety rules:
1. **Forbidden Direct Answer Filtering**: If a student is undergoing a diagnostic challenge (`DIAGNOSTIC_CHALLENGE`) or guided practice, final numerical calculations or answer letters are prohibited.
2. **Giveaway Phrase Detection**: Phrases like `"the correct answer is"` or `"the final solution is"` are automatically caught.
3. **Selective Bypassing for Zero-LLM / Explanations**: The shield does not flag or corrupt meta-discourse (greetings, topic switch confirmations) or direct foundational explanations requested by students.
