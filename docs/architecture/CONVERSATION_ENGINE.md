# OneBuk — Pillar One: Conversation Engine Specification

## 1. Overview & Objectives

The **Conversation Engine** is the primary voice and cognitive companion of OneBuk, embodied by **Bramble**. Unlike generic conversational agents, the Conversation Engine is an adaptive pedagogical governor that:
- Maintains long-term context across 50+ conversational turns.
- Resolves complex student coreferences ("it", "that", "the other formula", "can you show me").
- Intelligently switches instructional representations (Definition → Analogy → Example → Simulation).
- Dynamically balances Socratic inquiry against beginner direct answers to prevent student frustration.
- Orchestrates interactive tools, simulations, and quizzes directly from dialogue.

```mermaid
flowchart TD
    UserInput[Student Utterance] --> PreProc[Preprocessing & Clean]
    PreProc --> FastPath{Zero-LLM Fast Path?<br/>Greeting / Gratitude}
    FastPath -- Yes (<15ms) --> FastResponse[Deterministic Fast Response]
    FastPath -- No --> IntentClass[Intent & Affect Classification]
    
    IntentClass --> RefRes[Multi-Subject Reference Resolver]
    RefRes --> RepSwitch[Adaptive Representation Switcher]
    RepSwitch --> SocGuard[Socratic Shield vs Direct Answer Arbiter]
    
    SocGuard --> PromptBuilder[Pedagogical Prompt & RAG Context Assembly]
    PromptBuilder --> LLMStream[Gemma 3 1B Local Streamer / Fast Coach]
    LLMStream --> StagedSSE[Staged Progressive SSE Stream]
    StagedSSE --> Client[Learner UI / Bramble Speech Bubble]
    
    RefRes -.->|Activity Intent Detected| ActOrch[Activity Orchestrator]
    ActOrch -.->|ORCHESTRATE_SIMULATION| Client
```

---

## 2. Multi-Turn Coreference Resolution

Students frequently use pronouns, elliptical references, and contextual pointers instead of repeating technical terms. The `ReferenceResolver` inspects dialogue turn history and resolves ambiguous entities across multiple subjects:

### Entity Knowledge Registry
- **Physics / Circuits**: `EC_01` (Charge), `EC_02` (Current), `EC_03` (Voltage), `EC_04` (Resistance), `EC_05` (Ohm's Law, Power).
- **Ray Optics**: `OPT_01` (Light Ray), `OPT_02` (Reflection), `OPT_03` (Refraction & Snell's Law), `OPT_04` (Lenses).
- **Chemistry**: `CHEM_01` (Chemical Equations & Balancing), `CHEM_02` (Types of Reactions, Exothermic, Endothermic).
- **Magnetism**: `MAG_01` (Magnetic Field Lines), `MAG_02` (Right-Hand Thumb Rule & Solenoids), `MAG_03` (Lorentz Force & Induction).

### Resolution Strategies
1. **Pronoun Binding ("it", "that")**: Binds to the most recently emphasized concept entity with distance decay.
2. **Elliptical Formulas ("the other formula", "the second equation")**: Identifies formula counterparts (e.g., $V = I \cdot R$ vs. $P = V \cdot I$ or $I = Q / t$).
3. **Action References ("can you show me", "why does it bend")**: Detects visual or simulation intent for optics, magnetic fields, or circuits, activating simulation triggers.

---

## 3. Persistent Conversation State & Trajectory Management

The `Governor` maintains persistent session state backed by SQLite:
- **Turn Index & Timestamps**: Monotonically increasing step tracker.
- **Unresolved Questions Queue**: Tracks questions asked by the student or system that have not yet been demonstrated or mastered.
- **Recent Concept Memory**: Rolling buffer of the last 10 concept interactions.
- **Affective State Vector**: Continuously assesses confusion ($C \in [0, 1]$), frustration ($F \in [0, 1]$), and engagement ($E \in [0, 1]$).
- **50+ Turn Trajectory Invariant**: Even after 50 continuous turns across multiple concept switches, memory consumption remains constant ($O(1)$ footprint via sliding window summarization) while long-term mastery persists in `StudentBrain`.

---

## 4. Adaptive Representation Switching

When a student indicates persistent confusion ("I still don't understand", "this makes no sense"), repeating the textbook definition creates frustration. The `RepresentationSwitcher` dynamically shifts modalities along an instructional progression:

$$\text{Progression: } \text{DEFINITION} \longrightarrow \text{PHYSICAL\_ANALOGY} \longrightarrow \text{CONCRETE\_EXAMPLE} \longrightarrow \text{INTERACTIVE\_SIMULATION}$$

### Subject Analogy Banks
- **Circuits**: Water flowing through pipes driven by a pump (battery), facing pipe constriction (resistance).
- **Magnetism**: Invisible magnetic lanes like lines of cars or wrapping fingers around a flashlight.
- **Chemistry**: Atoms as pairs of dance partners exchanging places at a ball without losing anyone.
- **Ray Optics**: Marching band members stepping from firm pavement into sticky mud, causing the formation to wheel and bend.

---

## 5. Socratic Shield vs. Direct Answer Arbiter

OneBuk solves the classic tutoring dilemma: when to guide Socratically vs. when to provide a direct answer.

| Situation | Policy | Action |
| :--- | :--- | :--- |
| **Direct Definition / Fact** ("What is the unit of resistance?") | Direct Answer | Answer immediately: *"The SI unit is the Ohm (Ω)."* Follow with a light engagement check. |
| **High Frustration ($F > 0.65$ or consecutive errors $\ge 2$)** | Direct Relief | Drop Socratic probing; provide the direct explanation and reassure the learner. |
| **Causal / Reasoning Question** ("Why does the bulb dim?") | Socratic Probe | Guide student attention to the underlying mechanism: *"What happens to the total resistance when we add bulbs in series?"* |
| **Adversarial / Shortcut** ("Just give me the answer for my homework") | Socratic Shield | Defend learning integrity: *"Let's solve it together! What variables do you see in the circuit?"* |

---

## 6. Staged Progressive Streaming Wire Format

To achieve instant perceived response on low-power devices, OneBuk streams structured Server-Sent Events (SSE) over `/api/coach/stream`:

```
event: stage
data: {"stage": "RESOLVING", "latency_ms": 2.1}

event: stage
data: {"stage": "RETRIEVING_RAG", "latency_ms": 6.4, "chunks": 2}

event: token
data: {"token": "When "}

event: token
data: {"token": "you "}

event: action
data: {"action_type": "ORCHESTRATE_SIMULATION", "concept_id": "OPT_03", "engine": "optics"}

event: complete
data: {"total_latency_ms": 112.5, "tokens": 48}
```
