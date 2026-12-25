# ONEBUK / IAECLS — CHAT INTELLIGENCE & AGENT VILLAGE FORENSIC BASELINE

**Document Version:** 1.0.0-FORENSIC-BASELINE  
**Date of Audit:** November 22, 2026  
**Auditor:** Principal Software Architect, Cognitive Systems Engineer, and Forensic Code Analyst  
**Target Systems:** OneBuk Conversational Engine, Governor, Agent Village, and Educational Activity Pipeline  
**Execution Context:** Source-level forensic verification against live workspace code and database  

---

## 1. EXECUTIVE SUMMARY & FORENSIC VERDICT

A comprehensive forensic audit of the OneBuk conversational learning interface (Chat Area) and the Agent Village subsystem reveals a fundamental structural disconnection:

1. **The Disconnection**: The Chat Area and Agent Village currently operate as two largely independent systems. While the Chat Area streams pedagogical dialogue using Governor and local Ollama (`gemma3:1b`), and Agent Village maintains an in-memory event bus and background production engine, **the Chat Area never delegates learning needs, diagnostic requests, or activity planning to the Village**. The Governor merely dispatches generic `TURN_STARTED` and `TURN_COMPLETED` logging events to the Village event bus; the Village is never asked to analyze the learner's needs, configure an experiment, or prepare an assessment in response to chat utterances.
2. **The 12 Council Agents Reality**: The 12 specialized Council Agents specified in architecture documents (*Dean of Academy, Curator of Socratic Vault, Chief Scribe, Mastery Guardian, Simulation Engineer, Game Master, Diagnostic Arbiter, Companion Link, Parent Liaison, Curriculum Lead, Factory Overseer, Hardware Sentinel*) **do not exist as executable agents in the backend**. Instead, `backend/core/agent_village.py` (lines 105–130) maintains a dictionary of system modules (`governor`, `evidence_engine`, `student_brain`, `knowledge_graph`, `diagnostic`, `pedagogy`, `coach`, `simulation`, `hardware_bridge`, `resource_monitor`, `documentation`, `qa`), where `documentation` and `qa` are explicitly hardcoded as *"Not a runtime agent"*.
3. **Intent Classification Fragmentation**: Intent classification is fractured across three incompatible layers:
   - `backend/core/intent_classifier.py` defines only 8 `IntentType`s with `CONCEPT_KEYWORDS` hardcoded exclusively for Class 10 Electricity (`EC_01`–`EC_10`). If a student asks about Chemistry (Matter), Mathematics (Quadrilaterals), or History, intent detection fails or defaults.
   - `backend/core/conversational_intelligence.py` defines 40+ `ConversationalGoal`s.
   - `backend/core/turn_contract.py` defines 14 `IntentCategory`s.
4. **Socratic Shield Miscalibration**: In `backend/core/governor.py` (line 973), direct teaching is blocked if `p_state.get("mastery_score", 0.0) < 70.0`. Even when a student asks a direct explanation question (*"Explain magnetic field"* or *"What does magnetic flux mean?"*), the system forces high scaffolding and Socratic probing instead of teaching directly.
5. **Context Hardcoding & Leaks**: In `backend/core/active_context.py` (lines 41–49), default topic attributes default to Electricity: `book_id="science"`, `topic_id="ncert_physics_class10_electricity"`, `concept_id="EC_05"`. In `backend/core/governor.py` (lines 828–857), subject detection uses brittle `startswith("EC_")`, `startswith("QUAD_")` checks.
6. **Frontend Preparedness**: On the frontend, `OneBuk/frontend/src/components/AdaptiveResponseRenderer.jsx` and `ChatInterface.jsx` already implement advanced rendering for structured educational blocks, including `ACTIVITY_CARD`, `CHECK_QUESTION`, and `CITATIONS`. However, the backend rarely constructs executable `ACTIVITY_CARD` blocks linked to real Village jobs.

---

## 2. ACTUAL EXECUTION TRACE: USER MESSAGE TO RENDERED RESPONSE

The diagram below maps the actual runtime execution path from the moment a student sends a message in `ChatInterface.jsx` to the final token streamed to the browser:

