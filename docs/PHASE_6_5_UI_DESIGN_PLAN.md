# Phase 6.5 — Apple-Inspired Production Learner Workstation & UI Design Plan

**Document Version:** 1.0.0  
**Phase:** 6.5 — Production Learner Workstation & End-to-End UI Integration  
**Role:** Senior Product Designer + UX Architect + Frontend Architect + UI Engineer  
**Status:** **APPROVED FOR PROTOTYPING & IMPLEMENTATION** ✅  
**Target Viewports:** 1024x600 (Raspberry Pi 7" Touchscreen), 1280x800 (Laptop/Chromebook), 1920x1080 (Desktop), Mobile/Tablet  

---

## 1. Executive Summary & Product Philosophy

The backend of **OneBuk / IAECLS** is a sophisticated, multi-pillar cognitive engine:
- `DocumentTree AST` knowledge compiler & SQLite `.pkg` Knowledge Packs (Phase 6.1)
- In-process 256-dim `FastHashingEmbedder` & Edge Hybrid RAG with exact NCERT citations (Phase 6.2)
- Closed-Loop Conversational Governor with Socratic Shield enforcement (Phase 6.3)
- State-Machine Task Engine & Anomaly Suggestion Hardening (Phase 6.4)
- 5-Stage Bayesian Knowledge Tracing Cognitive Twin & Longitudinal Ebbinghaus memory decay (Slice 5.1)
- Modified Nodal Analysis (MNA) Linear Circuit Solver with Prediction-Before-Simulation (Slice 5.3)

**However: The learner does not and should not see the backend complexity.**

The learner primarily experiences typography, spatial rhythm, clarity of thought, animation fluidity, sense of progress, and emotional confidence.

The overarching design principle of Phase 6.5 is:
> **"OneBuk understands how I learn."**  
> *Not:* "OneBuk has many complex backend modules."

We draw inspiration from Apple's design mastery—restraint, visual hierarchy, progressive disclosure, tactile feedback, and typography—while creating an **original, calm, modern OneBuk visual identity** tailored for K-12 STEM education on edge workstations and the Raspberry Pi 4.

---

## 2. Current UI Audit & Friction Analysis

A comprehensive audit of the existing frontend (`OneBuk/frontend/src/`) and captured headless Edge screenshots (`docs/screenshots/current_ui/`) reveals significant usability bottlenecks:

```
CURRENT FRONTEND ARCHITECTURE (FRAGMENTED & TECHNICAL)
├── HomePage.jsx               → Pseudo-iOS springboard of 23 app icons ("OneBuk OS", "23 Modules")
├── Navbar.jsx                 → Dark developer bar with links: "Dashboard", "Brain Map", "Path", "Ingest", "Admin"
├── LearningPage.jsx           → Cluttered two-column layout showing raw internal vital signs (DNA, load, fatigue)
├── ChatInterface.jsx          → Dark chat box with raw JSON trace inspector buttons
├── SimulationPage.jsx         → Cramped sliders, technical physics parameters, modal interrupt
├── CognitiveTwinRadar.jsx     → Cold 5D radar polygon with mathematical vertices
└── SuggestionPills / Tasks    → Isolated utility banners detached from the primary journey
```

### Specific Friction Points Identified:
1. **The "Springboard" Antipattern**: `HomePage.jsx` displays 23 colorful app tiles (e.g., `f01 Companion`, `f02 PDF Brain`, `f07 Brain Map`). Students entering the app face choice paralysis. It fails to answer the foundational learner question: *"What should I do right now?"*
2. **ICU Vital Signs Overload**: In `LearningPage.jsx`, students are confronted with "Live Cognitive State Metrics" (Confidence 50%, Competence 50%, Cognitive Load 50%, Fatigue 0%), "Verbal Analytical 50%", and "Observation Narrative". This makes learners feel clinically monitored rather than supported.
3. **Exposed Technical Plumbing**: Primary navigation features "Ingest Book" and "Admin", while the chat exposes "Governor Trace Inspector" with raw JSON cycle traces.
4. **Modal Disruptions in Circuit Lab**: The prediction step in `CircuitLabEngine.jsx` appears as an intrusive modal dialog instead of an organic, narrative-driven 5-stage investigative journey.
5. **Lack of Pi Touchscreen Optimization**: Desktop hover states, small 24px buttons, and dense text layouts fail on the 1024x600 7-inch Raspberry Pi touchscreen.

---

## 3. Product Design Principles

1. **Calm Intelligence (The Invisible Engine)**:
   All Bayesian parameters, FTS5 scores, and Governor arbitration operate silently underneath. Complex cognitive states are translated into warm, empowering language:
   - *Bad:* `P(L) = 0.73, State = IN_PROGRESS`
   - *Good:* *"You're becoming confident with this concept."*
   - *Bad:* `Governor Decision: COGNITIVE_LOAD_REDUCTION`
   - *Good:* *"Let's pause and try a quick experiment together."*
2. **One Primary Action (Progressive Disclosure)**:
   The user interface never demands multiple competing decisions. At every screen, there is **one clear focal action** accompanied by subtle supporting options.
3. **Tactile Ergonomics (Touch-First for Pi 7")**:
   All buttons and interactive targets satisfy a minimum hitbox of **48x48px**. No interaction relies on mouse hover. Touch sliders feature large, draggable thumbs (28px).
4. **Experiential Science (Predict $\rightarrow$ Build $\rightarrow$ Measure $\rightarrow$ Reflect)**:
   Physical concepts are mastered through tactile cause-and-effect. Hypotheses are celebrated, not judged; differing outcomes are framed as exciting scientific discoveries.
5. **Reassuring Offline First-Class Experience**:
   Offline mode is treated as a natural state: *"Working locally — all notes and progress securely saved to this device"*.

---

## 4. Capability Matrix: Backend to UI Surfacing

| Feature Area | Backend Endpoint | Backend Authority | Current UI State | Production UI Surfacing (Phase 6.5) |
|---|---|---|---|---|
| **Learner Profiles** | `/api/auth/profiles`, `/api/auth/select-profile` | SQLite `students` table | Basic login page grid | Sleek profile avatar pill in header with one-tap switching |
| **Startup Due Reviews** | `/api/v1/sessions/{id}/startup`, `/warmup-response` | `StudentBrain.get_due_reviews()` | Hidden in `/graph` modal | Dedicated **"Spaced Warmup"** card on Home when decay occurs |
| **Active Task Progress** | `/api/v1/tasks/{id}/current`, `/tasks/start`, `/transition` | Phase 6.4 State Machine (`task_instances`) | Raw progress banner | **"Today's Next Step"** focal queue card with 4-step progress dots |
| **Contextual Recommendations** | `/api/v1/suggestions/{student_id}` | Phase 6.4 `SuggestionEngine` (4 vectors + flow rules) | Small pill buttons | Contextual suggestion cards ordered by priority on Home & Lab |
| **Socratic Dialogue & RAG** | `/api/chat/message`, `/api/chat/message/stream` | Phase 6.3 Governor + Socratic Shield | Standard chatbot | Calm conversational workspace with verified textbook citations |
| **Verified Curricular Citations** | RAG passages in Governor stream | SQLite Knowledge Pack AST | Raw code snippet | Elegant expandable citation card: *"Based on NCERT Class 10 Physics, Ch. 12"* |
| **Circuit Simulation Lab** | `/api/v1/interact/simulation`, `/api/simulation/{id}` | MNA Linear Solver & Evidence Engine | Technical slider panel | 5-stage tactile laboratory (Hypothesis $\rightarrow$ Build $\rightarrow$ Measure $\rightarrow$ Reflect) |
| **Cognitive Twin Visualization** | `/api/v1/brain/{student_id}` | 5D Cognitive Dimensions | Cold radar polygon modal | **"Your Learning Constellation"**: Progress rings + 5 clear dimension bars |
| **Knowledge Graph** | `/api/v1/graph/topology`, `/api/graph` | Directed Acyclic Graph (`concepts`) | Complex D3 graph canvas | Interactive, readable learning roadmap with status filters |
| **Governor Decision Traces** | `/api/v1/governor/traces/{student_id}` | SQLite `governor_decisions` | Invasive button on chat | Discreet **"Teacher / Inspector Mode"** accessible via profile settings |
| **Hardware Pi 4 Bridge** | `/api/v1/hardware/status`, `/toggle` | GPIO Hardware Bridge | Unlinked prototype | Quiet hardware status indicator: *"⚡ Pi 4 Lab Bridge Active"* |

---

## 5. Information Architecture & Navigation

We replace the 23-icon springboard and developer navigation with **Four Core Destinations** + a discreet **Learner Profile Drawer**:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│  ONEBUK LEARNER WORKSTATION NAVIGATION                                      │
├───────────────┬─────────────────────────────────────────────────────────────┤
│ 1. HOME       │ "What should I do now?" — Daily continuation hero, active   │
│               │ task queue, spaced retrieval warmup, growing concepts.      │
├───────────────┼─────────────────────────────────────────────────────────────┤
│ 2. LEARN      │ Focused concept exploration — Socratic Coach dialogue,      │
│               │ concept briefings, verified NCERT citations.                │
├───────────────┼─────────────────────────────────────────────────────────────┤
│ 3. LAB        │ Interactive Circuit Lab — Guided 5-step investigative loop, │
│               │ live MNA solver, illuminated LEDs, and virtual multimeter.  │
├───────────────┼─────────────────────────────────────────────────────────────┤
│ 4. PROGRESS   │ Cognitive Twin & Constellation — Knowledge graph progress,  │
│               │ 5-dimension mastery balance, retention stability.           │
├───────────────┴─────────────────────────────────────────────────────────────┤
│ [TOP BAR / DRAWER]: Profile Switcher · Offline Status · Teacher/Admin Tools │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Visual Representation on Viewports:
- **Desktop & Laptop ($\ge 1024\text{px}$)**: Clean floating header with brand glyph, 4 centered navigation tabs (`Home`, `Learn`, `Lab`, `Progress`), and right profile badge.
- **7-inch Raspberry Pi Touchscreen ($1024\text{x}600$)**: Streamlined layout with 52px tactile bottom navigation bar for effortless thumb reach, keeping the full 548px vertical height clear for learning content.

---

## 6. Detailed Screen Concepts

### 6.1 Home Screen Experience
```
┌─────────────────────────────────────────────────────────────────────────┐
│  ONEBUK                                      [🟢 Offline Ready] [Elena] │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  Good morning, Elena                                       Friday, Sep 18│
│                                                                         │
│  ┌───────────────────────────────────────────────────────────────────┐  │
│  │  CONTINUE YOUR JOURNEY                                            │  │
│  │                                                                   │  │
│  │  Electric Circuits & Ohm's Law                                    │  │
│  │  "Investigate how current divides across parallel resistors"      │  │
│  │                                                                   │  │
│  │  ●●●○ 75% Complete · Step 3: Measurement                          │  │
│  │                                                                   │  │
│  │  [ Resume Investigation → ]                                       │  │
│  └───────────────────────────────────────────────────────────────────┘  │
│                                                                         │
│  TODAY'S NEXT STEP                                                      │
│  ┌───────────────────────────────────────────────────────────────────┐  │
│  │  ⚡ Lab Challenge: Parallel Voltage Division                       │  │
│  │  Connect two 6-Ohm branches to achieve exactly 4.0A total current.│  │
│  │  [ Open Challenge in Lab ]                                        │  │
│  └───────────────────────────────────────────────────────────────────┘  │
│                                                                         │
│  YOUR LEARNING IS EVOLVING                                              │
│  ┌───────────────┐ ┌───────────────┐ ┌───────────────┐ ┌───────────────┐│
│  │ ● Charge      │ │ ● Current     │ │ ◐ Ohm's Law   │ │ ○ Resistance  ││
│  │ Mastered      │ │ Strong        │ │ Growing       │ │ Ready         ││
│  └───────────────┘ └───────────────┘ └───────────────┘ └───────────────┘│
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

### 6.2 Focused Learning Screen (`Learn`)
- **Header**: Concept title (`Ohm's Law & Resistance`), difficulty indicator (`Foundational Principle`), and breadcrumb back to roadmap.
- **Concept Briefing Card**: Quiet card with plain-language explanation, verified NCERT Class 10 reference, and the core equation ($I = \frac{V}{R}$) rendered in a clean monospace callout.
- **Socratic Dialogue Feed**:
  - Distinguishes Socratic questions, hints, and counterexamples.
  - Streaming token animation (smooth text reveal without jumpiness).
  - Expandable verified citation badges (`[ NCERT Class 10 Physics · Ch. 12 ]`).
  - Action prompts embedded into dialogue: `[ Try this in Circuit Lab ]`, `[ Give me a hint ]`.

### 6.3 Circuit Lab Experience (`Lab`)
- Built directly on `CircuitLabEngine.jsx` with the **5-Step Guided Investigation Protocol**:
  1. **Step 1 — Prediction**: *"What will happen to the total current if we add a second resistor in parallel?"* (3 large tactile choice cards).
  2. **Step 2 — Interactive Circuit Canvas**: Visual schematic with battery, switch, resistors, and LED.
  3. **Step 3 — Measurement**: Multimeter probes with color-coded leads (Red = Node 1, Black = Node 0) displaying real-time voltage and current.
  4. **Step 4 — Result & Comparison**: *"Your prediction matched the experiment! In parallel, each path draws current independently."*
  5. **Step 5 — Socratic Reflection**: One targeted inquiry connecting the experiment back to theory.

### 6.4 Progress & Cognitive Twin (`Progress`)
- Replaces raw polygons with **The Learning Constellation**:
  - **Mastery Rings**: Overall mastery progress ring ($74\%$).
  - **5 Dimensions of Understanding**:
    1. *Conceptual Foundations* — $85\%$ (Principles & models)
    2. *Mathematical Application* — $70\%$ (Formula calculations)
    3. *Experimental / Lab Skills* — $80\%$ (Circuit assembly & measurement)
    4. *Causal Reasoning* — $65\%$ (Tracing circuit behavior)
    5. *Knowledge Transfer* — $60\%$ (Applying to novel scenarios)
  - **Concept Horizon**: Grid of concepts sorted by status:
    - 🟢 *Mastered & Stable*
    - 🟡 *Currently Growing*
    - 🟠 *Review Due (Spaced Recall)*
    - ⚪ *Frontier (Unlocked)*

---

## 7. Design System & Visual Tokens

```css
/* ONEBUK PRODUCTION DESIGN TOKENS */
:root {
  /* Surfaces & Backgrounds */
  --ob-bg-canvas: #090d16;          /* Deep Obsidian — low eye strain */
  --ob-bg-surface: #111827;         /* Card Surface */
  --ob-bg-surface-elevated: #1a2234;/* Elevated Card / Hover */
  --ob-bg-translucent: rgba(17, 24, 39, 0.75);

  /* Borders & Dividers */
  --ob-border-subtle: rgba(255, 255, 255, 0.08);
  --ob-border-hover: rgba(255, 255, 255, 0.16);
  --ob-border-focus: #38bdf8;

  /* Accent Colors (Purpose-Driven, Not Neon) */
  --ob-accent-primary: #38bdf8;     /* Intelligence & Focus Cyan */
  --ob-accent-warm: #f59e0b;        /* Growth & Attention Amber */
  --ob-accent-success: #10b981;     /* Mastery & Verification Emerald */
  --ob-accent-danger: #f87171;      /* Caution & Friction Coral */

  /* Text Hierarchy */
  --ob-text-primary: #f8fafc;       /* Headlines & Body */
  --ob-text-secondary: #94a3b8;     /* Subtitles & Descriptions */
  --ob-text-muted: #64748b;         /* Meta tags, timestamps */

  /* Radii */
  --ob-radius-sm: 8px;
  --ob-radius-md: 14px;
  --ob-radius-lg: 20px;
  --ob-radius-full: 9999px;

  /* Shadows */
  --ob-shadow-card: 0 10px 30px rgba(0, 0, 0, 0.35);
  --ob-shadow-glow: 0 0 25px rgba(56, 189, 248, 0.15);
}
```

---

## 8. Raspberry Pi 4 (1024x600) Ergonomics

The official 7-inch Raspberry Pi touchscreen has specific hardware constraints:
1. **Resolution**: $1024 \times 600$ pixels (approx. $170\text{ PPI}$).
2. **Touch Target Standard**: All primary interactive buttons have a minimum height of **$48\text{px}$** and horizontal padding of **$20\text{px}$**.
3. **No Hover States**: All visual feedback triggers on `:active` and `touch-action: manipulation`.
4. **Thumb-Friendly Bottom Navigation**: On screens $\le 1024\text{px}$ wide, navigation moves to a fixed bottom bar with 4 big icons and labels.
5. **Reduced DOM & GPU Overhead**: Heavy CSS backdrop filters are constrained on the Pi 4's VideoCore VI GPU; lightweight solid translucent surfaces (`rgba(17, 24, 39, 0.92)`) are utilized.

---

## 9. Animation & Motion Guidelines

1. **Page Transitions**: Smooth opacity fade with a subtle $6\text{px}$ vertical translate ($160\text{ms}$, cubic-bezier(0.16, 1, 0.3, 1)).
2. **Streaming Coach Dialogue**: Subtle fade-in of text tokens without layout jumps.
3. **Multimeter Needle / Digital Readout**: Clean value interpolation over $200\text{ms}$.
4. **LED Glow Simulation**: Radial gradient intensity dynamically calculated from simulated current ($I_{\text{LED}}$).
5. **Accessibility**: Full adherence to `prefers-reduced-motion: reduce` (all spring animations collapse to simple instantaneous state changes).

---

## 10. Implementation Plan & Migration Strategy

We execute Phase 6.5 in deliberate, non-destructive stages:
1. **Stage 1 — Core Design System & Navigation**:
   - Create `OneBuk/frontend/src/components/workstation/WorkstationNavbar.jsx` (unified desktop & Pi bottom bar).
   - Establish token variables in `index.css`.
2. **Stage 2 — Production Workstation Home (`WorkstationHome.jsx`)**:
   - Hero continuation card connected to real `/api/v1/tasks/{id}/current`.
   - "Today's Next Step" queue connected to `/api/v1/suggestions/{student_id}`.
   - Evolving knowledge horizon connected to `/api/v1/brain/{student_id}`.
3. **Stage 3 — Focused Learning Experience (`WorkstationLearn.jsx`)**:
   - Cleaner concept briefing + Socratic Coach layout.
   - Expandable verified NCERT citations (`CurricularCitationCard.jsx`).
4. **Stage 4 — Tactile 5-Step Circuit Lab (`WorkstationLab.jsx`)**:
   - Refactor `CircuitLabEngine.jsx` to natively present the 5-step investigative flow (Hypothesis $\rightarrow$ Build $\rightarrow$ Measure $\rightarrow$ Reflect).
5. **Stage 5 — Cognitive Twin & Learning Constellation (`WorkstationProgress.jsx`)**:
   - Multi-view progress interface displaying the 5 dimensions of understanding, mastery rings, and concept horizon.
6. **Stage 6 — Verification & Benchmark**:
   - Capture comparison screenshots (Before vs After).
   - Verify Vite production build and run full test suite.
   - Author Phase 6.5 milestone report (`REP-20260918-03`).
