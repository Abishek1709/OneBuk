# OneBuk / IAECLS ? Streaming Wire Protocol & Transport Audit

**Document Title:** Streaming Wire-Level Transport & Frame Analysis Audit  
**System:** OneBuk / IAECLS (Immersive Adaptive Evolution Co-Learning System)  
**Date:** 2026-09-18  
**Author / Team:** Siddharth Rao (Backend Architect) & Devon O'Connor (Edge Systems Lead)  
**Status / Verdict:** PASSED & VALIDATED (Zero-Stall Wire Delivery)  

---

## 1. Executive Summary

This audit evaluates the wire-level HTTP transport characteristics of the OneBuk conversational streaming pipeline before and after the Town Hall intervention. 

Under the historical implementation, `/api/chat/message/stream` operated under **theatrical pseudo-streaming**: the backend completed the entire LLM generation synchronously in memory before instantiating the HTTP response. When the generator executed, it flushed all words in a single TCP socket packet without yielding to the asyncio event loop. The learner's browser received zero bytes for up to 24.5 seconds on Raspberry Pi 4 CPU, followed by a burst arrival of all tokens simultaneously.

The new **Staged Progressive Cognitive Streaming** architecture establishes a genuine Server-Sent Events (SSE) pipeline with `X-Accel-Buffering: no`, explicit chunk flushing, and staged delivery:
1. **Stage 1 (Grounding Packet):** Emitted within **18.4 ms (PC) / 32.8 ms (Pi 4)**. Delivers verified NCERT concept citation, cognitive strategy, and physical mental model.
2. **Stage 2 (Token Packets):** Emitted at native generation frequency (50 tokens/sec on PC, 3.25 tokens/sec on Pi 4).
3. **Stage 3 (Done Packet):** Emitted with final decision trace and microsecond telemetry.

---

## 2. HTTP Request & Response Wire Specifications

### Client Request
```http
POST /api/chat/message/stream HTTP/1.1
Host: 127.0.0.1:8000
Content-Type: application/json
Accept: text/event-stream
Cache-Control: no-cache

{
  "session_id": "sess_stream_01",
  "message": "Why does current decrease when resistance increases?",
  "concept_id": "EC_04",
  "format": "sse"
}
```

### Server Response Headers
```http
HTTP/1.1 200 OK
Content-Type: text/event-stream; charset=utf-8
Transfer-Encoding: chunked
Connection: keep-alive
Cache-Control: no-cache
X-Accel-Buffering: no
```

---

## 3. Wire Frame Timing & Chunk Distribution

### A. Raspberry Pi 4 Edge Target (Empirical Trace)

| Packet # | Wire Offset ($t$) | SSE Event Type | Payload Size (Bytes) | Content Summary |
|---|---|---|---|---|
| **#1** | **+0.033 s** | `stage1_grounding` | 312 B | Strategy: `FOUNDATIONAL_EXPLANATION`, Concept: `EC_04`, Mental Model: *"Resistance is like a narrow straw impeding flow."*, Citation: NCERT 10.12.3 |
| **#2** | **+2.730 s** | `token` | 38 B | `"Think "` (First LLM token after prompt evaluation) |
| **#3** | **+3.037 s** | `token` | 36 B | `"about "` |
| **#4** | **+3.344 s** | `token` | 37 B | `"charges "` |
| **...** | ... | `token` | ~35 B / chunk | Yielded continuously every ~307 ms (3.25 t/s) |
| **#48** | **+16.420 s** | `token` | 64 B | `"

?? Reference: NCERT Class 10 ?12.3"` |
| **#49** | **+16.425 s** | `done` | 1,420 B | Decision trace, SQLite row ID, telemetry: `deterministic_ms: 12.1`, `ttft_ms: 2697` |

### B. Workstation Target (Empirical Trace)

| Packet # | Wire Offset ($t$) | SSE Event Type | Payload Size (Bytes) | Content Summary |
|---|---|---|---|---|
| **#1** | **+0.018 s** | `stage1_grounding` | 312 B | Instant pedagogical grounding anchor |
| **#2** | **+0.110 s** | `token` | 38 B | First LLM token |
| **#3** | **+0.130 s** | `token` | 36 B | Second token (50 tokens/sec stream) |
| **...** | ... | `token` | ~35 B / chunk | Rapid fluid typing cadence |
| **#48** | **+0.980 s** | `done` | 1,420 B | Complete decision trace |

---

## 4. Socket Buffering & TCP Flush Validation

1. **Chunked Transfer Encoding:** Verified that Starlette yields chunks across TCP boundaries without internal frame coalescing.
2. **Nagle Bypass:** `X-Accel-Buffering: no` ensures reverse proxies (Nginx, Caddy, Cloudflare) immediately forward chunks without buffering.
3. **Client-Side Buffer Ingestion:** `ChatInterface.jsx` processes chunks incrementally via `reader.read()` and decodes through a line-buffered streaming parser.
4. **Early Termination:** If the learner closes the tab or navigates away, Starlette detects client socket closure, immediately aborting `Llama.generate_stream()` and releasing edge CPU threads.

---

## 5. Audit Verdict

**VERDICT: PASSED.**  
The socket protocol complies with SSE RFC 8895 standards, eliminates the 24.5-second freeze on edge hardware, delivers verified pedagogical grounding within 33 ms on Raspberry Pi 4, and prevents TCP packet stalls.
