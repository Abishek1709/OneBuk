# OneBuk / IAECLS — Offline Adaptive Learning OS

OneBuk is an offline-first adaptive educational operating system designed to run locally on **Raspberry Pi 4** and desktop environments using a **FastAPI** backend, **SQLite**, **Ollama (`gemma3:1b`)**, and a **React + Vite** frontend.

## Core Architecture

```text
OneBuk/
├── backend/
│   ├── main.py                      # Unified FastAPI Cognitive API Gateway (port 8000)
│   └── core/
│       ├── governor.py              # Central pedagogical & conversation orchestrator
│       ├── student_brain.py         # Bayesian Knowledge Tracing (BKT) state machine
│       ├── evidence_engine.py       # Universal learning evidence ingestion
│       ├── knowledge_graph.py       # Prerequisite DAG & concept unlocking
│       ├── village_council.py       # 12 operational Council Agents & village_tasks lifecycle
│       ├── agent_village.py         # In-process event bus, telemetry & 15ms cycle benchmark
│       ├── village_production_engine.py  # Background activity generator (max 1 worker for Pi 4)
│       ├── capability_registry.py   # Routing across 23 learning modules + Core Learn
│       └── active_context.py        # Scoped book/topic/concept context lifecycle
├── OneBuk/
│   ├── backend/
│   │   ├── config.py                # Pydantic V2 settings
│   │   └── features/f01..f23/       # Dedicated routers for the 23 learning modules
│   └── frontend/
│       └── src/
│           ├── App.jsx              # Lazy-loaded React Router for all OS views & 23 modules
│           ├── pages/
│           │   ├── VillageHubPage.jsx        # Agent Village OS (Daylight Paper UI)
│           │   ├── BrainMapPage.jsx          # Native Digital Brain SVG graph + Agent Chat
│           │   └── LessonEnvironmentPage.jsx # Streamlined Learn OS (Coach / Lab / Practice)
│           └── features/            # Simulation lab, desktop companion (Bramble), and 23 apps
├── DATABASE/onebuk.db               # Local SQLite database (gitignored)
├── docs/                            # Forensic baselines, architecture & test reports
└── tests/                           # Pytest unit, integration & E2E suites
```

## Key OS Surfaces

| Route | Purpose |
|---|---|
| `/` | Workstation Home & textbook library |
| `/learn` | Learn OS — `Coach` (Socratic tutor), `Lab` (interactive simulation), `Practice` |
| `/brain` | Digital Brain — native prerequisite/mastery graph + Brain Agent Chat (`POST /api/brain/chat`) |
| `/village` | Agent Village Command Centre — 12 Council Agents, Function Runner (`POST /api/village/council/invoke`), Activity Factory, Event Bus, and Village Map |

## Quickstart

### 1. Backend (FastAPI)
```powershell
pip install -r requirements.txt
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```
API docs: `http://127.0.0.1:8000/docs`

### 2. Frontend (React + Vite)
```powershell
cd OneBuk/frontend
npm install
npm run dev -- --host 127.0.0.1
```
UI: `http://127.0.0.1:5173`

### 3. Production Build
```powershell
cd OneBuk/frontend
npm run build
```
Built assets are served automatically by FastAPI from `OneBuk/frontend/dist`.

### 4. Local LLM (Optional)
OneBuk binds to **Ollama** with `gemma3:1b` at `http://127.0.0.1:11434`. Core deterministic flows (BKT, Brain Map, Village Council, circuit solver) work without an LLM.

### 5. Run Core Tests
```powershell
python -m pytest tests/test_conversational_governor.py tests/test_agent_village.py tests/test_intent_understanding_engine.py tests/test_chat_village_integration.py -q
```

## Notes
- Physical **Raspberry Pi 4** validation is tracked separately from desktop Windows verification.
- Legacy Flask prototype remains in `app.py`.
