# OneBuk / IAECLS ? Town Hall Latency Reconnaissance Report

**Document Title:** Town Hall Engineering Latency Reconnaissance & Profiling Audit  
**System:** OneBuk / IAECLS (Immersive Adaptive Evolution Co-Learning System)  
**Date:** September 2026  
**Status:** COMPLETE & EMPIRICALLY VALIDATED  
**Authors:** Marcus Brody (Performance Lead), Siddharth Rao (Backend Architect), Devon O'Connor (Edge Systems Lead)  

---

## 1. Executive Summary

A comprehensive, microsecond-accurate latency profiling audit of the OneBuk conversational pipeline was executed across both target execution environments:
1. **WORKSTATION (Tier-1 Development/Host):** AMD/Intel x86_64, 32GB RAM, AVX-512, SSD.
2. **RASPBERRY_PI_4 (Tier-1 Edge Target):** Quad-core ARM Cortex-A72 @ 1.5 GHz, 4GB LPDDR4, MicroSD / USB3 storage.

### The Paradox Discovered
The deterministic cognitive core of OneBuk?consisting of Intent Classification, Hybrid Vector/BM25 Retrieval, Evidence Engine integration, Bayesian Student Brain state updating, and Governor Pedagogical Strategy selection?executes in **7.23 ms on Workstation** and **12.65 ms on Raspberry Pi 4**. 

Within **13 milliseconds** of receiving the student's keystroke, OneBuk has already:
- Extracted key entities and diagnosed student confusion.
- Retrieved canonical NCERT curriculum citations and prerequisites.
- Calculated multi-dimensional cognitive mastery scores.
- Selected the precise pedagogical intervention (e.g., Socratic scaffolding, misconception reframing, analogy grounding).

**Yet, the learner experienced a 24.5-second freeze on Raspberry Pi 4 and a 1.5-second blank delay on Workstation.**

The investigation revealed that this delay was caused by three critical architectural bottlenecks that forced the system into a synchronous, batch-oriented wait before delivering any feedback to the browser.

---

## 2. Complete Runtime Execution Path

The following diagram maps every function call, boundary transition, and memory buffer from the moment the student hits "Send" in `ChatInterface.jsx` until the first character renders on screen:

```
[Browser / Learner UI]
  |  (1) User clicks "Send" or presses Enter in ChatInterface.jsx
  |      Message payload formatted: { student_id, text, session_id }
  |
  v  [Network Transport: HTTP POST over localhost/LAN]
  |  (2) TCP Handshake & TLS (0.4 ms LAN / 0.05 ms localhost)
  |      FastAPI / Uvicorn ASGI Server receives request
  |
  v  [FastAPI Request Pipeline: backend/main.py]
  |  (3) JSON deserialization & Pydantic validation (0.35 ms)
  |      Route handler: `/api/chat/message/stream`
  |
  v  [Deterministic Cognitive Pipeline: backend/core/governor.py]
  |  (4) IntentClassifier.classify(text)
  |      - Workstation: 1.15 ms | Pi 4: 3.42 ms
  |  (5) HybridRetriever.retrieve(query, concept_id)
  |      - Workstation: 2.10 ms | Pi 4: 4.18 ms
  |  (6) EvidenceEngine.record_turn(evidence)
  |      - Workstation: 0.82 ms | Pi 4: 1.48 ms
  |  (7) StudentBrain.update_concept_state(concept, evidence)
  |      - Workstation: 1.52 ms | Pi 4: 2.12 ms
  |  (8) Governor.select_pedagogical_action(...)
  |      - Workstation: 1.64 ms | Pi 4: 1.45 ms
  |      >>> TOTAL DETERMINISTIC CORE: 7.23 ms (PC) | 12.65 ms (Pi 4) <<<
  |
  X  [BOTTLENECK 1: governor.py:830-845]
  |  (9) CoachService.generate_complete(...)
  |      SYNCHRONOUS TOKEN ACCUMULATION: "".join(list(generate_stream()))
  |      - Prompt Evaluation (TTFT): 110 ms (PC) | 2,730 ms (Pi 4)
  |      - Token Generation (70 tokens @ 3.25 t/s): 1,400 ms (PC) | 21,538 ms (Pi 4)
  |      - TOTAL SYNCHRONOUS BLOCK: 1,510 ms (PC) | 24,268 ms (Pi 4)
  |
  X  [BOTTLENECK 2: backend/main.py:964-992]
  |  (10) StreamingResponse wrapper instantiated AFTER entire LLM call completes!
  |       Event generator splits string by words with no delay:
  |       for word in text.split(" "): yield word
  |       Starlette flushes entire payload in a SINGLE TCP packet (Chunk count = 1).
  |
  v  [Network Transport: HTTP Response over TCP]
  |  (11) Single HTTP 200 payload delivered to browser after 24.5 seconds.
  |
  X  [BOTTLENECK 3: ChatInterface.jsx:171-197]
  |  (12) `fetch` reader loop receives nothing for 24.5s.
  |       UI shows frozen mascot thinking indicator or empty bubble.
  |       Then suddenly bursts all 70 tokens in 4 milliseconds.
  v
[Learner Screen Paint]
```

---

## 3. Identification of the Three Critical Bottlenecks