```
[Student Utterance in Browser]
       │
       ▼
1. ChatInterface.jsx (L212-229)
   POST /api/chat/message/stream
   { session_id, message, concept_id, book_id, topic_id, student_id, format: "sse", circuit_state }
       │
       ▼
2. backend/main.py (L1244-1320)
   @app.post("/api/chat/message/stream")
   Resolves active context from active_context_store.
   Calls Governor.process_conversational_turn_stream(...)
       │
       ▼
3. backend/core/governor.py (L784-1560)
   a. L820-864: Context resolution & domain prefix matching (EC_, QUAD_, FR_, MATT_, OPT_).
   b. L869: Ensure session_id (self.start_session).
   c. L881-889: Record user message into MCP (Short-Term Episodic Buffer).
   d. L893-906: DISPATCH TO VILLAGE -> Event "TURN_STARTED" (just logs to circular buffer).
   e. L910: conversational_engine.process_turn_input(...) -> returns (interp, conv_ctx, ret_plan).
   f. L916: self.intent_classifier.classify(...) -> returns intent_res (8 intents, EC-only keywords).
   g. L973: Checks BKT mastery: if mastery < 70.0, imposes Socratic constraints.
   h. L993-1015: Textbook retrieval via BookDatabaseRetriever or HybridRetriever.
   i. L1035-1085: Sets scaffolding level (HIGH / MODERATE / LOW).
   j. L1225-1251: YIELDS SSE EVENT: "stage1_grounding" { intent, intent_category, dialogue_role, ... }.
   k. L1278-1295: Calls coach_svc.generate_stream(...) -> calls local Ollama (gemma3:1b).
   l. L1298-1325: YIELDS SSE EVENTS: "token" { token: "..." } delta stream.
   m. L1431-1455: TurnContractBuilder.build(...) -> generates structured TurnContract.
   n. L1462-1475: Updates ConversationContext lifecycle stage.
   o. L1517-1530: Persists chat message and decision trace into SQLite chat_history.
   p. L1534-1548: DISPATCH TO VILLAGE -> Event "TURN_COMPLETED" (logs latency and tokens/sec).
   q. L1553-1560: YIELDS SSE EVENT: "done" { coach_response, turn_contract, telemetry }.
       │
       ▼
4. ChatInterface.jsx (L239-310)
   Parses SSE chunks:
   - stage1_grounding -> updates message header.
   - token -> appends text deltas to message bubble.
   - done -> finalizes message with turn_contract.
       │
       ▼
5. AdaptiveResponseRenderer.jsx (L1-676)
   Renders message using TurnContract response blocks:
   - PLAIN_EXPLANATION / CONCEPT_REVEAL
   - CHECK_QUESTION (with hint and answer input form)
   - CITATIONS (curriculum citations)
   - ACTIVITY_CARD (if present, renders launch button)
```

### Forensic Finding: Missing Village Step
Notice step 3d and 3p: **No task is created in Agent Village**. No agent in the Village receives a work item. The Village does not select an activity, check prerequisite gaps, or prepare simulations. The Chat Area operates entirely inside `governor.py` + `coach_service.py` + Ollama.

---

## 3. ACTUAL EXECUTION TRACE: AGENT VILLAGE

The diagram below maps how Agent Village executes its operations:

```
[Client / API Request: /api/village/*]
       │
       ├──────────────────────────────────────────────┬───────────────────────────────────┐
       ▼                                              ▼                                   ▼
A. /api/village/status                      B. /api/village/request             C. /api/village/events
   agent_village.py (L160)                     village_production_engine.py         agent_village.py (L214)
   Returns _agents dictionary.                 (L130: request_activity)             Returns event_buffer
   Heartbeats are static timestamps            Enqueues ProductionJob in            circular deque (500 events).
   or updated on dispatch_event.               village_production_jobs table.       Events: TURN_STARTED,
                                               Spawns daemon worker thread          TURN_COMPLETED,
                                               _process_job(...)                    ACTIVITY_COMPLETED.
```

