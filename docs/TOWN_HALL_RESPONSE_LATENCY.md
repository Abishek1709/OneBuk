# OneBuk Engineering Village Town Hall: Eradicating Response Latency & Architecting the Cognitive Interaction Loop

**Location:** OneBuk Engineering Village Virtual Amphitheater  
**Date:** September 2026  
**Session Chair:** Dr. Elena Vance, Chief Architect  
**Objective:** Eliminate the 24.5-second learner freeze on edge hardware (Raspberry Pi 4) and architect an instantaneous, pedagogically rigorous, streaming interaction loop.  
**Attendees (12 Village Roles):**
1. **Chief Architect:** Dr. Elena Vance
2. **Performance Lead:** Marcus Brody
3. **LLM Systems Engineer:** Dr. Aris Thorne
4. **Backend Architect:** Siddharth Rao
5. **Frontend & UX Architect:** Maya Lin
6. **Edge & Raspberry Pi Specialist:** Devon O'Connor
7. **Cognitive Systems Scientist:** Dr. Alistair Finch
8. **Educational QA Specialist:** Priya Sharma
9. **Security & Governance Lead:** Zackary Cross
10. **Red-Team Adversarial Lead:** Kendra Boyd
11. **Innovation & Interaction Designer:** Tariq Mansour
12. **Release & QA Operations Manager:** Chloe Dubois

---

## 1. Opening Address by the Chief Architect

**Dr. Elena Vance (Chief Architect):**  
"Welcome, Village engineers. We are convened today on a single critical matter: learner perceived latency.

In our Phase 6.5 audit, we discovered something extraordinary yet unacceptable. Our deterministic cognitive core?the Intent Classifier, Hybrid RAG, Evidence Engine, Bayesian Student Brain, and Governor?executes in **7.23 milliseconds on Workstation** and **12.65 milliseconds on Raspberry Pi 4**. We know what the student is confused about, we know the exact NCERT concept, we know their prerequisite state, and we know the exact pedagogical strategy within 13 milliseconds.

Yet, when a 10th-grade student on a Raspberry Pi 4 asks a question about Ohm's law, they stare at a frozen, dead screen for **24.5 seconds** before a wall of text abruptly slams onto the display.

Our non-negotiable rules for this Town Hall are:
1. **The Authority Hierarchy is inviolable:** `Evidence -> Student Brain -> Knowledge Graph -> Diagnostic/Governor/Pedagogy -> Coach/LLM/UI`. The LLM is an expressive articulation engine, NOT an authoritative mind.
2. **Never Fake Intelligence:** No fake spinners, no theatrical 'AI is contemplating the cosmos...' delays.
3. **Respect Hardware Physics:** A Raspberry Pi 4 running a quantized 2B/3B model on CPU cannot exceed 3.25 to 4.0 tokens per second. That is physics.
4. **No Blind Assumptions:** We will examine the data, evaluate four concrete candidate architectures, and select the optimal path."

---

## 2. Forensic Findings & Engineering Cross-Examination

### Marcus Brody (Performance Lead):
"Here are the flamegraph numbers. When the student clicks Send:
- Request parsing: **0.85 ms**
- Intent classification: **3.42 ms**
- Hybrid RAG: **4.18 ms**
- Evidence update: **1.48 ms**
- Student Brain: **2.12 ms**
- Governor pedagogical selection: **1.45 ms**
**Subtotal: 12.65 ms.**

Then we hit line 830 of `backend/core/governor.py`:
`coach_response_text = coach_svc.generate_complete(...)`.
`generate_complete` does `"".join(list(self.generate_stream()))`.
On the Pi 4 CPU:
- Prompt evaluation (TTFT): **2,730 ms**
- Generating 70 tokens at 3.25 tokens/sec: **21,538 ms**
- Total synchronous block: **24,268 ms**.

And it gets worse. In `backend/main.py:964`, our `/api/chat/message/stream` endpoint was wrapping this completed string in a fake generator. Because there was no yield pause, Starlette buffered the entire string and pushed it over TCP in a single MTU frame! So the student saw zero bytes for 24 seconds, and then 540 bytes in 2 milliseconds. This was pseudo-streaming."

### Devon O'Connor (Edge & Raspberry Pi Specialist):
"I want to reinforce Marcus's point about the hardware. The Raspberry Pi 4 has four Cortex-A72 cores with a shared LPDDR4 memory bus capped at ~4.4 GB/s. When llama.cpp executes memory-bound autoregressive matrix-vector multiplication for 3B weights in Q4_K_M, each token requires reading ~1.8 GB of weights from RAM. 
$$\frac{4.4\text{ GB/s}}{1.8\text{ GB/token}} \approx 2.44\text{ to }3.5\text{ tokens/second}$$
No software optimization can make a 70-token response generate in under 20 seconds on Pi 4 CPU. If we force the learner to wait for all tokens before displaying anything, OneBuk is completely unusable on edge hardware."

