# OneBuk / IAECLS ? Staged Progressive Cognitive Streaming Architecture

**Document Title:** Technical Architecture & Wire Protocol Specification  
**System:** OneBuk / IAECLS (Immersive Adaptive Evolution Co-Learning System)  
**Version:** 2.0 (Post-Town Hall Milestone)  
**Status:** ARCHITECTURAL SPECIFICATION & RATIFIED STANDARD  
**Authors:** Dr. Elena Vance (Chief Architect), Siddharth Rao (Backend Architect), Dr. Aris Thorne (LLM Lead)  

---

## 1. Architectural Philosophy & Governing Invariants

The OneBuk architecture separates **cognitive authority** from **linguistic articulation**:

```
+-----------------------------------------------------------------------------------+
|                           THE COGNITIVE AUTHORITY CORE                            |
|                                                                                   |
|  [ Student Input ]                                                                |
|         |                                                                         |
|         v                                                                         |
|  +--------------------+    +--------------------+    +-------------------------+  |
|  |  Intent Classifier | -> | Hybrid Retriever   | -> | Evidence Engine         |  |
|  |  (Domain Detection)|    | (NCERT + Graph)    |    | (Multimodal Evidence)   |  |
|  +--------------------+    +--------------------+    +-------------------------+  |
|                                                                   |               |
|                                                                   v               |
|  +--------------------+    +--------------------+    +-------------------------+  |
|  | Pedagogical Strategy| <- | Misconception Model| <- | Bayesian Student Brain  |  |
|  | Selection (Governor)|    | & Diagnostic Engine|    | (5-Dimension Mastery)   |  |
|  +--------------------+    +--------------------+    +-------------------------+  |
|            |                                                                      |
|            |  COMPLETION IN < 13 MILLISECONDS (Pi 4) / < 8 MILLISECONDS (PC)     |
+------------|----------------------------------------------------------------------+
             |
             v
+-----------------------------------------------------------------------------------+
|                        STAGED PROGRESSIVE STREAMING ENGINE                        |
|                                                                                   |
|  STAGE 1: Immediate Pedagogical Grounding (< 30 ms)                               |
|  Delivers verified curriculum citation, cognitive strategy badge,                 |
|  and conceptual mental-model analogy directly to the wire over SSE.                |
|                                                                                   |
|  STAGE 2: Progressive Socratic Elaboration (Streaming)                            |
|  Streams tokens from llama.cpp / Gemma-3 through the in-flight Socratic Shield    |
|  at native CPU inference speeds (3.25 - 50.0 tokens/sec).                         |
|                                                                                   |
|  ZERO-LLM FAST PATH:                                                              |
|  Deterministic evaluation of arithmetic ($V=IR$), direct terminology,            |
|  or simple acknowledgements completes in < 20 ms with ZERO LLM invocation.        |
+-----------------------------------------------------------------------------------+
```

### Governing Invariants
1. **Invariant 1: Absolute Cognitive Hierarchy**  
   `Evidence -> Student Brain -> Knowledge Graph -> Diagnostic/Governor/Pedagogy -> Coach/LLM/UI`.  
   The LLM is NEVER the source of truth for student mastery, misconceptions, or pedagogical intent.
2. **Invariant 2: Zero Fake Intelligence**  
   Every character emitted in Stage 1 is grounded in verified NCERT curriculum data and Knowledge Graph relationships. No canned "Thinking..." status cards.
3. **Invariant 3: True Wire-Level Streaming**  
   Streaming must occur at the token generator level over Server-Sent Events (SSE) with `Transfer-Encoding: chunked`, `X-Accel-Buffering: no`, and explicit socket flushing.
4. **Invariant 4: Fail-Safe Pedagogical Fallback**  
   If the LLM process hangs, aborts, or is terminated by the Socratic Shield, the Governor falls back instantly to a pre-compiled, curriculum-verified Socratic prompt.

---

## 2. The Staged Cognitive Protocol

The response is delivered across three progressive phases over a single HTTP connection:

### Phase 1: Stage 1 Grounding Event (`stage1_grounding`)
Emitted within **15?25 ms** on Workstation, and **30?45 ms** on Raspberry Pi 4.
Contains the structured pedagogical decision:
- `pedagogical_action`: e.g., `SOCRATIC_PROBE`, `MISCONCEPTION_REFRAME`, `ANALOGY_GROUNDING`, `DIRECT_AFFIRMATION`.
- `concept_id` & `concept_name`: The NCERT concept node (e.g., `EC_03`, `Ohm's Law: Resistance and Current`).
- `mental_model_anchor`: A canonical 1-to-2 sentence physical intuition anchor retrieved from the Knowledge Graph.
- `citation`: Exact textbook section (e.g., `NCERT Class 10 Science, Chapter 12, ?12.3`).
- `current_mastery`: Student's Bayesian mastery probability for this concept.

*Learner Experience:* The chat bubble appears instantly (< 50 ms) showing the pedagogical badge and the core physical intuition. The learner begins reading immediately.

