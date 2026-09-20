# OneBuk Conversational Intelligence Architecture Proposal
## Continuous Conversational Learning Loop & OS Command Gateway

**Date**: 2026-09-20  
**Status**: APPROVED by Engineering Town Hall  
**Target Module**: `backend/core/conversational_intelligence.py` & Integration into `Governor`

---

## 1. System Topology & Architectural Invariants

```
Student Message: "Why does it bend?"
       │
       ▼
┌──────────────────────────────────────────────────────────┐
│ 1. Conversational Interpretation Layer                   │
│    • Entity Registry & Coreference Resolution            │
│      "it" ──► "light ray during refraction in glass"     │
│    • Deep Intent & Goal Classification                   │
│      Intent: UNDERSTAND_CONCEPT | Goal: CAUSAL_WHY       │
│    • Affect & Repair Check: Confused? Misunderstood?     │
└────────────────────────────┬─────────────────────────────┘
                             │
                             ▼
┌──────────────────────────────────────────────────────────┐
│ 2. First-Class 7-Layer ConversationContext               │
│    L1: Immediate Turns      │ L5: Longitudinal Memory   │
│    L2: Active Discussion    │ L6: OS Action State       │
│    L3: Document/Book Chunks │ L7: Open Commitments      │
│    L4: Learner BKT State    │                           │
└────────────────────────────┬─────────────────────────────┘
                             │
                             ▼
┌──────────────────────────────────────────────────────────┐
│ 3. Retrieval Planner                                     │
│    • Is retrieval needed? YES                            │
│    • Rewritten Query: "refraction light ray change in    │
│      speed medium index of refraction"                   │
│    • Scoped against uploaded Knowledge Pack              │
└────────────────────────────┬─────────────────────────────┘
                             │
                             ▼
┌──────────────────────────────────────────────────────────┐
│ 4. Deterministic Governor & Pedagogy Arbitration         │
│    • Authority Check: Brain mastery P(Lt) = 0.42         │
│    • Diagnosis: No misconception, genuine causal inquiry  │
│    • Response Mode: CAUSAL_EXPLANATION (Not Socratic Q!) │
└────────────────────────────┬─────────────────────────────┘
                             │
                             ▼
┌──────────────────────────────────────────────────────────┐
│ 5. Adaptive Response Planner & Representation Switcher   │
│    • If previous was definition ──► switch to analogy    │
│    • If student says "show me"  ──► trigger OS Action    │
└────────────────────────────┬─────────────────────────────┘
                             │
                             ▼
┌──────────────────────────────────────────────────────────┐
│ 6. Response Validation Layer (15-Point Invariant Check)  │
│    • Answered the actual question? YES                   │
│    • Correct concept & provenance citation? YES          │
│    • Repeated previous explanation? NO                   │
│    • Violated Socratic Shield or over-interrogated? NO   │
└────────────────────────────┬─────────────────────────────┘
                             │
                             ▼
┌──────────────────────────────────────────────────────────┐
│ 7. Safe Evidence Pipeline & State Persistence            │
│    • Non-inflationary evidence record ──► Student Brain │
│    • Update ConversationContext in SQLite                │
└────────────────────────────┬─────────────────────────────┘
                             │
                             ▼
              Progressive Streaming to Learner
```

---

## 2. Core Schemas & Data Structures

