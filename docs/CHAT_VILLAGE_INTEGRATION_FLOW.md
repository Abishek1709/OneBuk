# OneBuk / IAECLS — Chat Area & Agent Village Integration Flow
**Document ID:** DOC-INTG-FLOW-004  
**Status:** IMPLEMENTED & VERIFIED  
**Integration Scope:** ChatInterface <---> Conversational Governor <---> Village Council <---> Learning Applications  

---

## 1. Architecture Flow Map

The Chat Area is where the student expresses inquiries, claims, confusions, and intentions. Agent Village is the operational engine that plans, prepares, registers, and tracks learning experiences.

```mermaid
flowchart TD
    subgraph Chat Area (Frontend)
        UI_Input[Student Enters Utterance] --> UI_Stream[SSE Stream Client]
        UI_Card[Activity Recommendation Card] --> UI_Launch[Student Clicks 'Launch Activity']
        UI_Done[Complete TurnContract Rendered]
    end

    subgraph Conversational Governor (Backend)
        UI_Stream --> Gov_Stream[Governor.process_conversational_turn_stream]
        Gov_Stream --> Gov_Classify[Unified Intent Classifier]
        Gov_Stream --> Gov_Grounding[Stage 1 Grounding Event < 30ms]
        Gov_Stream --> Gov_LLM[Stage 2 Token Stream]
        Gov_Stream --> Gov_Persist[Stage 3 Atomic Persistence]
    end

    subgraph Village Council (Command Centre)
        Gov_Classify -->|CONFUSION / SIMULATION / TEST| VC_Plan[plan_learning_intervention]
        VC_Plan --> VC_Dean[Dean of Academy: Task Created]
        VC_Plan --> VC_Diag[Diagnostic Arbiter: Gap Analysis]
        VC_Plan --> VC_Curator[Curator: Pedagogical Safety]
        VC_Plan --> VC_Factory[Factory Overseer: Activity Verified]
        VC_Factory -->|activity_card| Gov_Grounding
    end

    subgraph Application Ecosystem
        UI_Launch --> App_Sim[Circuit Simulation / Particle Lab]
        App_Sim --> App_Event[Procedural Interaction Event]
        App_Event --> Gov_Evidence[Evidence Engine & BKT Update]
    end

    Gov_Grounding --> UI_Card
    Gov_LLM --> UI_Stream
    Gov_Persist --> UI_Done
```

---

## 2. Detailed Scenario Integration Flows

### Scenario 1: Concept Explanation Flow (Direct Instruction)
When a student asks a direct conceptual question (`CONCEPT_EXPLANATION`, `DEEP_EXPLANATION`):
1. **Classifier**: Detects `IntentType.CONCEPT_EXPLANATION` (e.g., `"What is electric current?"`).
2. **Governor**: Sets `directive.strategy = "FOUNDATIONAL_EXPLANATION"` and `directive.scaffolding_level = "LOW"`. Even if the student has 0.0% mastery, the system **never withholds the explanation**.
3. **Stage 1**: Emits `teaching_move: FOUNDATIONAL_EXPLANATION`, authentic textbook citation from Class 10 NCERT Physics, and mental-model anchor.
4. **Stage 2**: Streams clear, grounded explanation of electric current ($I = Q / t$) and SI units (Amperes).
5. **Stage 3**: Persists turn to `chat_history` and emits `TURN_COMPLETED` event to Agent Village.

---

### Scenario 2: Confusion & Village Intervention Flow
When a student signals confusion (`CONFUSION`, `MISCONCEPTION`):
1. **Classifier**: Detects `IntentType.CONFUSION` (e.g., `"I am totally confused about how voltage causes current flow"`).
2. **Governor**: Sets `directive.strategy = "RETEACH_PREREQUISITE"` (`scaffolding_level="HIGH"`).
3. **Village Council Intervention**:
   - `Dean of Academy`: Creates task `tsk_...` (`REQUEST_RECEIVED`).
   - `Diagnostic Arbiter`: Identifies missing prerequisite (`EC_01` charge flow or `EC_03` potential difference).
   - `Factory Overseer`: Verifies interactive circuit activity for `EC_02`.
   - Produces `activity_card`: `{"facility": "simulation", "route": "/simulate/EC_02", "status": "READY"}`.
4. **Stage 1**: Emits grounding with `village_task` and attaches `cross_system_action: SUGGEST_ACTIVITY`.
5. **Frontend**: Displays the **Village Activity Preparing Card** inline with a `"Launch Activity →"` button.
6. **Execution**: If student clicks launch, client-side navigation transitions to `/simulate/EC_02`.

---

### Scenario 3: Interactive Simulation Flow
When a student explicitly demands a lab experiment (`SIMULATION_REQUEST`):
1. **Classifier**: Detects `IntentType.SIMULATION_REQUEST` (e.g., `"Can we run a simulation to test this circuit?"`).
2. **Governor**: Invokes `village_council.plan_learning_intervention(...)`.
3. **Simulation Engineer**: Verifies simulation matrix configuration (MNA circuit solver for `EC_05`).
4. **Stage 1 Grounding**: Returns `activity_card` with route `/simulate/EC_05` and title `"Interactive Experiment: EC_05"`.
5. **CoachService**: Welcomes the student's initiative to test hands-on, framing the physical observation they should look for.

---

### Scenario 4: Diagnostic Challenge Flow (No Answer Leakage)
When a student requests practice or testing (`TEST_REQUEST`, `PRACTICE_REQUEST`):
1. **Classifier**: Detects `IntentType.TEST_REQUEST` (e.g., `"Quiz me on Ohm's Law"`).
2. **Governor**: Sets `directive.strategy = "DIAGNOSTIC_CHALLENGE"`.
3. **Socratic Shield**: Enforces strict answer protection. The response contains a challenging conceptual or numerical inquiry without giving away the answer.
4. **Turn Contract**: Formulates a structured `CheckQuestion` block rendered as an interactive assessment input.

---

### Scenario 5: Dynamic Topic Switch Flow (Context Isolation)
When a student asks to change chapters (`TOPIC_SWITCH`, `BOOK_SWITCH`):
1. **Classifier**: Detects `IntentType.TOPIC_SWITCH` (e.g., `"Let's switch to Matter in Our Surroundings"`).
2. **Governor**:
   - Matches target topic against `dynamic_nodes`.
   - Calls `active_context_store.switch_topic(student_id, book_id="39", topic_id="matter", default_concept="MATT_01")`.
   - Resets active concept to `MATT_01`.
   - Isolates retrieval scope to Book 39.
3. **Zero-LLM Fast Path**: Immediately streams:
   `"Switched context to Matter in Our Surroundings! Let's begin exploring particulate nature of matter. What would you like to know first?"`
4. **Total Latency**: `< 12 ms`. Zero token waste, zero LLM hallucination.

---

### Scenario 6: Zero-LLM Greeting Flow
When a student enters a casual greeting (`GREETING`):
1. **Classifier**: Matches `IntentType.GREETING` (e.g., `"Hello Pip! Good morning!"`).
2. **Governor**: Bypasses heavy RAG search and local Ollama model.
3. **Stream**: Immediately streams warm greeting from Pip:
   `"Hello! I'm Pip, your AI learning companion. What concept or topic would you like to explore today?"`
4. **Total Latency**: `< 2.5 ms`. Completely avoids unprompted lecturing about school textbooks when the student only said hello.
