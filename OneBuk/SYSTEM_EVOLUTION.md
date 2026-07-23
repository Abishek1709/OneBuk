# OneBuk OS: System Evolution & Architecture Log

This document serves as an automated chronological record of major upgrades, architectural decisions, and intelligence-layer enhancements in the OneBuk project.

---

## [2026-05-12] Wave 3: Predictive Cognition & Socratic Orchestration

### 1. Socratic Orchestrator (Signal Grounding)
- **What**: Transitioned the companion from a standard chatbot to a signal-grounded pedagogical orchestrator.
- **Architectural Changes**:
    - Implemented `SignalDetector.py` for real-time emotional and cognitive state analysis (Confusion, Frustration, Drift).
    - Refactored `TutoringCore` to follow a "Triple-Signal" flow: Interpret → Orchestrate → Generate.
- **Reasoning**: To ensure the AI refuses to give direct answers (The Socratic Shield) and instead adapts its scaffolding based on the learner's actual mental state.

### 2. ACSE Engine (Adaptive Cognitive Stabilization Engine)
- **What**: A predictive layer that models knowledge decay and predicts dependency collapse.
- **Architectural Changes**:
    - **Non-Uniform Decay**: Implemented separate exponential decay curves for **Recall**, **Conceptual**, and **Application** dimensions.
    - **Collapse Prediction**: Added logic to detect "Downstream Instability." If a prerequisite node weakens, the engine calculates the risk pulse propagating to all dependent topics.

### 3. CSO (Cognitive Session Orchestrator)
- **What**: Evolved the Companion from a reactive tutor into a long-term session manager that dynamically shifts strategies based on real-time cognitive states.
- **Architectural Changes**:
    - **Reasoning State Machine**: Implemented 5 modes: **Diagnostic, Challenger, Recovery, Reflective, and Transfer**.
    - **Thinking Path Reconstruction**: Added an engine to trace logical steps and identify the exact "break-point" in student reasoning.
    - **Deep Signal Vector**: Expanded from 5 to 12+ signals, including **Confidence-Competence Gap** and **Cognitive Load**.
    - **Recovery Intelligence**: Built behavior classification (Self-Corrector vs. Gives Up) to modulate intervention intensity.
    - **Meta-Cognitive Coaching**: Integrated automated coaching moments that teach students how to self-correct and reflect.
- **Reasoning**: To transition from "conversation-based tutoring" into a persistent computational model of the learner's mind, focusing on long-term cognitive stability and active thinking.
- **Reasoning**: To move from reactive tutoring (fixing mistakes) to preventive tutoring (stabilizing knowledge before it's forgotten).

### 3. Temporal Cognition Layer
- **What**: A behavioral memory system that tracks student performance over time.
- **Architectural Changes**:
    - Added `learning_events` table to log granular struggle/recovery patterns.
    - Added `cognitive_history` table for time-series mastery tracking.
- **Reasoning**: Enables the system to recognize "learning plateaus" and "breakthrough speeds" rather than just looking at a static snapshot.

### 4. Hybrid Graph Layout & Edge Typing
- **What**: Upgraded the Brain Map visualization for cognitive stability and reasoning depth.
- **Architectural Changes**:
    - **Typed Edges**: Differentiated between `prerequisite`, `analogy`, and `misconception`.
    - **Hybrid Layout**: Implemented deterministic positions for Main Topics (Level 1) to prevent "graph chaos," while sub-topics use force-simulation to "bloom."
    - **Instability Pulse**: Added real-time visual pulsating rings for nodes at high risk of collapse.
- **Reasoning**: To mirror how human memory retrieval works—structured foundations with fluid local neighborhoods.

### 5. Cognitive Simulation Sandbox
- **What**: A visual "Time Travel" tool to simulate knowledge decay.
- **Architectural Changes**:
    - Integrated a `timeOffset` state in the frontend to model future cognitive states.
    - Implemented real-time client-side ACSE decay calculation for the entire knowledge graph.
- **Reasoning**: To allow students to visualize the "Forgetting Curve" and proactively identify when they will lose mastery of foundational topics.

### 6. Multi-Dimensional UI (The Digital Twin)
- **What**: Replaced scalar progress bars with a comprehensive Cognitive Profile view.
- **Architectural Changes**:
    - Updated `GraphPage` and `ConceptGraph` to render individual bars for Recall, Conceptual, and Application metrics.
    - Integrated stability and instability risk scoring directly into the node detail panels.
- **Reasoning**: To provide a high-fidelity view of the student's "mental fingerprint."

---

## [Next Steps / Planned]
- **Haptic/Voice Feedback**: Mastery breakthrough signals for F10 Voice Mode.
- **Curriculum Pruning**: Automated removal of redundant prerequisite links based on student mastery patterns.