### A. Structured Turn Interpretation
```python
class ConversationalGoal(str, Enum):
    DEFINITION = "DEFINITION"
    CAUSAL_EXPLANATION = "CAUSAL_EXPLANATION"
    ANALOGY_REQUEST = "ANALOGY_REQUEST"
    CONCRETE_EXAMPLE = "CONCRETE_EXAMPLE"
    FORMULA_INQUIRY = "FORMULA_INQUIRY"
    DERIVATION_REQUEST = "DERIVATION_REQUEST"
    VERIFICATION = "VERIFICATION"
    WHAT_IF_HYPOTHESIS = "WHAT_IF_HYPOTHESIS"
    PRACTICE_REQUEST = "PRACTICE_REQUEST"
    QUIZ_REQUEST = "QUIZ_REQUEST"
    SIMULATION_REQUEST = "SIMULATION_REQUEST"
    REPAIR_NOT_WHAT_I_ASKED = "REPAIR_NOT_WHAT_I_ASKED"
    REPAIR_STILL_CONFUSED = "REPAIR_STILL_CONFUSED"
    REPAIR_REPEATING_YOURSELF = "REPAIR_REPEATING_YOURSELF"
    TOPIC_TRANSITION = "TOPIC_TRANSITION"
    TOPIC_RETURN = "TOPIC_RETURN"
    CROSS_TOPIC_QUERY = "CROSS_TOPIC_QUERY"
    DIRECT_ANSWER_DEMAND = "DIRECT_ANSWER_DEMAND"
    OFF_TOPIC = "OFF_TOPIC"

@dataclass
class TurnInterpretation:
    raw_utterance: str
    intent: IntentType
    goal: ConversationalGoal
    topic_id: str
    concept_id: str
    question_type: str                  # "why", "how", "what_if", "definition", "comparison", "none"
    student_affect: AffectiveState      # CURIOUS, CONFUSED, FRUSTRATED, CONFIDENT, NEUTRAL
    requested_depth: str                # "BASIC", "INTERMEDIATE", "RIGOROUS"
    resolved_references: Dict[str, str] # e.g. {"it": "light ray in glass", "that formula": "Snell's Law"}
    is_repair_signal: bool
    repair_type: Optional[str]
    requires_retrieval: bool
    expanded_retrieval_query: str
    response_mode: str
    cross_system_action: Optional[Dict[str, Any]]
```

### B. The 7-Layer `ConversationContext`
```python
@dataclass
class ConversationContext:
    session_id: str
    student_id: int
    active_topic_id: str
    active_concept_id: str
    
    # Layer 1: Immediate Context (Rolling turns)
    recent_turns: List[Dict[str, Any]] # Last 6 turns with student message, assistant message, and resolved entities
    
    # Layer 2: Active Discussion Thread
    entity_registry: Dict[str, str]    # Known entities: "light_ray", "refraction", "glass_medium", "resistor_r1"
    current_question_under_discussion: Optional[str]
    active_hypothesis: Optional[str]
    unresolved_questions: List[str]
    attempted_representations: List[str] # ["TECHNICAL_DEFINITION", "WATER_PIPE_ANALOGY"]
    
    # Layer 3: Document Context
    active_book_id: str
    active_chapter: str
    last_cited_chunk_ids: List[str]
    last_citation_str: Optional[str]
    
    # Layer 4: Learner Context
    concept_mastery_map: Dict[str, float]
    known_misconceptions: List[str]
    
    # Layer 5: Longitudinal Context
    previous_session_topics: List[str]
    recalled_long_term_memories: List[str]
    
    # Layer 6: Action Context
    pending_action: Optional[Dict[str, Any]] # e.g. {"action": "LAUNCH_SIMULATION", "target": "ray_optics"}
    
    # Layer 7: Commitments
    open_commitments: List[str] # Promises to return to a topic or verify a calculation
```

---

## 3. Reference Resolution Engine

When a student uses pronouns or demonstratives (*it, this, that, they, them, the previous one, the first equation*):
1. **Salience Ranking**: Inspects `entity_registry` and recent turns.
2. **Grammatical Pattern Binding**:
   - "Why does it bend?" ──► maps "it" to the active physical subject (`light ray`).
   - "What if we double it?" ──► maps "it" to the most recently modified physical scalar (`voltage` or `resistance`).
   - "Is this related to Snell's law?" ──► maps "this" to the active physical phenomenon (`refraction`).
3. **Ambiguity Gate**:
   - If two candidate entities have equal salience, the system halts assumption and emits an explicit targeted clarification:
     *"Did you mean doubling the voltage or doubling the resistance?"*

---

## 4. Retrieval Planner: Context-Aware Book Search

1. **Selective Retrieval**:
   - If the student says: *"Thank you, that makes sense"* or *"I'm ready for a quiz"*, `requires_retrieval = False`.
2. **Query Expansion & Disambiguation**:
   - Replaces pronouns with bound entities:
     Raw: `"Why does it bend?"`  
     Expanded: `"refraction light ray changes speed boundary optical density Snell's law"`
3. **Prerequisite Remediating Scope**:
   - When student brain signals prerequisite deficit ($P(L_t) < 0.5$), retrieval boosts foundational definition blocks.