### Forensic Finding: Disconnected Components
1. **Agent Village is a Passive Event Sink**: `AgentVillage` in `agent_village.py` does not autonomously schedule, supervise, or assign work. Its `dispatch_event()` method simply looks up callbacks in `self._subscribers` and executes them synchronously.
2. **Production Engine is Independent**: `VillageProductionEngine` in `village_production_engine.py` operates as an independent subsystem. It has its own SQLite table (`village_production_jobs`), its own worker threads, and its own prompt builder. It is not coordinated by any "Factory Overseer" agent or "Dean of Academy".
3. **No Dynamic Task Lifecycle**: Tasks do not progress through the 14-stage state machine (`REQUEST_RECEIVED` → `CONTEXT_RESOLVED` → `NEED_ANALYSED` → `PLAN_CREATED` → `TASK_ACCEPTED` → `TASK_QUEUED` → `TASK_EXECUTING` → `OUTPUT_VALIDATED` → `ACTIVITY_REGISTERED` → `ACTIVITY_LAUNCHED` → `STUDENT_INTERACTION` → `OUTCOME_RECEIVED` → `TASK_COMPLETED`).

---

## 4. DETAILED COMPONENT AUDIT TABLE

| Component | Source File & Lines | Status | Forensic Observation & Identified Defects |
|---|---|---|---|
| **Governor Stream Pipeline** | `backend/core/governor.py`<br>L784–L1560 | **WORKING BUT ISOLATED** | Robust SSE streaming pipeline with token generation and turn contract building. **Defect**: Never requests interventions from Agent Village. Dispatches only 2 passive events (`TURN_STARTED`, `TURN_COMPLETED`). |
| **Intent Classification** | `backend/core/intent_classifier.py`<br>L1–L291 | **FRACTURED / BRITTLE** | Only 8 intent types. Keyword dictionary `CONCEPT_KEYWORDS` is hardcoded to `EC_01`–`EC_10`. Ignores non-physics subjects. Fails on combined intentions (*"I understand the theory, but I cannot solve numerical problems"*). |
| **Conversational Intelligence** | `backend/core/conversational_intelligence.py`<br>L1–L450 | **PARTIAL** | Defines 40+ `ConversationalGoal`s and pronoun resolution, but duplicates intent classification with `intent_classifier.py` and is partially overridden by Governor heuristics. |
| **Turn Contract Builder** | `backend/core/turn_contract.py`<br>L1–L734 | **WORKING** | Excellent 14-pattern educational block builder (`TurnContractBuilder.build`). Transforms raw LLM text into structured blocks (`CONCEPT_REVEAL`, `CHECK_QUESTION`, `CITATIONS`, `ACTIVITY_CARD`). |
| **Active Context Store** | `backend/core/active_context.py`<br>L1–L490 | **WORKING WITH HARDFALLBACKS** | Persists active learning context in SQLite `active_learning_contexts`. **Defect**: Hardcodes Electricity defaults (`EC_05`, `science`, `ncert_physics_class10_electricity`) on initialization. |
| **Textbook Retriever** | `backend/core/book_retriever.py`<br>L1–L307 | **WORKING** | Scoped `BookDatabaseRetriever` queries `book_chunks`, `curriculum_concepts`, `curriculum_activities`. Correctly prevents cross-topic leakage. Searches SQLite cleanly. |
| **Agent Village Core** | `backend/core/agent_village.py`<br>L1–L382 | **PASSIVE CONTAINER** | 12 agents are static descriptors in a dictionary (`VillageAgentInfo`). No executable agent contracts. `documentation` and `qa` are explicitly non-runtime. No task queue or lifecycle. |
| **Village Production Engine** | `backend/core/village_production_engine.py`<br>L1–L626 | **OPERATIONAL BUT DISCONNECTED** | Generates activities using Ollama `gemma3:1b` with deterministic fallback. Persists jobs in `village_production_jobs`. **Defect**: Never triggered from Chat turns; only from `/api/village/request`. |
| **Activity Registry** | `backend/core/activity_registry.py`<br>L1–L421 | **OPERATIONAL** | 130 activities registered in SQLite `activity_registry`. `find_ready_activity()` cleanly matches topic and concept without false cross-concept fallbacks. |
| **Village Game Economy** | `backend/core/village_game.py`<br>L1–L355 | **SIMULATED** | Manages XP, energy, building levels. **Defect**: Economy is updated via manual API calls (`/api/village/game/upgrade`, `/collect`), not tied to verified learning evidence from BKT. |
| **Frontend Chat Interface** | `OneBuk/frontend/src/components/ChatInterface.jsx`<br>L1–L874 | **OPERATIONAL** | Clean SSE streaming reader, abort controller on topic switch, role badges, latency telemetry. |
| **Adaptive Response Renderer** | `OneBuk/frontend/src/components/AdaptiveResponseRenderer.jsx`<br>L1–L676 | **OPERATIONAL** | Full rendering for interactive check questions, hints, answers, citations, and activity launch cards. |
| **Frontend Village Hub** | `OneBuk/frontend/src/pages/VillageHubPage.jsx`<br>L1–L1212 | **OPERATIONAL UI** | Renders 12 agents, event logs, active jobs, and canvas. However, agent statuses are largely idle or cosmetic because backend agents lack real execution loops. |