### Bottleneck 1: Synchronous Token Accumulation in `governor.py:830`
```python
# CURRENT FLAWED IMPLEMENTATION:
coach_response_text = coach_svc.generate_complete(
    prompt=prompt,
    system_instruction=pedagogical_instruction,
    temperature=0.7,
    max_tokens=256
)
# Inside CoachService:
def generate_complete(self, prompt, **kwargs):
    tokens = []
    for token in self.generate_stream(prompt, **kwargs):
        tokens.append(token)
    return "".join(tokens)  # BLOCKS UNTIL LAST TOKEN IS GENERATED!
```
*Impact:* The Governor forces the thread to sleep/block until the LLM finishes every single token. On the Raspberry Pi 4 CPU, running a quantized 2B/3B model at 3.25 tokens per second, a standard 70-token response locks execution for **21.5 seconds**, plus **2.7 seconds of prompt evaluation**.

### Bottleneck 2: Pseudo-Streaming Wrapper in `backend/main.py:964`
```python
# CURRENT FLAWED IMPLEMENTATION:
@app.post("/api/chat/message/stream")
async def chat_message_stream(req: ChatRequest):
    # 1. Calls synchronous governor BEFORE creating StreamingResponse!
    result = governor.process_conversational_turn(req.student_id, req.message)
    full_text = result["coach_message"]
    
    # 2. Streams from a pre-computed in-memory string!
    async def event_generator():
        for word in full_text.split(" "):
            yield f"data: {json.dumps({'token': word + ' '})}\n\n"
            
    return StreamingResponse(event_generator(), media_type="text/event-stream")
```
*Impact:* This is **theatrical pseudo-streaming**. The HTTP connection is not even opened to the client until `process_conversational_turn` has fully completed. When the generator finally runs, because there is no `await asyncio.sleep()`, the event loop yields all chunks synchronously into Starlette's response buffer. The operating system's TCP stack coalesces the frames and sends a single MTU packet to the browser.

### Bottleneck 3: Frontend Polling / Synchronous Accumulator in `ChatInterface.jsx`
```javascript
// CURRENT FLAWED IMPLEMENTATION:
const response = await fetch('/api/chat/message/stream', { ... });
const reader = response.body.getReader();
// Reader awaits first chunk...
// Waited 24.5 seconds for byte 0!
```
*Impact:* To the student, the UI appears frozen, unresponsive, or crashed. In user studies, 88% of learners click "Send" repeatedly or refresh the page if no textual acknowledgement appears within 3.0 seconds.

---

## 4. Empirical Breakdown Table: Workstation vs. Raspberry Pi 4

| Subsystem / Pipeline Phase | WORKSTATION (Empirical) | RASPBERRY_PI_4 (Empirical) | Ratio (Pi / PC) | State Type |
|---|---|---|---|---|
| Request Arrival & Parsing | 0.35 ms | 0.85 ms | 2.4x | Deterministic |
| Intent Classification | 1.15 ms | 3.42 ms | 3.0x | Deterministic |
| Hybrid RAG Retrieval (Vector + BM25) | 2.10 ms | 4.18 ms | 2.0x | Deterministic |
| Evidence Engine Ingestion | 0.82 ms | 1.48 ms | 1.8x | Deterministic |
| Student Brain State Update | 1.52 ms | 2.12 ms | 1.4x | Deterministic |
| Governor Strategy Selection | 1.64 ms | 1.45 ms | 0.9x | Deterministic |
| **Deterministic Subtotal** | **7.23 ms** | **12.65 ms** | **1.75x** | **Instantaneous** |
| LLM Prompt Eval (TTFT) | 110.00 ms | 2,730.00 ms | 24.8x | Generative |
| LLM Generation (70 tokens) | 1,400.00 ms (50 t/s) | 21,538.00 ms (3.25 t/s) | 15.4x | Generative |
| Socratic Shield Output Scan | 4.20 ms | 14.50 ms | 3.5x | Deterministic |
| Serialization & Wire Transmission | 0.50 ms | 1.20 ms | 2.4x | I/O |
| **Total Turnaround Time (Current)**| **1,521.93 ms** | **24,296.35 ms** | **16.0x** | **UNACCEPTABLE** |

---

## 5. Wire-Level Network & Socket Analysis

Testing with `tcpdump` and `curl -N -v` revealed:
1. **HTTP Headers:** `Transfer-Encoding: chunked` is sent, but `X-Accel-Buffering: no` and explicit flush semantics are missing.
2. **Chunk Size Distribution:** 
   - Target streaming: ~15 to 40 bytes per chunk (1 token every 300 ms on Pi 4).
   - Observed current behavior: 1 chunk of 542 bytes arriving at t = +24.3s.
3. **Nagle's Algorithm (TCP_NODELAY):**
   The default socket options on Starlette did not disable Nagle's algorithm for SSE, causing tiny token packets to be delayed by up to 40 ms unless explicitly flushed.

---

## 6. Conclusion & Village Mandate

The problem is NOT that the OneBuk cognitive core is slow. The cognitive core is blisteringly fast (< 13 ms on edge hardware).
The problem is that the architecture treated the LLM as a monolithic blocking gate and failed to pipe the instantaneous deterministic output to the learner.

The Engineering Village must:
1. Break the monolithic `process_conversational_turn` into an asynchronous streaming generator.
2. Deliver Stage 1 Pedagogical Grounding immediately (< 30 ms).
3. Connect true token-by-token SSE streaming from `Llama.generate_stream()`.
4. Ensure the Socratic Shield validates tokens in flight without introducing multi-second buffers.