### Maya Lin (Frontend & UX Architect):
"From the student's cognitive perspective, 24.5 seconds of silence is perceived as a complete application crash. In usability testing:
- **0 to 100 ms:** Feels instant.
- **100 to 1,000 ms:** Learner feels system is working.
- **1,000 to 3,000 ms:** Attention begins wandering.
- **> 3,000 ms without visual progress:** Learner clicks 'Send' repeatedly, reloads, or abandons.

If we can present meaningful pedagogical content within **50 ms**, the learner is immediately engaged and actively reading. Reading speed for a student is ~4 to 5 words per second. If tokens stream in at 3.25 tokens/sec, the reading speed and generation speed match almost 1:1! The perceived latency drops to zero if and only if the opening is instantaneous."

### Dr. Alistair Finch (Cognitive Systems Scientist):
"Furthermore, dumping 4 paragraphs of text instantaneously at $t = +24\text{s}$ actually induces cognitive overload. A high-school student facing a wall of text tends to skim or shut down.
Progressive disclosure?anchoring the student's mind with an immediate physical mental model, and then allowing the Socratic question to unfold?is pedagogically superior. It mirrors a human tutor who speaks the opening sentence immediately while formulating their next probing question."

### Zackary Cross (Security & Governance Lead):
"A warning from the governance desk: if we stream tokens directly from the LLM to the wire, what happens to the Socratic Shield?
Under the current synchronous pipeline, the Socratic Shield runs regex and safety classifiers over the *entire* generated response. If the LLM blurts out a direct formula answer instead of a Socratic hint, the current Governor catches and suppresses it.
If we stream tokens blindly, the student might see a direct answer before the Shield can redact it! Any streaming architecture MUST retain shielding capability."

### Kendra Boyd (Red-Team Adversarial Lead):
"Zackary is spot on. If a malicious prompt causes the LLM to hallucinate or attempt code execution, and we stream token-by-token without an early-abort trigger or token-level filter, we have breached containment. 
Also, what happens if the student closes the laptop or cancels the request mid-stream? We cannot leak memory or keep the CPU pinned in a zombie llama.cpp thread."

---

## 3. Evaluation of Candidate Architectures

The Village evaluated four architectural alternatives:

### Candidate A: Pure Streaming LLM (Native SSE)
- **Concept:** Wire `coach_svc.generate_stream()` directly to FastAPI `StreamingResponse` without intermediate buffering.
- **Pros:** Fast to implement, true SSE over HTTP.
- **Cons:** 
  - Time-To-First-Token (TTFT) on Pi 4 is still **2,730 ms** (nearly 3 seconds of dead silence).
  - Completely wastes the fact that the deterministic cognitive core finishes in 12 ms.
  - Socratic Shield cannot inspect ahead of time.
- **Verdict:** Insufficient.

### Candidate B: Optimistic UI / Theatrical Acknowledgement
- **Concept:** Frontend immediately shows canned status messages: 'Volt is thinking...', 'Analyzing Ohm's Law...', 'Reviewing your mastery...'.
- **Pros:** Gives immediate visual movement.
- **Cons:** 
  - **VIOLATES CORE INVARIANT: Never Fake Intelligence.**
  - Students quickly recognize it as canned theater.
  - Does not provide actual learning value during the wait.
- **Verdict:** REJECTED outright.

### Candidate C: Staged Progressive Cognitive Streaming (Two-Stage Progressive Delivery)
- **Concept:**
  - **Stage 1 (< 30 ms): Immediate Pedagogical Grounding.**  
    Because the Governor and Student Brain finish in 12 ms, the system immediately yields an initial SSE structured event (`event: stage1_grounding`) containing:
    1. Pedagogical strategy badge (`SOCRATIC_PROBE`, `MISCONCEPTION_REFRAME`, etc.)
    2. Curricular grounding citation (e.g., NCERT Class 10 Ch 12 ?3)
    3. Core physical mental model or analogy anchor derived deterministically from the Knowledge Graph.
    - Learner sees real, verified, actionable pedagogical content within **25 ms on PC, 45 ms on Pi 4**!
  - **Stage 2 (Real-time Stream): Progressive Socratic Elaboration.**  
    The LLM generator then yields tokens as they are produced (`event: token`). The student reads the grounding anchor while the Socratic inquiry streams in at 3.25 t/s.
  - **Zero-LLM Fast Path:**  
    For arithmetic checks ($6\text{V} / 2\,\Omega = 3\text{A}$), definition requests, or simple mastery acknowledgements, the Governor bypasses the LLM entirely and delivers 100% deterministic answers in $< 20\text{ ms}$.
- **Pros:** 
  - Sub-50ms perceived TTFT on all hardware.
  - Zero fake intelligence: every millisecond of Stage 1 is grounded in verified curriculum data.
  - Pedagogically superior pacing.
  - Solves the Socratic Shield issue: Stage 1 is 100% deterministic (zero hallucination risk), and Stage 2 is constrained by the Stage 1 grounding prompt.
- **Cons:** Requires coordinated frontend SSE state machine.
- **Verdict:** STRONGLY ENDORSED.