---

## 5. ROOT CAUSES OF EXISTING DEFECTS

1. **Architectural Gap: Missing Chat-to-Village Orchestrator**: There is no mediator between the conversational turn and the Village production/planning engine. Governor considers its job done once Ollama streams text. It does not treat a student's expression of confusion, activity request, or test request as an operational task.
2. **Missing Council Agent Executable Implementations**: The 12 Council Agents were conceived as conceptual roles rather than concrete classes with inputs, execution methods, outputs, and event handlers.
3. **Over-Scaffolding in Pedagogical Heuristics**: The Governor's pedagogical arbitration conflates *teaching a new concept* with *giving away assessment solutions*. When a student asks for a basic explanation, if their BKT mastery score is low, the system incorrectly assumes they are attempting an assessment and withholds direct explanation.
4. **Keyword-Based Hardcoding**: The intent classifier relies on static Python dictionary mappings for `EC_01`–`EC_10`. When OneBuk added Mathematics, History, and Chemistry (Matter), the intent classifier was not generalized.

---

## 6. COMPONENTS WORTH PRESERVING

The following components are robust, well-architected, and must be preserved:
1. **`BookDatabaseRetriever`** (`backend/core/book_retriever.py`): Scoped, leak-free SQLite retrieval across NCERT textbooks.
2. **`TurnContractBuilder` & `TurnContract`** (`backend/core/turn_contract.py`): Outstanding response structuring engine that bridges raw LLM output to rich frontend components.
3. **`AdaptiveResponseRenderer.jsx`**: Rich, touch-optimized educational UI component supporting interactive check questions, hints, and activity cards.
4. **`ChatInterface.jsx`**: Robust SSE streaming handler with stream cancellation and progressive UI updates.
5. **`ActivityRegistry`** (`backend/core/activity_registry.py`): Persistent catalog with strict concept matching.
6. **`VillageProductionEngine`** (`backend/core/village_production_engine.py`): Durable production job lifecycle with textbook grounding and deterministic fallbacks.
7. **`StudentBrain`** (`backend/core/student_brain.py`): Authoritative Bayesian Knowledge Tracing engine.

---

## 7. TARGET CHAT-VILLAGE INTEGRATION ARCHITECTURE

```
                                STUDENT
                                   │
                                   ▼
                         [Chat Area (Frontend)]
                                   │
                                   │ POST /api/chat/message/stream
                                   ▼
                    [Intent Understanding Engine]
              (21 Structured Intent Categories + Context)
                                   │
                                   ▼
              ┌────────────────────────────────────────┐
              │      Governor / Learning Intelligence   │
              └───────────────────┬────────────────────┘
                                  │
                 ┌────────────────┴────────────────┐
                 ▼                                 ▼
      [Direct Teaching Flow]              [Village Task Flow]
      - Textbook Grounding                - Dean of Academy
      - Concept Explanation               - Diagnostic Arbiter
      - Socratic Dialogue                 - Simulation Engineer
      - Progressive Stream                - Factory Overseer
                 │                                 │
                 │                                 ▼
                 │                      [Task Lifecycle Engine]
                 │                      (14 Operational States)
                 │                                 │
                 │                                 ▼
                 │                       [Activity Registry]
                 │                                 │
                 │                                 ▼
                 │                     [Launch Card In Chat]
                 │                                 │
                 ▼                                 ▼
        [Rendered Chat Turn] <──────── [Activity Completed]
                                        (Evidence -> StudentBrain)
```

---

## 8. STEP-BY-STEP IMPLEMENTATION PLAN

To fulfill the user's requirements across Milestones 1 through 5, the following sequence will be executed:

### Milestone 1: Chat Intelligence Repair
1. **Unified Intent Understanding Engine**: Expand `backend/core/intent_classifier.py` and unify with `turn_contract.py` to support all 21 required intent categories (`GREETING`, `CURRICULUM_OVERVIEW`, `CONCEPT_EXPLANATION`, `DEEP_EXPLANATION`, `CONCEPT_CLARIFICATION`, `CONFUSION`, `MISCONCEPTION`, `EXAMPLE_REQUEST`, `NUMERICAL_PROBLEM`, `PROBLEM_GUIDANCE`, `PRACTICE_REQUEST`, `TEST_REQUEST`, `ACTIVITY_REQUEST`, `SIMULATION_REQUEST`, `REVISION_REQUEST`, `PROGRESS_REQUEST`, `TOPIC_SWITCH`, `BOOK_SWITCH`, `CONTEXT_CONTINUATION`, `FEEDBACK`, `GENERAL_QUESTION`). Remove hardcoded Electricity keywords; make keyword extraction dynamic based on the active topic's concept catalog.
2. **Pedagogy & Socratic Shield Recalibration**: Update `backend/core/governor.py` so that basic explanations, deep explanations, curriculum overviews, and examples are taught directly and thoroughly regardless of mastery score. Restrict Socratic withholding strictly to active tests and problem assessments.
3. **Topic & Context Continuity**: Fix `ActiveLearningContext` in `backend/core/active_context.py` to eliminate hardcoded defaults. Implement clean topic switching lifecycle (`activate`, `update`, `suspend`, `restore`, `clear`).

### Milestone 2: Village Operational Integration & Real Agent Lifecycle
1. **The 12 Council Agents Implementation**: Implement concrete Council Agent classes in `backend/core/council_agents.py` with typed contracts, operational responsibilities, and execution methods for all 12 agents:
   - Dean of Academy (Orchestration Lead)
   - Curator of Socratic Vault (Pedagogy Guard)
   - Chief Scribe (Textbook Grounding & Verification)
   - Mastery Guardian (BKT State & Twin Monitor)
   - Simulation Engineer (MNA & Lab Verifier)
   - Game Master (Flow & Economy Balancer)
   - Diagnostic Arbiter (Misconception Hunter)
   - Companion Link (Affective & Wellness Bridge)
   - Parent Liaison (Audit & Progress Transparency)
   - Curriculum Lead (Syllabus & Pace Planner)
   - Factory Overseer (Activity Production Scheduler)
   - Hardware Sentinel (Thermal & Memory Watchdog)
2. **Task Orchestration Lifecycle**: Create `backend/core/village_task_engine.py` with persistent task states (`REQUEST_RECEIVED` through `TASK_COMPLETED`). Ensure tasks survive restarts in SQLite.
3. **Bridge Agent States to Event Bus**: Update `backend/core/agent_village.py` to route events to Council Agents and reflect real agent execution states (`IDLE`, `OBSERVING`, `ANALYSING`, `PLANNING`, `WORKING`, `WAITING`, `COMPLETED`, `FAILED`).

### Milestone 3: Chat-to-Village Orchestration
1. **Intelligent Learning Intervention Planner**: When Governor detects `CONFUSION`, `MISCONCEPTION`, `ACTIVITY_REQUEST`, `SIMULATION_REQUEST`, or `TEST_REQUEST`, it creates a Village Task.
2. **Activity Discovery & Production Handoff**: The Village task checks `ActivityRegistry` for a matching ready activity; if absent, it enqueues a job with `VillageProductionEngine`.
3. **Chat Response Augmentation**: Governor embeds the resulting `activity_reference` and action card directly into the `TurnContract` payload streamed to the frontend.
4. **Closed-Loop Evidence Return**: When an activity finishes, `ACTIVITY_COMPLETED` updates `StudentBrain`, logs evidence, and notifies Chat to discuss the result.

### Milestone 4: Frontend Transformation & Integration Testing
1. **Village Hub Updates**: Update `VillageHubPage.jsx` and `IsometricVillageCanvas.jsx` to render real Council Agent states, real active tasks, and real hardware telemetry.
2. **Chat Activity Actions**: Wire `ChatInterface.jsx` action click handlers to launch the designated application route (e.g. `/simulate/EC_05`, `/games/match`, `/arena/battle/EC_05`) with task metadata.
3. **End-to-End Validation**: Run integration tests across all major workflows (explanation, confusion diagnosis, simulation launch, assessment, topic switch).

---

*Baseline audit complete. Proceeding immediately to Milestone 1 implementation.*