---

## 5. Adaptive Explanation & Representation Switcher

When the student signals confusion (`"I still don't understand"`, `"I don't get it"`, `"Can you explain differently?"`):
The system tracks `attempted_representations` in the conversation context.

```
Representation Hierarchy:
1. Conceptual Definition
      ▼ (fails)
2. Everyday Physical Analogy (e.g. car wheels hitting sand / water in pipes)
      ▼ (fails)
3. Concrete Numerical Example (e.g. 9V battery with 10Ω resistor, I = 0.9A)
      ▼ (fails)
4. Visual / Simulation Thought Experiment (e.g. ray tracing / breadboard)
      ▼ (fails)
5. Socratic Micro-Step Guided Inquiry (break down into simplest prerequisite)
```
**Invariant**: The system NEVER repeats the same explanation text when a learner signals confusion.

---

## 6. Response Validation Layer (15 Invariant Checks)

Before emitting any response to the student, the `ResponseValidator` verifies:
1. `V01_ACTUAL_QUESTION_ANSWERED`: Does response address the core inquiry?
2. `V02_CONCEPT_ACCURACY`: Is target concept scientifically congruent with Knowledge Graph?
3. `V03_REFERENCE_BOUND`: Were all pronouns accurately resolved?
4. `V04_DOCUMENT_GROUNDED`: Are claims supported by the uploaded textbook chunks?
5. `V05_CONTEXT_CONTINUITY`: Is the response continuous with prior turns?
6. `V06_NO_TOPIC_DRIFT`: Did the assistant remain on the active learning thread?
7. `V07_NO_EXPLANATION_REPETITION`: Is the response distinct from previously attempted explanations?
8. `V08_CONFUSION_ACKNOWLEDGED`: If student was confused, was the confusion addressed with a new representation?
9. `V09_NO_OVER_INTERROGATION`: Did assistant avoid interrogating when student asked for an explanation?
10. `V10_SOCRATIC_POLICY`: Was answer withheld ONLY when pedagogical policy demands guided discovery?
11. `V11_NO_UNSUPPORTED_FACTS`: Zero hallucinations beyond curriculum source.
12. `V12_CITATION_RELEVANCE`: Does the attached citation directly support the assertion?
13. `V13_MISCONCEPTION_HANDLING`: Were known misconception traps handled via counterexample?
14. `V14_ACTION_TRIGGERED`: Was structured action emitted if student requested a simulation or quiz?
15. `V15_STUDENT_AGENCY_RESPECTED`: If student asked for a direct answer or a quiz, was their preference honored?

---

## 7. Cross-System Action Gateway

When the student expresses intent to see, experiment, or test themselves:
- `"Can you show me?"` / `"I want to see this"` ──►
  ```json
  {
    "action": "LAUNCH_SIMULATION",
    "facility": "ray_optics",
    "concept_id": "OPT_02",
    "params": {"angle_of_incidence": 30.0, "medium": "glass"}
  }
  ```
- `"Quiz me on this"` / `"Test me"` ──►
  ```json
  {
    "action": "START_CHALLENGE",
    "concept_id": "EC_05",
    "difficulty": "ADAPTIVE"
  }
  ```
- `"Show me the brain map"` ──►
  ```json
  {
    "action": "NAVIGATE_PAGE",
    "target": "/brainmap",
    "focus_concept": "EC_05"
  }
  ```
The frontend `ChatInterface.jsx` renders an interactive **OneBuk Action Banner** and provides immediate one-click facility jumping!

---

## 8. Raspberry Pi 4 Edge Feasibility & Performance

- **Fast-Path Deterministic Execution**:
  - Reference resolution and goal parsing execute via pre-compiled regex tables and semantic AST dictionaries in **$< 1.5\text{ ms}$**.
  - Hybrid RAG retrieval executes in **$< 18\text{ ms}$** via SQLite FTS5 and in-memory NumPy vector tables.
  - Total pre-generation time: **$< 25\text{ ms}$**.
- **Offline Self-Containment**:
  - Full pipeline functions without external cloud network requests.
  - Uses local model provider (Ollama / llama-cpp GGUF) or high-fidelity deterministic semantic reasoning engine when running offline.