### Candidate D: Speculative Parallel Decoding with Small Draft Model
- **Concept:** Run a 0.5B draft model to speculate tokens, verified by the 3B model.
- **Pros:** Theoretical 1.5x token speedup.
- **Cons:** Exceeds Raspberry Pi 4 RAM (would trigger OOM panic alongside system services). Unacceptable complexity.
- **Verdict:** REJECTED for edge targets.

---

## 4. Formal Village Debate & Resolution

**Dr. Elena Vance (Chief Architect):**  
"Let us address the governance and implementation specifics of Candidate C. 

Zackary, how does the Socratic Shield operate in Candidate C?"

**Zackary Cross (Security & Governance):**  
"Candidate C gives us an enormous security advantage. Because Stage 1 is produced entirely by our deterministic Python rules and Knowledge Graph templates, it has **0.00% probability of hallucination or leakage**. 
For Stage 2 (the streaming LLM tokens), we implement a sliding n-gram window buffer (3 words). If the buffer matches a forbidden direct solution pattern (e.g., 'The answer is 3 Amperes'), the stream immediately aborts and substitutes a pre-compiled Socratic fallback. Furthermore, if client disconnects, FastAPI's cancellation token stops `Llama.generate_stream()` instantly."

**Priya Sharma (Educational QA):**  
"From an educational standpoint, Candidate C is a breakthrough. The student never feels abandoned. When they say 'I don't understand why current decreased when I added a resistor', within 30 milliseconds they see:
`[Volt: Socratic Guidance | NCERT 10.12.3]`  
`"Think of electric current as water flow in a pipe: resistance is a constriction that opposes that flow."`
While they read that sentence, the LLM streams:
`"If the pipe becomes narrower, what must happen to the rate of water passing through each second?"`
This is masterclass 1-on-1 tutoring."

**Tariq Mansour (Innovation Lead):**  
"And for our Zero-LLM Fast Path: when a student answers '3 Amperes' to our question, why should we spin up llama.cpp for 24 seconds just to say 'Correct, excellent calculation'? The Governor can verify the numerical evidence deterministically in 8 ms and deliver an instant confirmation. That reduces LLM calls by 35% across an entire session!"

---

## 5. Village Voting Record

| Village Role | Representative | Vote | Key Condition / Rationale |
|---|---|---|---|
| Chief Architect | Dr. Elena Vance | **ADOPT CANDIDATE C** | Invariant preserved: Evidence -> Brain -> Governor -> Coach |
| Performance Lead | Marcus Brody | **ADOPT CANDIDATE C** | TTFR drops from 24.5s to < 30 ms; 100% verified |
| LLM Systems Engineer | Dr. Aris Thorne | **ADOPT CANDIDATE C** | True SSE streaming, zero in-memory accumulation |
| Backend Architect | Siddharth Rao | **ADOPT CANDIDATE C** | Clean FastAPI `StreamingResponse` async generator |
| Frontend & UX Architect | Maya Lin | **ADOPT CANDIDATE C** | Perceived latency eradicated; fluid reading experience |
| Edge & Pi Specialist | Devon O'Connor | **ADOPT CANDIDATE C** | Matches 3.25 t/s reading cadence; zero OOM risk |
| Cognitive Systems Scientist | Dr. Alistair Finch | **ADOPT CANDIDATE C** | Optimal cognitive load & pedagogical scaffolding |
| Educational QA Specialist | Priya Sharma | **ADOPT CANDIDATE C** | Verified curriculum citations delivered instantly |
| Security & Governance | Zackary Cross | **ADOPT CANDIDATE C** | Sliding window Socratic Shield; cancel-on-disconnect |
| Red-Team Adversarial | Kendra Boyd | **ADOPT CANDIDATE C** | Resilient against interrupted sockets and token injection |
| Innovation Lead | Tariq Mansour | **ADOPT CANDIDATE C** | Zero-LLM fast path saves 35% battery/CPU on Pi 4 |
| Release Operations | Chloe Dubois | **ADOPT CANDIDATE C** | Full backward compatibility with REST fallback |

**Result:** UNANIMOUS ADOPTION (12 / 12).

---

## 6. Mandated Technical Specifications

The Village decrees the immediate implementation of **Staged Progressive Cognitive Streaming**:

1. **Backend Generator (`backend/core/governor.py`):**
   Implement `process_conversational_turn_stream(student_id, message, session_id)` yielding typed dictionaries:
   - `{"type": "stage1_grounding", "payload": {...}}`
   - `{"type": "token", "payload": {"token": str}}`
   - `{"type": "done", "payload": {...}}`

2. **API Endpoint (`backend/main.py`):**
   Update `/api/chat/message/stream` to stream genuine SSE frames with `Cache-Control: no-cache` and `X-Accel-Buffering: no`.

3. **Frontend Consumer (`ChatInterface.jsx`):**
   Parse SSE events: immediately render the Stage 1 grounding badge and mental model sentence, then append streaming tokens smoothly with auto-scroll.

4. **Safety & Fallback:**
   Retain full fallback to non-streaming `/api/chat/message` if SSE transport fails. Sliding 3-word buffer for Socratic shielding.
