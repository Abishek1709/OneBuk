# OneBuk / IAECLS — Latency Layer Architecture & Timing Map

**Architecture Version:** 2.0.0 (Phase 6 Intelligence Layer)  
**Governing Document:** Slice 2, Slice 5.4, Phase 6.3, Phase 6.6  
**Last Updated:** 2026-09-18  

---

## 1. End-to-End Latency Layer Decomposition

Every conversational learning request flows through 5 distinct physical and algorithmic latency layers:

```mermaid
sequenceDiagram
    autonumber
    actor Learner as Student UI
    participant Net as HTTP / Wire Layer
    participant Router as FastAPI Gateway
    participant Intent as Intent Classifier
    participant RAG as Edge Hybrid RAG
    participant Evidence as Evidence Engine
    participant Brain as Student Brain (SQLite)
    participant Gov as Conversational Governor
    participant Coach as Socratic Coach
    participant Stream as SSE / Stream Generator

    Learner->>Net: POST /api/chat/message/stream
    Note over Net: request_arrival_ms (0.6 - 1.2 ms)
    Net->>Router: Handshake & JSON unpack
    Router->>Intent: classify(user_message)
    Note over Intent: intent_classifier_ms (0.2 - 0.9 ms)
    Router->>RAG: retrieve(query, top_k=2)
    Note over RAG: RAG_retrieval_ms (1.5 - 3.5 ms)
    Router->>Evidence: evaluate_turn()
    Note over Evidence: evidence_engine_ms (0.8 - 1.9 ms)
    Evidence->>Brain: apply_evidence()
    Note over Brain: student_brain_ms (1.1 - 2.5 ms)
    Brain->>Gov: diagnose() & arbitrate()
    Note over Gov: governor_ms (0.5 - 1.5 ms)
    Gov->>Coach: construct_socratic_prompt()
    Note over Coach: prompt_construction_ms (0.1 - 0.4 ms)
    Coach->>Coach: generate_stream() / complete()
    Note over Coach: LLM_total_ms (0.05 ms det / 24.6s Pi 4)
    Gov->>Brain: _persist_decision() (WAL single tx)
    Note over Brain: decision_trace_ms (1.5 - 3.5 ms)
    Gov-->>Router: return trace & response_text
    Router-->>Stream: StreamingResponse(event_generator)
    Stream-->>Net: Chunks emitted
    Net-->>Learner: Browser renders response
```

---

## 2. Latency Layer Definitions & Quantitative Budgets

