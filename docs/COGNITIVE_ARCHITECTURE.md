# ONEBUK / IAECLS — Cognitive Architecture Hardening (Phase 0.5)
**Document Version:** 1.0.0  
**Status:** Approved Cognitive Specification  
**Target Hardware:** Raspberry Pi 4 Model B (8GB RAM)  

---

## 1. Prime Directive: Cognitive Truth Over Chatbot Fluency

OneBuk is **not an AI chatbot**. The LLM is merely the natural language interface.
The authoritative brain of the system is the **Cognitive State & Pedagogical Engine**.

```text
               ┌─────────────────────────────────────────┐
               │        AUTHORITATIVE CORE STATE         │
               │   (Deterministic, Structured, Auditable) │
               │                                         │
               │   • Raw Interaction Logs                │
               │   • Normalized Learning Evidence        │
               │   • Student Brain State (BKT, Micro)    │
               │   • Prerequisite Knowledge Graph (DAG)  │
               └────────────────────┬────────────────────┘
                                    │
                                    ▼
               ┌─────────────────────────────────────────┐
               │          DERIVED REASONING              │
               │                                         │
               │   • Diagnostic Hypotheses               │
               │   • Pedagogical Strategies              │
               │   • Graph Traversal & Unlock Paths      │
               └────────────────────┬────────────────────┘
                                    │
                                    ▼
               ┌─────────────────────────────────────────┐
               │          SURFACE INTERFACE              │
               │                                         │
               │   • Local LLM (Gemma 3 Dialogue Synth)  │
               │   • Interactive Simulation Sandbox      │
               │   • Visual Brain Map                    │
               └─────────────────────────────────────────┘
```

> [!IMPORTANT]
> **Authoritative state flows down. Surface output NEVER writes back to Authoritative state without passing through the Evidence Engine.** An LLM explanation or hallucination cannot directly alter student mastery.

---

## 2. Hard Rules for Student Inference

To avoid fragile and misleading student profiles, all state inferences must obey these hard cognitive rules:

### Rule 1: Correct Answer $\neq$ Mastery
A correct response is not proof of understanding. The Evidence Engine must evaluate:
1. **Guessing Probability ($P_G$):** Multiple-choice questions with 4 options carry a baseline 25% random guess probability. High response speed ($<3$s) on complex calculations indicates a lucky guess or rote memory.
2. **Hint Dependency:** If a student answered correctly only after viewing a hint, the credit is discounted:
   $$\text{Mastery Credit} = \text{Base Credit} \times (1.0 - 0.4 \times \text{hints\_used})$$
3. **Application vs. Recall:** Correctly recalling Ohm's formula ($V = IR$) does **not** grant mastery in application (e.g. predicting current change when resistance triples). Application requires demonstration in questions or simulations.

### Rule 2: Wrong Answer $\neq$ Misconception
A wrong answer must **not** automatically trigger an invasive remediation or label the student with a cognitive flaw:
1. **Calculation Slip ($P_S$):** The student understands the physics formula ($I = V/R = 12/4$) but enters $2$ instead of $3$. This is an arithmetic slip, penalized lightly on procedural rigor, not conceptual physics.
2. **Careless / Transient Error:** A student who previously demonstrated high mastery on a concept makes a single mistake. This is treated as a transient lapse unless repeated.
3. **Genuine Misconception:** Identified only when the error matches a **systematic misconception pattern** (e.g., asserting that "current gets used up by the first resistor in a series circuit" or "voltage flows like water inside wires").
4. **Unknown Category:** When evidence is ambiguous, the system logs `UNKNOWN` rather than inventing an unverified diagnostic label.

---

## 3. The 10-Step Adaptive Learning Loop

Every student interaction passes through this closed, auditable cycle:

```text
 1. LEARNER ACTION
    (Submits text answer, selects option, or alters circuit in simulation)
        │
        ▼
 2. RAW OBSERVATION
    (Captures answer, response latency, timestamp, hint count, simulation state)
        │
        ▼
 3. EVIDENCE EXTRACTION
    (Evaluates correctness, extracts linguistic error cues, checks circuit laws)
        │
        ▼
 4. EVIDENCE CONFIDENCE WEIGHTING
    (Calculates signal strength [0..1] based on task difficulty and response type)
        │
        ▼
 5. STUDENT BRAIN UPDATE
    (Updates Time-Aware BKT, decays unreviewed concepts, updates micro-skills)
        │
        ▼
 6. KNOWLEDGE GRAPH PREREQUISITE CONTEXT
    (Inspects DAG dependencies; flags whether an unmastered prerequisite is blocking progress)
        │
        ▼
 7. DIAGNOSTIC INTERPRETATION
    (Categorizes failure: Slip vs. Misconception vs. Prerequisite Gap vs. Overload)
        │
        ▼
 8. GOVERNOR PEDAGOGICAL DECISION
    (Selects strategy: Socratic hint, analogy, jump-back, simulation probe, or progress)
        │
        ▼
 9. INTERVENTION EXECUTION
    (Coach synthesizes dialogue OR Simulation loads specific circuit puzzle)
        │
        ▼
10. MEASURED LEARNING RE-TEST
    (Next action verifies whether understanding improved; loops back to Step 1)
```

---

## 4. Pedagogical Decision Matrix

The Pedagogy Agent selects interventions based on deterministic cognitive criteria:

| Observed Student State | Diagnostic Category | Pedagogical Action | Surface Execution |
|---|---|---|---|
| Mastered prerequisite, fails current concept (first attempt) | `SLIP` or `PROCEDURAL_ERROR` | **Targeted Prompt** | Coach asks student to re-verify arithmetic/sign. |
| Repeats specific error matching catalog (e.g. $I_{series}$ splits) | `MISCONCEPTION` | **Counterexample & Socratic Challenge** | Coach asks: "If current was consumed by bulb 1, would bulb 2 be dimmer? Let's check." |
| Repeated failures on concept, prerequisite mastery $< 0.5$ | `PREREQUISITE_GAP` | **Prerequisite Jump-Back** | Governor halts current topic, moves session to prerequisite (e.g. Potential Difference). |
| High response latency ($>40$s) + multiple hints requested | `COGNITIVE_OVERLOAD` | **Scaffolding / Worked Example** | Coach provides worked step-by-step example with partial fading. |
| Correct answer, but fast response on conceptual transfer | `ROTE_LEARNING_RISK` | **Explanation Request** | Coach asks student to explain *why* the relationship holds. |
| Consecutive successes on application tasks ($\ge 0.85$) | `CONCEPT_MASTERED` | **Topological Advance** | Unlocks successor concepts in DAG; congratulates learner. |
| Abstract confusion regarding dynamic flow | `INTUITIVE_GAP` | **Simulation Launch** | Opens Circuit Lab with specific task to observe physical electron flow. |