### Phase 2: Stage 2 Token Streaming (`token`)
Begins emitting tokens as fast as the LLM generates them:
- **Workstation:** 1st token at $t = 110	ext{ ms}$, then 50 tokens/sec.
- **Raspberry Pi 4:** 1st token at $t = 2,730	ext{ ms}$, then 3.25 tokens/sec (1 token every ~307 ms).
Each token is framed as:
```
event: token
data: {"token": "If "}

event: token
data: {"token": "we "}

event: token
data: {"token": "double "}
```
*Learner Experience:* Because the student is reading the Stage 1 grounding anchor, the 2.7-second delay before the first Socratic token is entirely imperceptible. By the time they finish reading the anchor, the Socratic inquiry is already typing out in front of their eyes.

### Phase 3: Finalization & Telemetry Event (`done`)
Emitted upon generator exhaustion:
- Persists the complete conversational turn into SQLite `conversational_turns` table.
- Emits telemetry metadata: `ttft_ms`, `total_turn_ms`, `token_count`, `tokens_per_second`, and `llm_bypassed` boolean.
```
event: done
data: {"status": "completed", "telemetry": {"deterministic_ms": 11.8, "ttft_ms": 2730, "total_turn_ms": 15400, "tokens": 42, "tokens_per_sec": 3.32, "llm_bypassed": false}}
```

---

## 3. The Zero-LLM Fast Path (Deterministic Bypass)

When a student interaction meets any of the following criteria:
1. **Mathematical Verification:** Answering a computational query (e.g., "6V / 2 ohms is 3A").
2. **Direct Glossary Definition:** Asking for a canonical term (e.g., "What is the SI unit of resistance?").
3. **Conversational Gratitude / Closing:** e.g., "Thank you", "Understood", "Got it".
4. **Circuit Simulation Parameter Verification:** Validating voltage/current changes.

The Governor's `_evaluate_zero_llm_candidate()` returns a deterministic pedagogical response directly from the curriculum Knowledge Graph.
- **LLM Invocations:** 0
- **Total Latency:** **8.5 ms (Workstation) / 14.2 ms (Raspberry Pi 4)**
- **Battery/CPU Savings on Pi 4:** 100% CPU offload.

---

## 4. In-Flight Socratic Shield Architecture

Streaming directly to the client creates a risk of leaking direct answers before completion.
To resolve this without introducing multi-second blocking buffers:
1. **N-Gram Sliding Window Buffer:** The stream maintains a rolling 3-word window.
2. **Regex Heuristic Gate:** The window is evaluated against regex filters:
   - Forbidden: `The answer is [0-9]+`
   - Forbidden: `It is simply [0-9]+`
   - Forbidden: `You should calculate: (.*)`
3. **Immediate Abort & Pivot:** If a forbidden match is detected:
   - Generator immediately ceases pulling from llama.cpp.
   - Emits a safety pivot token: `"[Let us verify this through the circuit equation: what does Ohm's law state relates V and I?]"`
   - Flags the turn as `SHIELD_INTERCEPTED` in the database.

---

## 5. Hardware Latency Budgets & SLA Specification

| Metric | WORKSTATION SLA | RASPBERRY_PI_4 SLA | Failure Threshold |
|---|---|---|---|
| Stage 1 Grounding Delivery (TTFR) | **< 30 ms** | **< 60 ms** | > 150 ms |
| Time to First Token (TTFT) | **< 150 ms** | **< 3,500 ms** | > 5,000 ms |
| Generation Cadence (Tokens/sec) | **> 40.0 t/s** | **> 3.0 t/s** | < 1.5 t/s |
| Zero-LLM Fast Path Turn Time | **< 20 ms** | **< 30 ms** | > 50 ms |
| Peak Memory Delta during Turn | **< 50 MB** | **< 25 MB** | > 100 MB |
| Stream Interruption Clean-up | **< 5 ms** | **< 10 ms** | > 50 ms |

---

## 6. Frontend State Machine (`ChatInterface.jsx`)

The frontend implements a resilient 4-state lifecycle:

```
[Idle] ---> (User hits Send) ---> [Stage 1: Grounded]
                                        |
                                        +---> [Stage 2: Streaming Tokens]
                                        |           |
                                        |           v
                                        +---> [Stage 3: Completed]
                                        |
                                        v (Network/Timeout)
                                   [Error / Fallback]
```

1. **State `STAGE_1_GROUNDED`:** 
   Creates a message bubble containing the pedagogical strategy pill and the mental model anchor with a subtle pulse animation.
2. **State `STREAMING_TOKENS`:** 
   Appends incoming token deltas directly to the message body. Smooth auto-scroll keeps the newest words in the student's focal plane.
3. **State `COMPLETED`:** 
   Removes typing indicators, locks message history, and updates local mastery indicator badges.
4. **State `ERROR_FALLBACK`:** 
   If SSE connection drops, automatically falls back to standard REST `POST /api/chat/message`.