| Layer | Component Metric | Workstation Median | Pi 4 Edge Budget | Empirical Pi 4 Actual | Description |
|---|---|---|---|---|---|
| **A. Request** | `request_arrival_ms` | 0.65 ms | $< 5.0\text{ ms}$ | 1.20 ms | Wire transmit, socket queue, JSON deserialization |
| **B. Cognitive Pipeline** | `intent_classifier_ms` | 0.35 ms | $< 2.0\text{ ms}$ | 0.85 ms | Sub-millisecond hierarchical regex & formula tokenization |
| | `RAG_retrieval_ms` | 2.18 ms | $< 15.0\text{ ms}$ | 3.42 ms | SQLite FTS5 BM25 + NumPy dense cosine + RRF |
| | `evidence_engine_ms` | 1.10 ms | $< 5.0\text{ ms}$ | 1.80 ms | Misconception matching & learning evidence extraction |
| | `student_brain_ms` | 1.45 ms | $< 5.0\text{ ms}$ | 2.10 ms | Bayesian Knowledge Tracing & Ebbinghaus retention |
| | `governor_ms` | 0.82 ms | $< 5.0\text{ ms}$ | 1.50 ms | Diagnostic arbitration & pedagogical directive selection |
| | `task_engine_ms` | 0.05 ms | $< 2.0\text{ ms}$ | 0.40 ms | State-machine task verification |
| | `decision_trace_ms` | 1.85 ms | $< 5.0\text{ ms}$ | 3.28 ms | Decision trace JSON assembly & single-transaction SQLite commit |
| **B. Subtotal** | **Total Cognitive Decision** | **7.80 ms** | **$< 35.0\text{ ms}$** | **13.35 ms** | Complete deterministic pedagogical decision cycle |
| **C. Coach Preparation**| `coach_selection_ms` | 0.02 ms | $< 1.0\text{ ms}$ | 0.20 ms | Strategy-to-coach provider binding |
| | `prompt_construction_ms` | 0.12 ms | $< 1.0\text{ ms}$ | 0.35 ms | Rotating pedagogical template selection |
| | `context_assembly_ms` | 0.25 ms | $< 2.0\text{ ms}$ | 0.45 ms | Formatting retrieved curriculum passages |
| | `citation_assembly_ms` | 0.08 ms | $< 1.0\text{ ms}$ | 0.25 ms | Authoritative NCERT chapter/section/page citation card |
| **D. LLM / Dialogue** | `model_load_time_ms` | 0.00 ms | 0.00 ms (warm) | 19,570 ms (cold) | Model initialization (must be executed ONCE at boot) |
| | `TTFT_ms` | 0.05 ms (det) | $< 3,000\text{ ms}$ | 2,730 ms (warm) | Time to First Token |
| | `generation_time_ms` | 0.08 ms (det) | $< 25,000\text{ ms}$| 21,800 ms (70 tok)| Duration of token emission |
| | `tokens_per_second` | N/A (det) | $> 2.5\text{ t/s}$ | 3.25 t/s (mean) | Generation throughput on 4 CPU threads |
| | `inter_token_latency_ms`| < 0.01 ms (det) | $< 400\text{ ms}$ | 307.7 ms | Delay between consecutive tokens |
| | `LLM_total_ms` | 0.13 ms (det) | $< 28,000\text{ ms}$| 24,530 ms | Total synthesis duration |
| **E. Learner E2E** | **TTFR (First Visible)** | **20.04 ms** | **$< 500\text{ ms}$** | **24,545 ms (buffered)**| Time from student submit until visible response |
| | **TTLT (Complete)** | **20.04 ms** | **$< 30,000\text{ ms}$**| **24,545 ms** | Time until final full response is displayed |

---

## 3. Streaming Reality: True Streaming vs. Buffered Burst

An essential discovery of this audit is the discrepancy between backend token generation and wire-level HTTP streaming:

1. **How the Current Backend Functions:**
   In `backend/main.py` (`POST /api/chat/message/stream`):
   ```python
   trace = gov.process_conversational_turn(student_id, message, coach=coach)
   coach_response = trace.get("coach_response", "")

   def event_generator():
       words = coach_response.split(" ")
       for word in words:
           yield word + " "

   return StreamingResponse(event_generator(), media_type="text/plain")
   ```
2. **The Phenomenon:**
   `gov.process_conversational_turn()` executes synchronously BEFORE `StreamingResponse` is created.
   Inside the governor, `coach_svc.generate_complete()` waits for the ENTIRE text to be synthesized so it can validate the Socratic Shield and log the atomic SQLite decision record.
3. **The Learner Experience:**
   - On **Workstation (Deterministic)**: Entire turn takes ~20 ms. The learner perceives instant delivery.
   - On **Raspberry Pi 4 with Local Gemma 1B**: The model takes ~2.7s for TTFT and ~21.8s for 70 tokens. The client receives ZERO HTTP chunks for 24.5 seconds. Once finished, all tokens burst across the wire in a single burst.
4. **Architectural Remediation Mandate for Phase 7:**
   To provide genuine < 1-second perceived TTFT on Pi 4:
   - Emit an immediate visual cognitive indicator (< 20 ms) when Governor selects strategy.
   - Stream tokens directly from `Llama.generate_stream()` over SSE.
   - Run Socratic Shield validation asynchronously or on sliding token windows.
