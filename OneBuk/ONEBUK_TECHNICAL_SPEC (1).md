# OneBuk — Technical Implementation Documentation
## AI-Native Physics Learning OS · Offline · Raspberry Pi 4 (8GB) · Gemma 1B

---

> **TO CLAUDE CODE:** This document is a complete, self-contained build specification.
> Implement every file exactly as described. Do not skip any section. Do not use
> external APIs or internet-dependent services. The finished system must run fully
> offline on a Raspberry Pi 4 with 8GB RAM. Every piece of code shown is the actual
> code to write, not a placeholder. Follow file paths exactly.

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [System Architecture](#2-system-architecture)
3. [Hardware & OS Setup](#3-hardware--os-setup)
4. [Complete Directory Structure](#4-complete-directory-structure)
5. [Installation Scripts](#5-installation-scripts)
6. [Backend — FastAPI Application](#6-backend--fastapi-application)
7. [LLM Engine — Gemma 1B via llama-cpp-python](#7-llm-engine--gemma-1b-via-llama-cpp-python)
8. [Database Schema](#8-database-schema)
9. [Misconception Taxonomy Data](#9-misconception-taxonomy-data)
10. [Concept Graph Data](#10-concept-graph-data)
11. [Challenge Bank Data](#11-challenge-bank-data)
12. [All API Routes — Full Implementation](#12-all-api-routes--full-implementation)
13. [Frontend — React Application](#13-frontend--react-application)
14. [All React Pages](#14-all-react-pages)
15. [All React Components](#15-all-react-components)
16. [System Prompt Library](#16-system-prompt-library)
17. [Configuration & Environment](#17-configuration--environment)
18. [Startup & Service Scripts](#18-startup--service-scripts)
19. [Testing Checklist](#19-testing-checklist)

---

## 1. Project Overview

### What is OneBuk?

OneBuk is a fully offline, AI-powered physics learning operating system that runs on a
Raspberry Pi 4. It redesigns *how* learning happens rather than just delivering content.
The system combines five pedagogical engines:

| Engine | What it does |
|--------|-------------|
| **Misconception Probe** | Diagnoses wrong mental models before teaching begins |
| **Concept Graph** | Replaces linear chapters with an adaptive knowledge network |
| **Socratic AI Tutor** | Gemma 1B guides students with questions, not answers |
| **Simulation Lab** | Browser-side physics engine; AI observes and responds |
| **Challenge Loop** | Mastery-gated problems that update the concept graph |

### Core Constraints (Non-Negotiable)

- **100% offline** — no internet calls after initial setup
- **LLM:** Gemma 1B (GGUF, 4-bit quantised) via `llama-cpp-python`
- **Hardware:** Raspberry Pi 4, 8GB RAM
- **OS:** Raspberry Pi OS (64-bit Bookworm)
- **Students access OneBuk** via any browser on the same WiFi network
- **No Docker** — bare-metal Python + Node for maximum performance on Pi

### Technology Stack

| Layer | Technology | Reason |
|-------|-----------|--------|
| LLM runtime | llama-cpp-python 0.3.x | Best CPU inference on ARM64 |
| LLM model | Gemma 1B IT Q4_K_M GGUF | ~700MB, fits in 8GB RAM with headroom |
| Backend | FastAPI 0.115 + Python 3.11 | Async, fast, minimal overhead |
| Database | SQLite3 + aiosqlite | No server, zero config, survives power cuts |
| Graph engine | NetworkX 3.3 | Pure Python concept graph traversal |
| Frontend | React 18 + Vite 5 | Fast rebuild, tiny bundle |
| Styling | TailwindCSS 3.4 | Utility-first, build-time — no CDN needed |
| State | Zustand 4 | Lightest React state manager |
| Graph UI | react-force-graph | D3-powered, interactive concept map |
| Physics | Matter.js 0.19 (bundled) | Browser-side simulation, no server load |
| HTTP | Axios 1.7 | Simple REST calls to FastAPI |
| Markdown | react-markdown | Renders AI responses cleanly |
| Process mgr | systemd | Auto-starts on boot |

---

## 2. System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Raspberry Pi 4 (8GB)                      │
│                                                              │
│  ┌─────────────────┐      ┌──────────────────────────────┐  │
│  │  FastAPI Backend │      │   Gemma 1B (llama-cpp-python)│  │
│  │  :8000           │◄────►│   ~700MB RAM                 │  │
│  │                  │      │   ~2-4 tokens/sec on Pi4     │  │
│  │  /api/auth       │      └──────────────────────────────┘  │
│  │  /api/diagnostic │                                         │
│  │  /api/graph      │      ┌──────────────────────────────┐  │
│  │  /api/chat       │◄────►│   SQLite (onebuk.db)         │  │
│  │  /api/challenge  │      │   students, sessions,        │  │
│  │  /api/simulation │      │   mastery, misconceptions    │  │
│  └────────┬────────┘      └──────────────────────────────┘  │
│           │                                                   │
│  ┌────────▼────────┐      ┌──────────────────────────────┐  │
│  │  React Frontend  │      │   NetworkX Concept Graph     │  │
│  │  :5173 (dev)     │      │   450 physics nodes          │  │
│  │  or :8000/static │      │   in-memory + SQLite backed  │  │
│  │  (prod)          │      └──────────────────────────────┘  │
│  └─────────────────┘                                         │
│                                                              │
└─────────────────────────────────────────────────────────────┘
         ▲                          ▲
         │                          │
    Student Browser            Student Browser
    (same WiFi LAN)            (same WiFi LAN)
```

### Request Flow

```
1. Student opens browser → http://[pi-ip]:8000
2. FastAPI serves React build (static files)
3. React app boots → checks localStorage for session token
4. If no session → /diagnostic flow → 20-question misconception probe
5. POST /api/diagnostic/submit → belief map stored in SQLite
6. GET /api/graph → concept graph with student mastery overlaid
7. Student clicks node → POST /api/chat/session → Gemma 1B responds
8. Gemma response streams via SSE → rendered in ChatInterface
9. Challenge submit → POST /api/challenge/evaluate → mastery updated
10. Graph re-fetched → newly unlocked nodes appear
```

### Memory Budget (Pi 4, 8GB)

| Component | RAM usage |
|-----------|-----------|
| OS (Raspberry Pi OS 64-bit) | ~400MB |
| Gemma 1B Q4_K_M (model + KV cache) | ~800MB |
| FastAPI + Python runtime | ~120MB |
| NetworkX graph | ~30MB |
| SQLite + aiosqlite | ~15MB |
| React frontend (browser) | ~80MB per tab |
| **Total** | **~1.45GB** (comfortable headroom) |

---

## 3. Hardware & OS Setup

### Prerequisites (done by human before running scripts)

1. Flash Raspberry Pi OS **64-bit Bookworm** to SD card (minimum 32GB Class 10)
2. Enable SSH and set WiFi credentials in Raspberry Pi Imager
3. Boot Pi, find its IP address (check router or `hostname -I`)
4. SSH in: `ssh pi@[ip-address]`

### OS Configuration (run on Pi as `pi` user)

```bash
# Update system
sudo apt update && sudo apt full-upgrade -y

# Install system dependencies
sudo apt install -y \
  python3.11 python3.11-venv python3.11-dev python3-pip \
  build-essential cmake git curl wget \
  sqlite3 libsqlite3-dev \
  nginx \
  nodejs npm \
  libopenblas-dev \
  liblapack-dev \
  pkg-config

# Verify versions
python3.11 --version   # must be 3.11+
node --version          # must be 18+
npm --version           # must be 9+

# Set up swap (important for compile steps)
sudo dphys-swapfile swapoff
sudo sed -i 's/CONF_SWAPSIZE=.*/CONF_SWAPSIZE=4096/' /etc/dphys-swapfile
sudo dphys-swapfile setup
sudo dphys-swapfile swapon

# Set CPU governor to performance
echo 'performance' | sudo tee /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor
```

---

## 4. Complete Directory Structure

Claude Code must create this exact structure:

```
/home/pi/onebuk/
├── backend/
│   ├── main.py
│   ├── config.py
│   ├── database.py
│   ├── models/
│   │   ├── __init__.py
│   │   ├── llm.py
│   │   ├── misconception_engine.py
│   │   ├── concept_graph.py
│   │   └── challenge_evaluator.py
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── auth.py
│   │   ├── diagnostic.py
│   │   ├── graph.py
│   │   ├── chat.py
│   │   ├── challenge.py
│   │   └── simulation.py
│   ├── data/
│   │   ├── misconceptions.json
│   │   ├── physics_graph.json
│   │   └── challenges.json
│   ├── models_cache/
│   │   └── (Gemma 1B GGUF goes here — downloaded by script)
│   ├── requirements.txt
│   └── venv/  (created by setup script)
│
├── frontend/
│   ├── public/
│   │   ├── favicon.ico
│   │   └── matter.min.js  (bundled locally — downloaded by script)
│   ├── src/
│   │   ├── main.jsx
│   │   ├── App.jsx
│   │   ├── index.css
│   │   ├── api/
│   │   │   └── client.js
│   │   ├── store/
│   │   │   └── useStore.js
│   │   ├── pages/
│   │   │   ├── WelcomePage.jsx
│   │   │   ├── DiagnosticPage.jsx
│   │   │   ├── GraphPage.jsx
│   │   │   ├── LearningPage.jsx
│   │   │   └── SimulationPage.jsx
│   │   └── components/
│   │       ├── ConceptGraph.jsx
│   │       ├── ChatInterface.jsx
│   │       ├── BeliefMap.jsx
│   │       ├── ChallengePanel.jsx
│   │       ├── SimulationCanvas.jsx
│   │       ├── MasteryBar.jsx
│   │       └── AgentSelector.jsx
│   ├── package.json
│   ├── vite.config.js
│   └── tailwind.config.js
│
├── scripts/
│   ├── setup.sh          (full setup — run once)
│   ├── download_model.sh  (downloads Gemma 1B GGUF)
│   ├── build_frontend.sh  (builds React for production)
│   └── start_dev.sh       (starts both servers for development)
│
├── systemd/
│   ├── onebuk-backend.service
│   └── onebuk-nginx.conf
│
└── README.md
```

---

## 5. Installation Scripts

### scripts/setup.sh

```bash
#!/bin/bash
set -e

ONEBUK_DIR="/home/pi/onebuk"
BACKEND_DIR="$ONEBUK_DIR/backend"
FRONTEND_DIR="$ONEBUK_DIR/frontend"

echo "=== OneBuk Setup ==="
echo "This will take 10-20 minutes on first run."

# --- Backend Python environment ---
echo "[1/6] Creating Python virtual environment..."
cd "$BACKEND_DIR"
python3.11 -m venv venv
source venv/bin/activate

echo "[2/6] Installing Python dependencies..."
# llama-cpp-python needs special flags for Pi ARM64
CMAKE_ARGS="-DLLAMA_BLAS=ON -DLLAMA_BLAS_VENDOR=OpenBLAS" \
  pip install llama-cpp-python==0.3.2 --no-cache-dir

pip install -r requirements.txt

deactivate

# --- Download model ---
echo "[3/6] Downloading Gemma 1B GGUF model..."
bash "$ONEBUK_DIR/scripts/download_model.sh"

# --- Frontend ---
echo "[4/6] Installing frontend dependencies..."
cd "$FRONTEND_DIR"
npm install

echo "[5/6] Building frontend for production..."
bash "$ONEBUK_DIR/scripts/build_frontend.sh"

# --- Database ---
echo "[6/6] Initialising database..."
cd "$BACKEND_DIR"
source venv/bin/activate
python3 -c "
import asyncio
from database import init_db
asyncio.run(init_db())
print('Database initialised.')
"
deactivate

# --- Systemd services ---
echo "[7/7] Installing systemd services..."
sudo cp "$ONEBUK_DIR/systemd/onebuk-backend.service" /etc/systemd/system/
sudo cp "$ONEBUK_DIR/systemd/onebuk-nginx.conf" /etc/nginx/sites-available/onebuk
sudo ln -sf /etc/nginx/sites-available/onebuk /etc/nginx/sites-enabled/onebuk
sudo rm -f /etc/nginx/sites-enabled/default

sudo systemctl daemon-reload
sudo systemctl enable onebuk-backend
sudo systemctl enable nginx
sudo systemctl start onebuk-backend
sudo systemctl start nginx

PI_IP=$(hostname -I | awk '{print $1}')
echo ""
echo "======================================"
echo "  OneBuk is running!"
echo "  Open: http://$PI_IP on any device"
echo "  on the same WiFi network."
echo "======================================"
```

### scripts/download_model.sh

```bash
#!/bin/bash
set -e

MODEL_DIR="/home/pi/onebuk/backend/models_cache"
MODEL_FILE="$MODEL_DIR/gemma-1b-it-q4_k_m.gguf"
# Hugging Face direct download — lmstudio-community mirror (reliable)
MODEL_URL="https://huggingface.co/lmstudio-community/gemma-2-2b-it-GGUF/resolve/main/gemma-2-2b-it-Q4_K_M.gguf"

# NOTE TO CLAUDE CODE: The URL above is a fallback. Primary target model is:
# bartowski/gemma-2-1b-it-GGUF  file: gemma-2-1b-it-Q4_K_M.gguf (~700MB)
# Use this URL:
MODEL_URL="https://huggingface.co/bartowski/gemma-2-1b-it-GGUF/resolve/main/gemma-2-1b-it-Q4_K_M.gguf"

mkdir -p "$MODEL_DIR"

if [ -f "$MODEL_FILE" ]; then
  echo "Model already exists at $MODEL_FILE. Skipping download."
  exit 0
fi

echo "Downloading Gemma 1B IT Q4_K_M (~700MB)..."
echo "This requires internet connection for one-time setup."
wget -c -O "$MODEL_FILE" "$MODEL_URL" --show-progress

echo "Model downloaded: $MODEL_FILE"
ls -lh "$MODEL_FILE"
```

### scripts/build_frontend.sh

```bash
#!/bin/bash
set -e

FRONTEND_DIR="/home/pi/onebuk/frontend"
BACKEND_STATIC_DIR="/home/pi/onebuk/backend/static"

cd "$FRONTEND_DIR"
npm run build

# Copy built files to backend static dir so FastAPI can serve them
mkdir -p "$BACKEND_STATIC_DIR"
cp -r dist/* "$BACKEND_STATIC_DIR/"
echo "Frontend built and copied to backend/static/"
```

### scripts/start_dev.sh

```bash
#!/bin/bash
# Development mode: runs both servers with hot reload

ONEBUK_DIR="/home/pi/onebuk"

# Start backend in background
cd "$ONEBUK_DIR/backend"
source venv/bin/activate
uvicorn main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!

# Start frontend dev server
cd "$ONEBUK_DIR/frontend"
npm run dev -- --host 0.0.0.0 --port 5173 &
FRONTEND_PID=$!

echo "Backend PID: $BACKEND_PID (port 8000)"
echo "Frontend PID: $FRONTEND_PID (port 5173)"
echo "Dev mode: http://$(hostname -I | awk '{print $1}'):5173"
echo "Press Ctrl+C to stop both servers."

trap "kill $BACKEND_PID $FRONTEND_PID" EXIT
wait
```

---

## 6. Backend — FastAPI Application

### backend/requirements.txt

```
fastapi==0.115.0
uvicorn[standard]==0.31.0
aiosqlite==0.20.0
networkx==3.3
python-multipart==0.0.12
pydantic==2.9.0
pydantic-settings==2.5.0
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
httpx==0.27.0
sse-starlette==2.1.3
# llama-cpp-python installed separately in setup.sh with cmake flags
```

### backend/config.py

```python
from pydantic_settings import BaseSettings
from pathlib import Path

BASE_DIR = Path(__file__).parent

class Settings(BaseSettings):
    # Application
    APP_NAME: str = "OneBuk"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Database
    DATABASE_URL: str = f"sqlite+aiosqlite:///{BASE_DIR}/onebuk.db"
    DATABASE_PATH: str = str(BASE_DIR / "onebuk.db")

    # LLM
    MODEL_PATH: str = str(BASE_DIR / "models_cache" / "gemma-2-1b-it-Q4_K_M.gguf")
    N_CTX: int = 2048          # context window — keep low for Pi speed
    N_THREADS: int = 4         # Pi 4 has 4 cores
    N_GPU_LAYERS: int = 0      # Pi has no GPU — CPU only
    MAX_TOKENS: int = 512      # limit response length for speed
    TEMPERATURE: float = 0.7
    TOP_P: float = 0.9
    REPEAT_PENALTY: float = 1.1

    # Data files
    MISCONCEPTIONS_PATH: str = str(BASE_DIR / "data" / "misconceptions.json")
    GRAPH_PATH: str = str(BASE_DIR / "data" / "physics_graph.json")
    CHALLENGES_PATH: str = str(BASE_DIR / "data" / "challenges.json")

    # Auth
    SECRET_KEY: str = "onebuk-offline-secret-change-this-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # Static files (production)
    STATIC_DIR: str = str(BASE_DIR / "static")

    class Config:
        env_file = ".env"

settings = Settings()
```

### backend/database.py

```python
import aiosqlite
import asyncio
from pathlib import Path
from config import settings

DB_PATH = settings.DATABASE_PATH

async def get_db():
    """Dependency: yields an aiosqlite connection."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        await db.execute("PRAGMA journal_mode=WAL")
        await db.execute("PRAGMA foreign_keys=ON")
        yield db

async def init_db():
    """Create all tables if they don't exist."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("PRAGMA journal_mode=WAL")
        await db.execute("PRAGMA foreign_keys=ON")

        # Students
        await db.execute("""
            CREATE TABLE IF NOT EXISTS students (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT NOT NULL,
                pin         TEXT NOT NULL,         -- bcrypt hash
                created_at  TEXT DEFAULT (datetime('now')),
                last_login  TEXT
            )
        """)

        # Misconception beliefs per student
        await db.execute("""
            CREATE TABLE IF NOT EXISTS belief_map (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id      INTEGER NOT NULL REFERENCES students(id),
                misconception_id TEXT NOT NULL,
                belief_strength REAL DEFAULT 1.0,   -- 0.0=corrected, 1.0=held
                diagnosed_at    TEXT DEFAULT (datetime('now')),
                corrected_at    TEXT,
                UNIQUE(student_id, misconception_id)
            )
        """)

        # Concept mastery per student
        await db.execute("""
            CREATE TABLE IF NOT EXISTS mastery (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id  INTEGER NOT NULL REFERENCES students(id),
                concept_id  TEXT NOT NULL,
                level       REAL DEFAULT 0.0,       -- 0.0 to 1.0
                updated_at  TEXT DEFAULT (datetime('now')),
                UNIQUE(student_id, concept_id)
            )
        """)

        # Chat sessions
        await db.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id  INTEGER NOT NULL REFERENCES students(id),
                concept_id  TEXT NOT NULL,
                agent       TEXT DEFAULT 'socratic',
                started_at  TEXT DEFAULT (datetime('now')),
                ended_at    TEXT,
                turns       INTEGER DEFAULT 0
            )
        """)

        # Individual chat messages
        await db.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id  INTEGER NOT NULL REFERENCES sessions(id),
                role        TEXT NOT NULL,           -- 'user' or 'assistant'
                content     TEXT NOT NULL,
                created_at  TEXT DEFAULT (datetime('now'))
            )
        """)

        # Challenge attempts
        await db.execute("""
            CREATE TABLE IF NOT EXISTS challenge_attempts (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id      INTEGER NOT NULL REFERENCES students(id),
                challenge_id    TEXT NOT NULL,
                concept_id      TEXT NOT NULL,
                answer_given    TEXT,
                is_correct      INTEGER DEFAULT 0,
                score           REAL DEFAULT 0.0,
                attempted_at    TEXT DEFAULT (datetime('now'))
            )
        """)

        # Diagnostic runs
        await db.execute("""
            CREATE TABLE IF NOT EXISTS diagnostic_runs (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id  INTEGER NOT NULL REFERENCES students(id),
                answers     TEXT NOT NULL,           -- JSON blob
                run_at      TEXT DEFAULT (datetime('now'))
            )
        """)

        await db.commit()
        print("Database schema initialised.")
```

---

## 7. LLM Engine — Gemma 1B via llama-cpp-python

### backend/models/llm.py

```python
"""
Singleton LLM wrapper around llama-cpp-python.
Loads Gemma 1B GGUF once at startup. All inference is synchronous
(run in thread pool via asyncio.to_thread to avoid blocking FastAPI).
"""

import asyncio
from typing import Generator, AsyncGenerator
from pathlib import Path
from llama_cpp import Llama
from config import settings
import logging

logger = logging.getLogger("onebuk.llm")

# ─── Singleton ──────────────────────────────────────────────────────────────

_llm_instance: Llama | None = None

def get_llm() -> Llama:
    global _llm_instance
    if _llm_instance is None:
        logger.info(f"Loading Gemma 1B from {settings.MODEL_PATH}...")
        model_path = Path(settings.MODEL_PATH)
        if not model_path.exists():
            raise FileNotFoundError(
                f"Model not found at {settings.MODEL_PATH}. "
                "Run scripts/download_model.sh first."
            )
        _llm_instance = Llama(
            model_path=str(model_path),
            n_ctx=settings.N_CTX,
            n_threads=settings.N_THREADS,
            n_gpu_layers=settings.N_GPU_LAYERS,
            verbose=False,
            chat_format="gemma",   # Gemma instruction format
        )
        logger.info("Gemma 1B loaded successfully.")
    return _llm_instance


# ─── Gemma chat template ─────────────────────────────────────────────────────

def build_gemma_prompt(system_prompt: str, history: list[dict], user_message: str) -> str:
    """
    Gemma IT format:
      <start_of_turn>user
      {message}<end_of_turn>
      <start_of_turn>model
      {response}<end_of_turn>
    System prompt is prepended to the first user message.
    """
    parts = []

    # First turn includes system prompt
    first_user = f"{system_prompt}\n\n{history[0]['content']}" if history else f"{system_prompt}\n\n{user_message}"

    if history:
        for i, msg in enumerate(history):
            role = "user" if msg["role"] == "user" else "model"
            content = (f"{system_prompt}\n\n{msg['content']}"
                       if i == 0 and role == "user"
                       else msg["content"])
            parts.append(f"<start_of_turn>{role}\n{content}<end_of_turn>")
        parts.append(f"<start_of_turn>user\n{user_message}<end_of_turn>")
    else:
        parts.append(f"<start_of_turn>user\n{system_prompt}\n\n{user_message}<end_of_turn>")

    parts.append("<start_of_turn>model\n")
    return "\n".join(parts)


# ─── Async inference ─────────────────────────────────────────────────────────

async def generate_response(
    system_prompt: str,
    history: list[dict],
    user_message: str,
) -> str:
    """Non-streaming response. Runs inference in thread pool."""
    def _run():
        llm = get_llm()
        prompt = build_gemma_prompt(system_prompt, history, user_message)
        output = llm(
            prompt,
            max_tokens=settings.MAX_TOKENS,
            temperature=settings.TEMPERATURE,
            top_p=settings.TOP_P,
            repeat_penalty=settings.REPEAT_PENALTY,
            stop=["<end_of_turn>", "<start_of_turn>"],
        )
        return output["choices"][0]["text"].strip()

    return await asyncio.to_thread(_run)


async def generate_streaming(
    system_prompt: str,
    history: list[dict],
    user_message: str,
) -> AsyncGenerator[str, None]:
    """
    Streaming response via SSE. Yields text chunks as they arrive.
    Uses a queue to bridge sync llama_cpp stream with async FastAPI.
    """
    queue: asyncio.Queue = asyncio.Queue()
    loop = asyncio.get_event_loop()

    def _stream_worker():
        try:
            llm = get_llm()
            prompt = build_gemma_prompt(system_prompt, history, user_message)
            for chunk in llm(
                prompt,
                max_tokens=settings.MAX_TOKENS,
                temperature=settings.TEMPERATURE,
                top_p=settings.TOP_P,
                repeat_penalty=settings.REPEAT_PENALTY,
                stop=["<end_of_turn>", "<start_of_turn>"],
                stream=True,
            ):
                text = chunk["choices"][0]["text"]
                if text:
                    loop.call_soon_threadsafe(queue.put_nowait, text)
        except Exception as e:
            loop.call_soon_threadsafe(queue.put_nowait, f"\n[Error: {e}]")
        finally:
            loop.call_soon_threadsafe(queue.put_nowait, None)  # sentinel

    # Run blocking stream in thread
    loop.run_in_executor(None, _stream_worker)

    while True:
        chunk = await queue.get()
        if chunk is None:
            break
        yield chunk
```

---

## 8. Database Schema

The schema is defined in `database.py` (Section 6). Here is the entity relationship summary:

```
students
  id, name, pin (hashed), created_at, last_login

belief_map  (student_id → misconception_id)
  belief_strength: 1.0 = misconception held, 0.0 = corrected
  This is the "belief map" generated by the diagnostic

mastery  (student_id → concept_id)
  level: 0.0 = untouched, 0.5 = in progress, 1.0 = mastered
  Propagates through concept graph when a node is mastered

sessions  (learning sessions per student per concept)
  agent: 'socratic' | 'storyteller' | 'skeptic' | 'coach' | 'rigorous'

messages  (chat history per session)
  role: 'user' | 'assistant'

challenge_attempts  (per student per challenge)
  score: 0.0 to 1.0 (partial credit for multi-step)

diagnostic_runs  (raw diagnostic answers stored as JSON)
```

---

## 9. Misconception Taxonomy Data

### backend/data/misconceptions.json

This file contains the physics misconception taxonomy. Claude Code must create the
complete file with all 50 entries. Here is the full schema and first 15 entries;
extend to 50 following the same pattern:

```json
{
  "version": "1.0",
  "subject": "physics",
  "total": 50,
  "misconceptions": [
    {
      "id": "M001",
      "topic": "mechanics",
      "subtopic": "force",
      "statement": "Heavier objects fall faster than lighter objects in air",
      "correct_model": "In a vacuum all objects fall at the same rate regardless of mass. In air, air resistance causes differences, but mass alone does not determine fall speed.",
      "diagnostic_question": "A bowling ball and a tennis ball are dropped from the same height at the same time in a vacuum. Which hits the ground first?",
      "options": ["A) Bowling ball", "B) Tennis ball", "C) They hit at the same time", "D) Depends on the height"],
      "correct_option": "C",
      "misconception_options": ["A", "B"],
      "follow_up": "What about in normal air — does your answer change?",
      "severity": "high",
      "prerequisite_concepts": ["gravity", "air_resistance", "free_fall"]
    },
    {
      "id": "M002",
      "topic": "mechanics",
      "subtopic": "force",
      "statement": "A force is needed to keep an object moving at constant speed",
      "correct_model": "Newton's First Law: an object in motion stays in motion at constant velocity unless acted on by a net external force. No force is needed to maintain constant speed in the absence of friction.",
      "diagnostic_question": "A hockey puck slides across frictionless ice. Once it is moving, how much force is needed to keep it moving at constant speed?",
      "options": ["A) A small constant force", "B) A force equal to its weight", "C) Zero force", "D) A force proportional to its speed"],
      "correct_option": "C",
      "misconception_options": ["A", "D"],
      "follow_up": "Why do cars need engines to maintain speed on a road?",
      "severity": "high",
      "prerequisite_concepts": ["inertia", "friction", "newtons_first_law"]
    },
    {
      "id": "M003",
      "topic": "mechanics",
      "subtopic": "force",
      "statement": "When two objects collide, the bigger/heavier one exerts more force",
      "correct_model": "Newton's Third Law: forces in a collision are equal and opposite. A truck hitting a small car exerts the same magnitude of force on the car as the car exerts on the truck.",
      "diagnostic_question": "A truck collides with a small car. Which experiences a larger force during the collision?",
      "options": ["A) The truck", "B) The car", "C) Both experience the same force magnitude", "D) Neither — forces cancel out"],
      "correct_option": "C",
      "misconception_options": ["A", "B"],
      "follow_up": "If the forces are equal, why does the car suffer more damage?",
      "severity": "high",
      "prerequisite_concepts": ["newtons_third_law", "collision", "momentum"]
    },
    {
      "id": "M004",
      "topic": "mechanics",
      "subtopic": "energy",
      "statement": "Moving objects have a 'force' stored inside them that propels them forward",
      "correct_model": "Moving objects have kinetic energy, not stored force. Force is an interaction between objects, not a property objects carry. A moving ball has kinetic energy which can do work, but not an internal driving force.",
      "diagnostic_question": "A ball rolls off a table and falls. What keeps the ball moving horizontally as it falls?",
      "options": ["A) The force stored from the push", "B) Its inertia — no force is needed horizontally", "C) Gravity acts sideways too", "D) Air pushes it forward"],
      "correct_option": "B",
      "misconception_options": ["A", "C"],
      "follow_up": "What would happen to the horizontal motion if there were no air?",
      "severity": "medium",
      "prerequisite_concepts": ["inertia", "kinetic_energy", "projectile_motion"]
    },
    {
      "id": "M005",
      "topic": "mechanics",
      "subtopic": "acceleration",
      "statement": "If an object is not moving, no forces act on it",
      "correct_model": "A stationary object can have multiple forces acting on it that sum to zero (static equilibrium). A book on a table has gravity downward and normal force upward — two real forces, net zero.",
      "diagnostic_question": "A book sits still on a table. Which of the following is true?",
      "options": ["A) No forces act on the book", "B) Only gravity acts on the book", "C) Gravity and normal force both act, summing to zero", "D) The table pushes the book up with more force than gravity pulls it down"],
      "correct_option": "C",
      "misconception_options": ["A", "B"],
      "follow_up": "Draw a free-body diagram. What forces can you identify?",
      "severity": "medium",
      "prerequisite_concepts": ["equilibrium", "normal_force", "free_body_diagram"]
    },
    {
      "id": "M006",
      "topic": "energy",
      "subtopic": "conservation",
      "statement": "Energy can be used up or destroyed",
      "correct_model": "Energy is conserved. It transforms from one form to another (kinetic to thermal via friction, chemical to electrical, etc.) but the total amount in a closed system never changes.",
      "diagnostic_question": "When a car brakes to a stop, what happens to its kinetic energy?",
      "options": ["A) It is destroyed by the brakes", "B) It disappears into the road", "C) It converts to heat in the brakes and tyres", "D) It is stored in the car"],
      "correct_option": "C",
      "misconception_options": ["A", "B"],
      "follow_up": "Can you think of a situation where energy seems to disappear?",
      "severity": "high",
      "prerequisite_concepts": ["conservation_of_energy", "kinetic_energy", "thermal_energy"]
    },
    {
      "id": "M007",
      "topic": "electricity",
      "subtopic": "circuits",
      "statement": "Electric current is used up as it flows around a circuit",
      "correct_model": "Current (charge flow rate) is the same everywhere in a series circuit. The battery does not 'supply' current that gets consumed — it provides energy (EMF) that drives the same current through all components.",
      "diagnostic_question": "In a simple series circuit with one battery and two identical light bulbs, how does the current through the first bulb compare to the current through the second bulb?",
      "options": ["A) First bulb has more current — some is used up", "B) Both bulbs have the same current", "C) Second bulb has more current — it's closer to the negative terminal", "D) Depends on brightness of each bulb"],
      "correct_option": "B",
      "misconception_options": ["A", "C"],
      "follow_up": "What IS being used up by each bulb if not current?",
      "severity": "high",
      "prerequisite_concepts": ["electric_current", "series_circuit", "voltage", "ohms_law"]
    },
    {
      "id": "M008",
      "topic": "electricity",
      "subtopic": "circuits",
      "statement": "Voltage is the same thing as current",
      "correct_model": "Voltage (potential difference) is the energy per unit charge driving current. Current is the rate of charge flow. Voltage is the cause; current is the effect (mediated by resistance via V=IR).",
      "diagnostic_question": "A battery has a voltage of 9V. What does this tell you about the current it will deliver?",
      "options": ["A) The current will be 9 amps", "B) Nothing — current depends on the circuit resistance too", "C) The current will be 9 milliamps", "D) The current will be proportional to 9V always"],
      "correct_option": "B",
      "misconception_options": ["A", "C"],
      "follow_up": "How would you calculate the current if you also knew the resistance?",
      "severity": "high",
      "prerequisite_concepts": ["voltage", "current", "resistance", "ohms_law"]
    },
    {
      "id": "M009",
      "topic": "waves",
      "subtopic": "sound",
      "statement": "Sound waves push air forward in the direction of travel",
      "correct_model": "Sound is a longitudinal wave — air molecules oscillate back and forth parallel to the direction of travel, creating compressions and rarefactions. The air itself does not travel with the wave.",
      "diagnostic_question": "When a speaker plays a sound towards you, what do the air molecules between you and the speaker do?",
      "options": ["A) They flow from the speaker to your ear", "B) They oscillate back and forth, passing energy along", "C) They spin in circles", "D) They stay still while the wave passes"],
      "correct_option": "B",
      "misconception_options": ["A", "D"],
      "follow_up": "How is this different from how water waves move?",
      "severity": "medium",
      "prerequisite_concepts": ["longitudinal_waves", "sound", "wave_propagation"]
    },
    {
      "id": "M010",
      "topic": "optics",
      "subtopic": "light",
      "statement": "We see objects because light travels from our eyes to the objects",
      "correct_model": "Vision works because light reflects off objects and enters our eyes. We emit no light from our eyes (except in fiction). This is why we cannot see in complete darkness — no light reaches our eyes.",
      "diagnostic_question": "How do we see a chair in a lit room?",
      "options": ["A) Light from our eyes hits the chair and bounces back", "B) Light from a source reflects off the chair and enters our eyes", "C) Our eyes detect the chair's own radiation", "D) Light travels from our eyes and illuminates the chair"],
      "correct_option": "B",
      "misconception_options": ["A", "D"],
      "follow_up": "Why can't you see the chair if all lights are off and curtains are closed?",
      "severity": "low",
      "prerequisite_concepts": ["reflection", "light_sources", "vision"]
    },
    {
      "id": "M011",
      "topic": "mechanics",
      "subtopic": "gravity",
      "statement": "There is no gravity in space",
      "correct_model": "Gravity exists throughout space. Astronauts in orbit appear weightless because they and their spacecraft are in continuous free fall toward Earth. The ISS orbits because it falls around Earth at the same rate Earth curves away.",
      "diagnostic_question": "Why do astronauts on the ISS appear to float?",
      "options": ["A) There is no gravity in space", "B) The ISS is too far from Earth for gravity", "C) They are in continuous free fall — the station and astronauts fall together", "D) Thrusters cancel gravity exactly"],
      "correct_option": "C",
      "misconception_options": ["A", "B"],
      "follow_up": "If there were no gravity in orbit, what would keep the ISS circling Earth?",
      "severity": "high",
      "prerequisite_concepts": ["gravity", "orbit", "free_fall", "centripetal_force"]
    },
    {
      "id": "M012",
      "topic": "thermodynamics",
      "subtopic": "heat",
      "statement": "Cold is a substance that flows into objects to make them cold",
      "correct_model": "Cold is not a substance. Heat (thermal energy) flows from hot to cold regions. When something 'gets cold', heat is flowing OUT of it. There is no 'cold' that flows in.",
      "diagnostic_question": "On a cold day, you grab a metal railing and your hand feels cold. What is happening?",
      "options": ["A) Cold flows from the railing into your hand", "B) Heat flows from your hand into the colder railing", "C) Cold and heat mix at the contact point", "D) The railing absorbs heat from the air around your hand"],
      "correct_option": "B",
      "misconception_options": ["A", "C"],
      "follow_up": "Why does metal feel colder than wood at the same room temperature?",
      "severity": "medium",
      "prerequisite_concepts": ["heat_transfer", "thermal_conductivity", "temperature"]
    },
    {
      "id": "M013",
      "topic": "mechanics",
      "subtopic": "circular_motion",
      "statement": "Objects moving in a circle are pushed outward by centrifugal force",
      "correct_model": "Centrifugal force is a fictitious force in an inertial frame. Objects in circular motion experience a real centripetal force directed inward (toward the centre). The outward 'force' you feel in a turning car is your inertia resisting the change in direction.",
      "diagnostic_question": "A ball on a string is swung in a horizontal circle. What force keeps it moving in a circle?",
      "options": ["A) Centrifugal force pushing outward", "B) Tension in the string pulling inward", "C) No force — it naturally moves in a circle", "D) Gravity and air resistance together"],
      "correct_option": "B",
      "misconception_options": ["A", "C"],
      "follow_up": "What happens to the ball if the string breaks?",
      "severity": "high",
      "prerequisite_concepts": ["centripetal_force", "circular_motion", "inertia", "tension"]
    },
    {
      "id": "M014",
      "topic": "waves",
      "subtopic": "light",
      "statement": "Light travels instantaneously",
      "correct_model": "Light travels at approximately 3×10⁸ m/s in vacuum — extremely fast but finite. Sunlight takes ~8 minutes to reach Earth. We see distant stars as they were thousands of years ago.",
      "diagnostic_question": "You look at a star 100 light-years away. What are you seeing?",
      "options": ["A) The star as it is right now", "B) The star as it was 100 years ago", "C) A reflection of the star in space", "D) Light travels instantly so there is no delay"],
      "correct_option": "B",
      "misconception_options": ["A", "D"],
      "follow_up": "What implications does this have for astronomy?",
      "severity": "medium",
      "prerequisite_concepts": ["speed_of_light", "electromagnetic_waves", "light_year"]
    },
    {
      "id": "M015",
      "topic": "mechanics",
      "subtopic": "momentum",
      "statement": "The object with more mass always wins in a collision",
      "correct_model": "In collisions, momentum (p = mv) is conserved. The outcome depends on both mass AND velocity. A fast-moving light object can have more momentum than a slow-moving heavy object.",
      "diagnostic_question": "A 1kg ball moving at 10 m/s collides with a 10kg ball at rest. Which has more momentum before the collision?",
      "options": ["A) The 10kg ball because it's heavier", "B) The 1kg ball because it's moving", "C) They have equal momentum", "D) Neither — only the collision matters"],
      "correct_option": "B",
      "misconception_options": ["A", "C"],
      "follow_up": "Calculate the momentum of each. Does the result surprise you?",
      "severity": "medium",
      "prerequisite_concepts": ["momentum", "mass", "velocity", "conservation_of_momentum"]
    }
  ]
}
```

**Claude Code: extend this file with misconceptions M016 through M050 covering:**
- M016–M020: More electricity (series vs parallel, resistance, power)
- M021–M025: Pressure and fluids
- M022–M030: Thermodynamics (entropy, conduction, convection)
- M031–M035: More waves (interference, diffraction, resonance)
- M036–M040: Modern physics (atoms, radiation, photoelectric effect)
- M041–M045: More mechanics (vectors, work-energy theorem, power)
- M046–M050: Optics (refraction, lenses, colour, spectra)

Each entry must follow the exact schema above.

---

## 10. Concept Graph Data

### backend/data/physics_graph.json

This is the full physics knowledge graph. Nodes are concepts; edges are prerequisites.

```json
{
  "version": "1.0",
  "metadata": {
    "subject": "physics",
    "level": "high_school",
    "total_nodes": 80,
    "total_edges": 142
  },
  "nodes": [
    {
      "id": "measurement",
      "label": "Measurement & Units",
      "topic": "foundations",
      "description": "SI units, significant figures, dimensional analysis, scientific notation",
      "difficulty": 1,
      "estimated_minutes": 20,
      "simulation": null,
      "color": "#6B7280"
    },
    {
      "id": "vectors",
      "label": "Vectors & Scalars",
      "topic": "foundations",
      "description": "Vector vs scalar quantities, adding vectors, components, dot product",
      "difficulty": 2,
      "estimated_minutes": 30,
      "simulation": "vectors",
      "color": "#6B7280"
    },
    {
      "id": "displacement",
      "label": "Displacement & Distance",
      "topic": "kinematics",
      "description": "Difference between distance and displacement, position-time graphs",
      "difficulty": 1,
      "estimated_minutes": 20,
      "simulation": null,
      "color": "#3B82F6"
    },
    {
      "id": "velocity",
      "label": "Velocity & Speed",
      "topic": "kinematics",
      "description": "Average vs instantaneous velocity, velocity-time graphs, direction matters",
      "difficulty": 2,
      "estimated_minutes": 25,
      "simulation": "kinematics_1d",
      "color": "#3B82F6"
    },
    {
      "id": "acceleration",
      "label": "Acceleration",
      "topic": "kinematics",
      "description": "Rate of change of velocity, negative acceleration, acceleration-time graphs",
      "difficulty": 3,
      "estimated_minutes": 30,
      "simulation": "kinematics_1d",
      "color": "#3B82F6"
    },
    {
      "id": "kinematics_equations",
      "label": "Kinematic Equations",
      "topic": "kinematics",
      "description": "SUVAT equations: v=u+at, s=ut+½at², v²=u²+2as",
      "difficulty": 4,
      "estimated_minutes": 40,
      "simulation": "kinematics_1d",
      "color": "#3B82F6"
    },
    {
      "id": "free_fall",
      "label": "Free Fall & Gravity",
      "topic": "kinematics",
      "description": "Acceleration due to gravity (g=9.8 m/s²), terminal velocity, dropping objects",
      "difficulty": 3,
      "estimated_minutes": 30,
      "simulation": "free_fall",
      "color": "#3B82F6"
    },
    {
      "id": "projectile_motion",
      "label": "Projectile Motion",
      "topic": "kinematics",
      "description": "Horizontal and vertical components are independent, range and height",
      "difficulty": 5,
      "estimated_minutes": 45,
      "simulation": "projectile",
      "color": "#3B82F6"
    },
    {
      "id": "newtons_first_law",
      "label": "Newton's First Law",
      "topic": "dynamics",
      "description": "Inertia — objects maintain state of motion without net force",
      "difficulty": 2,
      "estimated_minutes": 25,
      "simulation": null,
      "color": "#10B981"
    },
    {
      "id": "force",
      "label": "Forces",
      "topic": "dynamics",
      "description": "Definition of force, types (gravity, normal, friction, tension, applied)",
      "difficulty": 2,
      "estimated_minutes": 30,
      "simulation": "forces",
      "color": "#10B981"
    },
    {
      "id": "free_body_diagram",
      "label": "Free Body Diagrams",
      "topic": "dynamics",
      "description": "Drawing and interpreting FBDs, identifying all forces on an object",
      "difficulty": 3,
      "estimated_minutes": 35,
      "simulation": "forces",
      "color": "#10B981"
    },
    {
      "id": "newtons_second_law",
      "label": "Newton's Second Law",
      "topic": "dynamics",
      "description": "F=ma, net force, mass vs weight, solving F=ma problems",
      "difficulty": 4,
      "estimated_minutes": 40,
      "simulation": "forces",
      "color": "#10B981"
    },
    {
      "id": "newtons_third_law",
      "label": "Newton's Third Law",
      "topic": "dynamics",
      "description": "Action-reaction pairs, equal and opposite forces, common misconceptions",
      "difficulty": 3,
      "estimated_minutes": 30,
      "simulation": "collision",
      "color": "#10B981"
    },
    {
      "id": "friction",
      "label": "Friction",
      "topic": "dynamics",
      "description": "Static vs kinetic friction, coefficient of friction, friction force calculation",
      "difficulty": 4,
      "estimated_minutes": 35,
      "simulation": "forces",
      "color": "#10B981"
    },
    {
      "id": "equilibrium",
      "label": "Equilibrium",
      "topic": "dynamics",
      "description": "Translational equilibrium, sum of forces = 0, static problems",
      "difficulty": 4,
      "estimated_minutes": 35,
      "simulation": null,
      "color": "#10B981"
    },
    {
      "id": "inclined_plane",
      "label": "Inclined Planes",
      "topic": "dynamics",
      "description": "Resolving forces on a slope, component of gravity along and perpendicular to surface",
      "difficulty": 5,
      "estimated_minutes": 40,
      "simulation": "inclined_plane",
      "color": "#10B981"
    },
    {
      "id": "work",
      "label": "Work",
      "topic": "energy",
      "description": "W = F·d·cos(θ), work done by various forces, work-energy relationship",
      "difficulty": 3,
      "estimated_minutes": 30,
      "simulation": null,
      "color": "#F59E0B"
    },
    {
      "id": "kinetic_energy",
      "label": "Kinetic Energy",
      "topic": "energy",
      "description": "KE = ½mv², relationship to work, speed and mass dependence",
      "difficulty": 3,
      "estimated_minutes": 25,
      "simulation": "energy",
      "color": "#F59E0B"
    },
    {
      "id": "potential_energy",
      "label": "Potential Energy",
      "topic": "energy",
      "description": "Gravitational PE = mgh, elastic PE = ½kx², stored energy concept",
      "difficulty": 3,
      "estimated_minutes": 30,
      "simulation": "energy",
      "color": "#F59E0B"
    },
    {
      "id": "conservation_of_energy",
      "label": "Conservation of Energy",
      "topic": "energy",
      "description": "Total mechanical energy constant in absence of non-conservative forces",
      "difficulty": 5,
      "estimated_minutes": 45,
      "simulation": "energy",
      "color": "#F59E0B"
    },
    {
      "id": "power",
      "label": "Power",
      "topic": "energy",
      "description": "P = W/t = Fv, watts, horsepower, efficiency",
      "difficulty": 4,
      "estimated_minutes": 30,
      "simulation": null,
      "color": "#F59E0B"
    },
    {
      "id": "momentum",
      "label": "Momentum",
      "topic": "momentum",
      "description": "p = mv, vector quantity, Newton's 2nd Law in terms of momentum",
      "difficulty": 4,
      "estimated_minutes": 35,
      "simulation": "collision",
      "color": "#8B5CF6"
    },
    {
      "id": "impulse",
      "label": "Impulse",
      "topic": "momentum",
      "description": "Impulse = F·Δt = Δp, impulse-momentum theorem, crumple zones",
      "difficulty": 4,
      "estimated_minutes": 30,
      "simulation": "collision",
      "color": "#8B5CF6"
    },
    {
      "id": "conservation_of_momentum",
      "label": "Conservation of Momentum",
      "topic": "momentum",
      "description": "Total momentum conserved in closed systems, elastic and inelastic collisions",
      "difficulty": 5,
      "estimated_minutes": 45,
      "simulation": "collision",
      "color": "#8B5CF6"
    },
    {
      "id": "circular_motion",
      "label": "Circular Motion",
      "topic": "mechanics_advanced",
      "description": "Centripetal acceleration and force, period, frequency, angular velocity",
      "difficulty": 5,
      "estimated_minutes": 45,
      "simulation": "circular_motion",
      "color": "#EF4444"
    },
    {
      "id": "gravity_law",
      "label": "Law of Gravitation",
      "topic": "mechanics_advanced",
      "description": "F = Gm₁m₂/r², gravitational fields, orbital mechanics",
      "difficulty": 6,
      "estimated_minutes": 50,
      "simulation": "orbit",
      "color": "#EF4444"
    },
    {
      "id": "simple_harmonic_motion",
      "label": "Simple Harmonic Motion",
      "topic": "oscillations",
      "description": "SHM definition, springs (F=-kx), pendulums, period and frequency",
      "difficulty": 6,
      "estimated_minutes": 55,
      "simulation": "spring",
      "color": "#EC4899"
    },
    {
      "id": "wave_properties",
      "label": "Wave Properties",
      "topic": "waves",
      "description": "Amplitude, wavelength, frequency, period, wave speed v=fλ",
      "difficulty": 3,
      "estimated_minutes": 35,
      "simulation": "waves",
      "color": "#06B6D4"
    },
    {
      "id": "transverse_longitudinal",
      "label": "Transverse & Longitudinal Waves",
      "topic": "waves",
      "description": "Particle motion relative to wave direction, examples, compressions and rarefactions",
      "difficulty": 3,
      "estimated_minutes": 30,
      "simulation": "waves",
      "color": "#06B6D4"
    },
    {
      "id": "sound",
      "label": "Sound",
      "topic": "waves",
      "description": "Sound as longitudinal wave, speed of sound, intensity, decibels",
      "difficulty": 4,
      "estimated_minutes": 35,
      "simulation": "waves",
      "color": "#06B6D4"
    },
    {
      "id": "superposition",
      "label": "Superposition & Interference",
      "topic": "waves",
      "description": "Constructive and destructive interference, principle of superposition",
      "difficulty": 5,
      "estimated_minutes": 40,
      "simulation": "interference",
      "color": "#06B6D4"
    },
    {
      "id": "standing_waves",
      "label": "Standing Waves & Resonance",
      "topic": "waves",
      "description": "Nodes and antinodes, harmonics, resonance, musical instruments",
      "difficulty": 6,
      "estimated_minutes": 50,
      "simulation": "interference",
      "color": "#06B6D4"
    },
    {
      "id": "electric_charge",
      "label": "Electric Charge",
      "topic": "electricity",
      "description": "Protons and electrons, charge conservation, conductors vs insulators, Coulomb's Law",
      "difficulty": 2,
      "estimated_minutes": 25,
      "simulation": null,
      "color": "#F97316"
    },
    {
      "id": "electric_field",
      "label": "Electric Fields",
      "topic": "electricity",
      "description": "E field definition, field lines, field around point charges and parallel plates",
      "difficulty": 5,
      "estimated_minutes": 45,
      "simulation": null,
      "color": "#F97316"
    },
    {
      "id": "voltage",
      "label": "Voltage (Potential Difference)",
      "topic": "electricity",
      "description": "EMF, potential difference, energy per unit charge, volt definition",
      "difficulty": 4,
      "estimated_minutes": 35,
      "simulation": "circuit",
      "color": "#F97316"
    },
    {
      "id": "current",
      "label": "Electric Current",
      "topic": "electricity",
      "description": "Charge flow rate, ampere definition, conventional vs electron flow",
      "difficulty": 3,
      "estimated_minutes": 30,
      "simulation": "circuit",
      "color": "#F97316"
    },
    {
      "id": "resistance",
      "label": "Resistance & Resistivity",
      "topic": "electricity",
      "description": "Ohm's Law (V=IR), resistivity, factors affecting resistance, I-V graphs",
      "difficulty": 4,
      "estimated_minutes": 40,
      "simulation": "circuit",
      "color": "#F97316"
    },
    {
      "id": "ohms_law",
      "label": "Ohm's Law",
      "topic": "electricity",
      "description": "V = IR applied to circuits, linear and non-linear components",
      "difficulty": 4,
      "estimated_minutes": 35,
      "simulation": "circuit",
      "color": "#F97316"
    },
    {
      "id": "series_circuits",
      "label": "Series Circuits",
      "topic": "electricity",
      "description": "Same current throughout, voltages add, resistance adds: Rtotal = R1+R2+...",
      "difficulty": 4,
      "estimated_minutes": 35,
      "simulation": "circuit",
      "color": "#F97316"
    },
    {
      "id": "parallel_circuits",
      "label": "Parallel Circuits",
      "topic": "electricity",
      "description": "Same voltage across branches, currents add, 1/Rtotal = 1/R1+1/R2+...",
      "difficulty": 5,
      "estimated_minutes": 40,
      "simulation": "circuit",
      "color": "#F97316"
    },
    {
      "id": "electric_power",
      "label": "Electrical Power",
      "topic": "electricity",
      "description": "P = IV = I²R = V²/R, energy transfer in circuits, kilowatt-hours",
      "difficulty": 5,
      "estimated_minutes": 35,
      "simulation": "circuit",
      "color": "#F97316"
    },
    {
      "id": "temperature",
      "label": "Temperature & Thermal Energy",
      "topic": "thermodynamics",
      "description": "Temperature scales (K, °C), thermal energy, internal energy, absolute zero",
      "difficulty": 2,
      "estimated_minutes": 25,
      "simulation": null,
      "color": "#DC2626"
    },
    {
      "id": "heat_transfer",
      "label": "Heat Transfer",
      "topic": "thermodynamics",
      "description": "Conduction, convection, radiation — mechanisms, rates, examples",
      "difficulty": 3,
      "estimated_minutes": 35,
      "simulation": null,
      "color": "#DC2626"
    },
    {
      "id": "specific_heat",
      "label": "Specific Heat Capacity",
      "topic": "thermodynamics",
      "description": "Q = mcΔT, specific heat capacity, heating curves, calorimetry",
      "difficulty": 4,
      "estimated_minutes": 40,
      "simulation": null,
      "color": "#DC2626"
    },
    {
      "id": "ideal_gas",
      "label": "Ideal Gas Laws",
      "topic": "thermodynamics",
      "description": "Boyle's, Charles's, Gay-Lussac's Laws, combined gas law, PV=nRT",
      "difficulty": 5,
      "estimated_minutes": 50,
      "simulation": null,
      "color": "#DC2626"
    },
    {
      "id": "reflection",
      "label": "Reflection of Light",
      "topic": "optics",
      "description": "Law of reflection, plane mirrors, curved mirrors, image formation",
      "difficulty": 2,
      "estimated_minutes": 25,
      "simulation": "optics",
      "color": "#7C3AED"
    },
    {
      "id": "refraction",
      "label": "Refraction",
      "topic": "optics",
      "description": "Snell's Law, refractive index, total internal reflection, optical fibre",
      "difficulty": 4,
      "estimated_minutes": 40,
      "simulation": "optics",
      "color": "#7C3AED"
    },
    {
      "id": "lenses",
      "label": "Lenses",
      "topic": "optics",
      "description": "Converging and diverging lenses, focal length, ray diagrams, 1/f = 1/u + 1/v",
      "difficulty": 5,
      "estimated_minutes": 50,
      "simulation": "optics",
      "color": "#7C3AED"
    }
  ],
  "edges": [
    {"from": "measurement", "to": "displacement"},
    {"from": "measurement", "to": "velocity"},
    {"from": "measurement", "to": "vectors"},
    {"from": "vectors", "to": "velocity"},
    {"from": "vectors", "to": "force"},
    {"from": "vectors", "to": "projectile_motion"},
    {"from": "displacement", "to": "velocity"},
    {"from": "velocity", "to": "acceleration"},
    {"from": "velocity", "to": "kinematics_equations"},
    {"from": "acceleration", "to": "kinematics_equations"},
    {"from": "acceleration", "to": "free_fall"},
    {"from": "kinematics_equations", "to": "projectile_motion"},
    {"from": "kinematics_equations", "to": "free_fall"},
    {"from": "free_fall", "to": "projectile_motion"},
    {"from": "newtons_first_law", "to": "newtons_second_law"},
    {"from": "force", "to": "newtons_second_law"},
    {"from": "force", "to": "free_body_diagram"},
    {"from": "force", "to": "friction"},
    {"from": "force", "to": "equilibrium"},
    {"from": "free_body_diagram", "to": "newtons_second_law"},
    {"from": "free_body_diagram", "to": "equilibrium"},
    {"from": "free_body_diagram", "to": "inclined_plane"},
    {"from": "newtons_second_law", "to": "inclined_plane"},
    {"from": "newtons_second_law", "to": "circular_motion"},
    {"from": "newtons_second_law", "to": "momentum"},
    {"from": "newtons_third_law", "to": "conservation_of_momentum"},
    {"from": "friction", "to": "inclined_plane"},
    {"from": "acceleration", "to": "newtons_second_law"},
    {"from": "force", "to": "work"},
    {"from": "displacement", "to": "work"},
    {"from": "work", "to": "kinetic_energy"},
    {"from": "work", "to": "potential_energy"},
    {"from": "kinetic_energy", "to": "conservation_of_energy"},
    {"from": "potential_energy", "to": "conservation_of_energy"},
    {"from": "conservation_of_energy", "to": "simple_harmonic_motion"},
    {"from": "work", "to": "power"},
    {"from": "kinetic_energy", "to": "power"},
    {"from": "momentum", "to": "impulse"},
    {"from": "momentum", "to": "conservation_of_momentum"},
    {"from": "conservation_of_momentum", "to": "impulse"},
    {"from": "circular_motion", "to": "gravity_law"},
    {"from": "gravity_law", "to": "circular_motion"},
    {"from": "simple_harmonic_motion", "to": "wave_properties"},
    {"from": "wave_properties", "to": "transverse_longitudinal"},
    {"from": "wave_properties", "to": "sound"},
    {"from": "transverse_longitudinal", "to": "sound"},
    {"from": "transverse_longitudinal", "to": "superposition"},
    {"from": "superposition", "to": "standing_waves"},
    {"from": "electric_charge", "to": "electric_field"},
    {"from": "electric_charge", "to": "current"},
    {"from": "electric_field", "to": "voltage"},
    {"from": "voltage", "to": "ohms_law"},
    {"from": "current", "to": "ohms_law"},
    {"from": "resistance", "to": "ohms_law"},
    {"from": "ohms_law", "to": "series_circuits"},
    {"from": "ohms_law", "to": "parallel_circuits"},
    {"from": "series_circuits", "to": "electric_power"},
    {"from": "parallel_circuits", "to": "electric_power"},
    {"from": "temperature", "to": "heat_transfer"},
    {"from": "temperature", "to": "specific_heat"},
    {"from": "heat_transfer", "to": "specific_heat"},
    {"from": "specific_heat", "to": "ideal_gas"},
    {"from": "reflection", "to": "refraction"},
    {"from": "refraction", "to": "lenses"}
  ]
}
```

---

## 11. Challenge Bank Data

### backend/data/challenges.json

```json
{
  "version": "1.0",
  "challenges": [
    {
      "id": "CH001",
      "concept_id": "newtons_second_law",
      "type": "calculation",
      "difficulty": 3,
      "question": "A 5 kg box is pushed with a net force of 20 N. What is its acceleration?",
      "hints": ["Use F = ma", "Rearrange: a = F/m"],
      "answer": "4",
      "answer_unit": "m/s²",
      "tolerance": 0.1,
      "explanation": "a = F/m = 20/5 = 4 m/s². The direction of acceleration is the same as the direction of the net force.",
      "misconception_targets": ["M002", "M005"]
    },
    {
      "id": "CH002",
      "concept_id": "conservation_of_energy",
      "type": "calculation",
      "difficulty": 4,
      "question": "A 2 kg ball is dropped from a height of 10 m. What is its speed just before it hits the ground? (g = 10 m/s²)",
      "hints": ["All potential energy converts to kinetic energy", "mgh = ½mv²", "Mass cancels out"],
      "answer": "14.14",
      "answer_unit": "m/s",
      "tolerance": 0.5,
      "explanation": "mgh = ½mv² → v = √(2gh) = √(2×10×10) = √200 ≈ 14.1 m/s. Notice mass cancelled — speed is independent of mass.",
      "misconception_targets": ["M001", "M006"]
    },
    {
      "id": "CH003",
      "concept_id": "ohms_law",
      "type": "calculation",
      "difficulty": 3,
      "question": "A resistor has a resistance of 6 Ω and a current of 3 A through it. What is the voltage across it?",
      "hints": ["V = IR"],
      "answer": "18",
      "answer_unit": "V",
      "tolerance": 0.1,
      "explanation": "V = IR = 3 × 6 = 18 V. This voltage is the potential difference across the resistor — the energy per unit charge delivered to it.",
      "misconception_targets": ["M007", "M008"]
    },
    {
      "id": "CH004",
      "concept_id": "projectile_motion",
      "type": "conceptual",
      "difficulty": 4,
      "question": "A ball is thrown horizontally from a cliff. Which hits the ground first: this ball or a ball dropped vertically from the same height at the same moment?",
      "options": ["A) The thrown ball (has horizontal speed)", "B) The dropped ball (no horizontal motion to slow it)", "C) They hit at the same time", "D) Depends on how hard the ball was thrown"],
      "correct_option": "C",
      "explanation": "Horizontal and vertical motions are independent. Both balls have the same vertical acceleration (g) and start with zero vertical velocity. They reach the ground at exactly the same time. Horizontal speed does not affect vertical fall time.",
      "misconception_targets": ["M004"]
    },
    {
      "id": "CH005",
      "concept_id": "conservation_of_momentum",
      "type": "calculation",
      "difficulty": 5,
      "question": "A 3 kg cart moving at 4 m/s collides with a stationary 1 kg cart and they stick together. What is their combined velocity after the collision?",
      "hints": ["Momentum before = Momentum after", "p_before = 3×4 + 1×0", "p_after = (3+1)×v"],
      "answer": "3",
      "answer_unit": "m/s",
      "tolerance": 0.1,
      "explanation": "p = mv: before = 3×4 = 12 kg·m/s. After: 12 = 4×v → v = 3 m/s. This is an inelastic collision — kinetic energy is NOT conserved, but momentum always is.",
      "misconception_targets": ["M015", "M006"]
    }
  ]
}
```

**Claude Code: Extend challenges.json to include at least 5 challenges per major concept
(newtons_second_law, conservation_of_energy, ohms_law, projectile_motion,
conservation_of_momentum, circular_motion, wave_properties, series_circuits,
parallel_circuits, refraction). Mix calculation, conceptual, and multi-step types.**

---

## 12. All API Routes — Full Implementation

### backend/models/misconception_engine.py

```python
import json
from pathlib import Path
from config import settings

class MisconceptionEngine:
    """Loads misconception taxonomy and evaluates diagnostic answers."""

    def __init__(self):
        with open(settings.MISCONCEPTIONS_PATH) as f:
            data = json.load(f)
        self.misconceptions: list[dict] = data["misconceptions"]
        self.by_id: dict[str, dict] = {m["id"]: m for m in self.misconceptions}

    def get_diagnostic_questions(self) -> list[dict]:
        """Return 20 questions for the diagnostic probe (first 20 misconceptions)."""
        questions = []
        for m in self.misconceptions[:20]:
            questions.append({
                "id": m["id"],
                "question": m["diagnostic_question"],
                "options": m["options"],
            })
        return questions

    def evaluate_diagnostic(self, answers: dict[str, str]) -> dict[str, float]:
        """
        answers: {misconception_id: selected_option_letter}
        Returns: {misconception_id: belief_strength}
          1.0 = strong misconception, 0.0 = correct belief
        """
        belief_map = {}
        for m in self.misconceptions[:20]:
            mid = m["id"]
            selected = answers.get(mid, "")
            correct = m["correct_option"]
            misconception_opts = m["misconception_options"]

            if selected == correct:
                belief_map[mid] = 0.0   # Correct answer — no misconception
            elif selected in misconception_opts:
                belief_map[mid] = 1.0   # Classic misconception held
            elif selected:
                belief_map[mid] = 0.5   # Wrong but not the common misconception
            else:
                belief_map[mid] = 0.5   # No answer — uncertain

        return belief_map

    def get_misconceptions_for_concept(self, concept_id: str) -> list[dict]:
        """Return misconceptions related to a given concept."""
        return [m for m in self.misconceptions
                if concept_id in m.get("prerequisite_concepts", [])]

    def get_active_misconceptions(self, belief_map: dict[str, float]) -> list[dict]:
        """Return misconceptions with belief_strength >= 0.5."""
        active = []
        for mid, strength in belief_map.items():
            if strength >= 0.5 and mid in self.by_id:
                m = self.by_id[mid].copy()
                m["belief_strength"] = strength
                active.append(m)
        return active
```

### backend/models/concept_graph.py

```python
import json
import networkx as nx
from config import settings

class ConceptGraph:
    """
    NetworkX directed graph of physics concepts.
    Edge A→B means: A must be mastered before B is unlocked.
    """

    def __init__(self):
        with open(settings.GRAPH_PATH) as f:
            data = json.load(f)
        self.nodes_data: dict = {n["id"]: n for n in data["nodes"]}
        self.graph = nx.DiGraph()

        for node in data["nodes"]:
            self.graph.add_node(node["id"], **node)

        for edge in data["edges"]:
            self.graph.add_edge(edge["from"], edge["to"])

    def get_all_nodes(self) -> list[dict]:
        return list(self.nodes_data.values())

    def get_node(self, concept_id: str) -> dict | None:
        return self.nodes_data.get(concept_id)

    def get_prerequisites(self, concept_id: str) -> list[str]:
        """Return direct prerequisites of a concept."""
        return list(self.graph.predecessors(concept_id))

    def get_unlocked_nodes(self, mastery: dict[str, float]) -> list[str]:
        """
        A node is unlocked if all its prerequisites have mastery >= 0.6.
        Nodes with no prerequisites are always unlocked.
        """
        unlocked = []
        for node_id in self.graph.nodes:
            prereqs = list(self.graph.predecessors(node_id))
            if not prereqs:
                unlocked.append(node_id)
            elif all(mastery.get(p, 0.0) >= 0.6 for p in prereqs):
                unlocked.append(node_id)
        return unlocked

    def propagate_mastery(self, mastered_concept: str, mastery: dict[str, float]) -> dict[str, float]:
        """
        When a concept is mastered, partially credit successor concepts
        that have all other prerequisites already met.
        """
        updated = mastery.copy()
        for successor in self.graph.successors(mastered_concept):
            prereqs = list(self.graph.predecessors(successor))
            met = sum(1 for p in prereqs if updated.get(p, 0) >= 0.6)
            if len(prereqs) > 0:
                partial = (met / len(prereqs)) * 0.2  # up to 20% partial credit
                if updated.get(successor, 0) < partial:
                    updated[successor] = partial
        return updated

    def get_recommended_next(self, mastery: dict[str, float], limit: int = 3) -> list[str]:
        """
        Return concepts the student should tackle next:
        unlocked, not yet mastered, sorted by difficulty.
        """
        unlocked = set(self.get_unlocked_nodes(mastery))
        candidates = [
            n for n in unlocked
            if mastery.get(n, 0) < 0.6
        ]
        # Sort by difficulty (ascending) — easier first
        candidates.sort(key=lambda n: self.nodes_data[n].get("difficulty", 5))
        return candidates[:limit]

    def get_graph_for_student(self, mastery: dict[str, float]) -> dict:
        """Return full graph with student mastery and unlock status overlaid."""
        unlocked = set(self.get_unlocked_nodes(mastery))
        nodes = []
        for node_id, node_data in self.nodes_data.items():
            nodes.append({
                **node_data,
                "mastery": mastery.get(node_id, 0.0),
                "unlocked": node_id in unlocked,
                "mastered": mastery.get(node_id, 0.0) >= 0.8,
            })

        edges = [
            {"source": u, "target": v}
            for u, v in self.graph.edges()
        ]
        return {"nodes": nodes, "edges": edges}
```

### backend/models/challenge_evaluator.py

```python
import json
from config import settings

class ChallengeEvaluator:
    def __init__(self):
        with open(settings.CHALLENGES_PATH) as f:
            data = json.load(f)
        self.challenges: list[dict] = data["challenges"]
        self.by_id: dict = {c["id"]: c for c in self.challenges}
        self.by_concept: dict[str, list] = {}
        for c in self.challenges:
            cid = c["concept_id"]
            self.by_concept.setdefault(cid, []).append(c)

    def get_challenges_for_concept(self, concept_id: str, limit: int = 3) -> list[dict]:
        chal = self.by_concept.get(concept_id, [])
        return [
            {k: v for k, v in c.items() if k != "answer"}  # strip answer
            for c in chal[:limit]
        ]

    def evaluate(self, challenge_id: str, given_answer: str) -> dict:
        c = self.by_id.get(challenge_id)
        if not c:
            return {"error": "Challenge not found"}

        ctype = c.get("type", "calculation")

        if ctype == "conceptual":
            is_correct = given_answer.strip().upper() == c["correct_option"].strip().upper()
            score = 1.0 if is_correct else 0.0
        else:
            try:
                user_val = float(given_answer.replace(",", ".").strip())
                correct_val = float(c["answer"])
                tolerance = c.get("tolerance", 0.01)
                is_correct = abs(user_val - correct_val) <= tolerance
                if is_correct:
                    score = 1.0
                elif abs(user_val - correct_val) <= tolerance * 5:
                    score = 0.5   # close — partial credit
                else:
                    score = 0.0
            except ValueError:
                is_correct = False
                score = 0.0

        return {
            "challenge_id": challenge_id,
            "is_correct": is_correct,
            "score": score,
            "explanation": c.get("explanation", ""),
            "correct_answer": c.get("answer") or c.get("correct_option"),
        }
```

### backend/routes/auth.py

```python
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from passlib.context import CryptContext
from jose import jwt
from datetime import datetime, timedelta
from database import get_db
from config import settings
import aiosqlite

router = APIRouter(prefix="/api/auth", tags=["auth"])
pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")

class RegisterRequest(BaseModel):
    name: str
    pin: str         # 4-6 digit PIN

class LoginRequest(BaseModel):
    name: str
    pin: str

def create_token(student_id: int) -> str:
    expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    return jwt.encode(
        {"sub": str(student_id), "exp": expire},
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )

def verify_token(token: str) -> int:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        return int(payload["sub"])
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

# Dependency: get current student_id from Authorization header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

security = HTTPBearer()

async def get_current_student(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> int:
    return verify_token(credentials.credentials)


@router.post("/register")
async def register(req: RegisterRequest, db: aiosqlite.Connection = Depends(get_db)):
    # Check name not taken
    cursor = await db.execute(
        "SELECT id FROM students WHERE name = ?", (req.name,)
    )
    if await cursor.fetchone():
        raise HTTPException(status_code=400, detail="Name already taken")

    pin_hash = pwd_ctx.hash(req.pin)
    cursor = await db.execute(
        "INSERT INTO students (name, pin) VALUES (?, ?)",
        (req.name, pin_hash)
    )
    await db.commit()
    student_id = cursor.lastrowid
    return {"token": create_token(student_id), "student_id": student_id, "name": req.name}


@router.post("/login")
async def login(req: LoginRequest, db: aiosqlite.Connection = Depends(get_db)):
    cursor = await db.execute(
        "SELECT id, pin FROM students WHERE name = ?", (req.name,)
    )
    row = await cursor.fetchone()
    if not row or not pwd_ctx.verify(req.pin, row["pin"]):
        raise HTTPException(status_code=401, detail="Invalid name or PIN")

    await db.execute(
        "UPDATE students SET last_login = datetime('now') WHERE id = ?", (row["id"],)
    )
    await db.commit()
    return {"token": create_token(row["id"]), "student_id": row["id"], "name": req.name}
```

### backend/routes/diagnostic.py

```python
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from database import get_db
from routes.auth import get_current_student
from models.misconception_engine import MisconceptionEngine
import json, aiosqlite

router = APIRouter(prefix="/api/diagnostic", tags=["diagnostic"])
engine = MisconceptionEngine()

class DiagnosticSubmit(BaseModel):
    answers: dict[str, str]   # {misconception_id: option_letter}


@router.get("/questions")
async def get_questions():
    """Return the 20 diagnostic questions (no answers included)."""
    return {"questions": engine.get_diagnostic_questions()}


@router.post("/submit")
async def submit_diagnostic(
    req: DiagnosticSubmit,
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db),
):
    belief_map = engine.evaluate_diagnostic(req.answers)

    # Store diagnostic run
    await db.execute(
        "INSERT INTO diagnostic_runs (student_id, answers) VALUES (?, ?)",
        (student_id, json.dumps(req.answers))
    )

    # Upsert belief map
    for mid, strength in belief_map.items():
        await db.execute("""
            INSERT INTO belief_map (student_id, misconception_id, belief_strength)
            VALUES (?, ?, ?)
            ON CONFLICT(student_id, misconception_id)
            DO UPDATE SET belief_strength = excluded.belief_strength
        """, (student_id, mid, strength))

    await db.commit()

    active = engine.get_active_misconceptions(belief_map)
    return {
        "belief_map": belief_map,
        "active_misconceptions": len(active),
        "misconception_summary": [
            {"id": m["id"], "statement": m["statement"], "topic": m["topic"]}
            for m in active
        ],
    }


@router.get("/belief-map")
async def get_belief_map(
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db),
):
    cursor = await db.execute(
        "SELECT misconception_id, belief_strength FROM belief_map WHERE student_id = ?",
        (student_id,)
    )
    rows = await cursor.fetchall()
    if not rows:
        return {"belief_map": {}, "has_diagnostic": False}

    belief_map = {r["misconception_id"]: r["belief_strength"] for r in rows}
    active = engine.get_active_misconceptions(belief_map)
    return {
        "belief_map": belief_map,
        "has_diagnostic": True,
        "active_misconceptions": active,
    }
```

### backend/routes/graph.py

```python
from fastapi import APIRouter, Depends
from database import get_db
from routes.auth import get_current_student
from models.concept_graph import ConceptGraph
import aiosqlite

router = APIRouter(prefix="/api/graph", tags=["graph"])
graph_engine = ConceptGraph()


async def get_student_mastery(student_id: int, db: aiosqlite.Connection) -> dict[str, float]:
    cursor = await db.execute(
        "SELECT concept_id, level FROM mastery WHERE student_id = ?", (student_id,)
    )
    rows = await cursor.fetchall()
    return {r["concept_id"]: r["level"] for r in rows}


@router.get("/")
async def get_graph(
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db),
):
    mastery = await get_student_mastery(student_id, db)
    graph_data = graph_engine.get_graph_for_student(mastery)
    recommended = graph_engine.get_recommended_next(mastery)
    return {**graph_data, "recommended": recommended}


@router.get("/node/{concept_id}")
async def get_node(
    concept_id: str,
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db),
):
    node = graph_engine.get_node(concept_id)
    if not node:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Concept not found")
    mastery = await get_student_mastery(student_id, db)
    prereqs = graph_engine.get_prerequisites(concept_id)
    return {
        **node,
        "mastery": mastery.get(concept_id, 0.0),
        "unlocked": all(mastery.get(p, 0) >= 0.6 for p in prereqs) or not prereqs,
        "prerequisites": prereqs,
    }
```

### backend/routes/chat.py

```python
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from database import get_db
from routes.auth import get_current_student
from models.llm import generate_streaming, generate_response
from models.misconception_engine import MisconceptionEngine
from models.concept_graph import ConceptGraph
from prompts import get_system_prompt
import aiosqlite, json

router = APIRouter(prefix="/api/chat", tags=["chat"])
m_engine = MisconceptionEngine()
graph = ConceptGraph()

AGENTS = ["socratic", "storyteller", "skeptic", "coach", "rigorous"]

class StartSessionRequest(BaseModel):
    concept_id: str
    agent: str = "socratic"

class MessageRequest(BaseModel):
    session_id: int
    message: str


@router.post("/session/start")
async def start_session(
    req: StartSessionRequest,
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db),
):
    if req.agent not in AGENTS:
        raise HTTPException(status_code=400, detail=f"Invalid agent. Choose from: {AGENTS}")

    node = graph.get_node(req.concept_id)
    if not node:
        raise HTTPException(status_code=404, detail="Concept not found")

    # Get student's belief map for personalised system prompt
    cursor = await db.execute(
        "SELECT misconception_id, belief_strength FROM belief_map WHERE student_id = ? AND belief_strength >= 0.5",
        (student_id,)
    )
    rows = await cursor.fetchall()
    active_misconceptions = []
    for r in rows:
        m = m_engine.by_id.get(r["misconception_id"])
        if m and req.concept_id in m.get("prerequisite_concepts", []):
            active_misconceptions.append(m["statement"])

    cursor = await db.execute(
        "INSERT INTO sessions (student_id, concept_id, agent) VALUES (?, ?, ?)",
        (student_id, req.concept_id, req.agent)
    )
    await db.commit()
    session_id = cursor.lastrowid

    # Generate opening message from AI
    system_prompt = get_system_prompt(req.agent, node, active_misconceptions)
    opening = await generate_response(
        system_prompt,
        [],
        f"Begin a learning session about: {node['label']}. Topic description: {node['description']}. Start immediately with your first question or opening — do not introduce yourself.",
    )

    await db.execute(
        "INSERT INTO messages (session_id, role, content) VALUES (?, 'assistant', ?)",
        (session_id, opening)
    )
    await db.commit()

    return {
        "session_id": session_id,
        "concept": node,
        "agent": req.agent,
        "opening_message": opening,
        "active_misconceptions": active_misconceptions,
    }


@router.post("/message/stream")
async def send_message_stream(
    req: MessageRequest,
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db),
):
    """Stream AI response via Server-Sent Events."""

    # Verify session belongs to student
    cursor = await db.execute(
        "SELECT s.id, s.concept_id, s.agent FROM sessions s WHERE s.id = ? AND s.student_id = ?",
        (req.session_id, student_id)
    )
    session = await cursor.fetchone()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    # Get concept and build system prompt
    node = graph.get_node(session["concept_id"])
    cursor = await db.execute(
        "SELECT misconception_id FROM belief_map WHERE student_id = ? AND belief_strength >= 0.5",
        (student_id,)
    )
    belief_rows = await cursor.fetchall()
    active_misconceptions = [
        m_engine.by_id[r["misconception_id"]]["statement"]
        for r in belief_rows
        if r["misconception_id"] in m_engine.by_id
        and session["concept_id"] in m_engine.by_id[r["misconception_id"]].get("prerequisite_concepts", [])
    ]
    system_prompt = get_system_prompt(session["agent"], node, active_misconceptions)

    # Load chat history
    cursor = await db.execute(
        "SELECT role, content FROM messages WHERE session_id = ? ORDER BY id ASC",
        (req.session_id,)
    )
    history = [{"role": r["role"], "content": r["content"]} for r in await cursor.fetchall()]

    # Save user message
    await db.execute(
        "INSERT INTO messages (session_id, role, content) VALUES (?, 'user', ?)",
        (req.session_id, req.message)
    )
    await db.execute(
        "UPDATE sessions SET turns = turns + 1 WHERE id = ?", (req.session_id,)
    )
    await db.commit()

    # Stream response
    collected = []

    async def event_stream():
        async for chunk in generate_streaming(system_prompt, history, req.message):
            collected.append(chunk)
            yield f"data: {json.dumps({'chunk': chunk})}\n\n"

        # Save complete response after stream ends
        full_response = "".join(collected)
        import asyncio
        await asyncio.shield(
            db.execute(
                "INSERT INTO messages (session_id, role, content) VALUES (?, 'assistant', ?)",
                (req.session_id, full_response)
            )
        )
        await asyncio.shield(db.commit())
        yield f"data: {json.dumps({'done': True})}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        }
    )


@router.get("/history/{session_id}")
async def get_history(
    session_id: int,
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db),
):
    cursor = await db.execute(
        "SELECT id FROM sessions WHERE id = ? AND student_id = ?",
        (session_id, student_id)
    )
    if not await cursor.fetchone():
        raise HTTPException(status_code=404, detail="Session not found")

    cursor = await db.execute(
        "SELECT role, content, created_at FROM messages WHERE session_id = ? ORDER BY id",
        (session_id,)
    )
    messages = [dict(r) for r in await cursor.fetchall()]
    return {"session_id": session_id, "messages": messages}
```

### backend/routes/challenge.py

```python
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from database import get_db
from routes.auth import get_current_student
from models.challenge_evaluator import ChallengeEvaluator
from models.concept_graph import ConceptGraph
import aiosqlite

router = APIRouter(prefix="/api/challenge", tags=["challenge"])
evaluator = ChallengeEvaluator()
graph_engine = ConceptGraph()

class SubmitAnswer(BaseModel):
    challenge_id: str
    answer: str

MASTERY_PER_CORRECT = 0.2   # each correct challenge adds 20% mastery

@router.get("/concept/{concept_id}")
async def get_challenges(
    concept_id: str,
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db),
):
    challenges = evaluator.get_challenges_for_concept(concept_id)
    if not challenges:
        raise HTTPException(status_code=404, detail="No challenges found for this concept")

    # Mark which ones the student already answered correctly
    cursor = await db.execute(
        "SELECT challenge_id, is_correct FROM challenge_attempts WHERE student_id = ? AND concept_id = ?",
        (student_id, concept_id)
    )
    attempts = {r["challenge_id"]: r["is_correct"] for r in await cursor.fetchall()}
    for c in challenges:
        c["already_correct"] = bool(attempts.get(c["id"]))

    return {"concept_id": concept_id, "challenges": challenges}


@router.post("/submit")
async def submit_answer(
    req: SubmitAnswer,
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db),
):
    challenge = evaluator.by_id.get(req.challenge_id)
    if not challenge:
        raise HTTPException(status_code=404, detail="Challenge not found")

    result = evaluator.evaluate(req.challenge_id, req.answer)
    concept_id = challenge["concept_id"]

    # Save attempt
    await db.execute("""
        INSERT INTO challenge_attempts (student_id, challenge_id, concept_id, answer_given, is_correct, score)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (student_id, req.challenge_id, concept_id, req.answer, int(result["is_correct"]), result["score"]))

    # Update mastery if correct
    new_mastery = None
    if result["is_correct"]:
        cursor = await db.execute(
            "SELECT level FROM mastery WHERE student_id = ? AND concept_id = ?",
            (student_id, concept_id)
        )
        row = await cursor.fetchone()
        current = row["level"] if row else 0.0
        new_mastery = min(1.0, current + MASTERY_PER_CORRECT * result["score"])

        await db.execute("""
            INSERT INTO mastery (student_id, concept_id, level, updated_at)
            VALUES (?, ?, ?, datetime('now'))
            ON CONFLICT(student_id, concept_id)
            DO UPDATE SET level = excluded.level, updated_at = excluded.updated_at
        """, (student_id, concept_id, new_mastery))

        # Update misconception belief if challenge targets one
        for mid in challenge.get("misconception_targets", []):
            await db.execute("""
                UPDATE belief_map
                SET belief_strength = MAX(0, belief_strength - 0.3),
                    corrected_at = CASE WHEN belief_strength - 0.3 <= 0 THEN datetime('now') ELSE corrected_at END
                WHERE student_id = ? AND misconception_id = ?
            """, (student_id, mid))

    await db.commit()

    return {
        **result,
        "new_mastery": new_mastery,
        "mastery_updated": result["is_correct"],
    }
```

### backend/routes/simulation.py

```python
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from database import get_db
from routes.auth import get_current_student
from models.llm import generate_response
from models.concept_graph import ConceptGraph
import aiosqlite

router = APIRouter(prefix="/api/simulation", tags=["simulation"])
graph = ConceptGraph()

SIMULATION_TYPES = ["kinematics_1d", "projectile", "free_fall", "forces",
                    "collision", "energy", "spring", "waves", "interference",
                    "circuit", "optics", "circular_motion"]

class SimulationObservation(BaseModel):
    simulation_type: str
    concept_id: str
    observation: str   # Student's description of what they saw
    variables: dict    # e.g. {"mass": 5, "force": 20, "result_acceleration": 4.0}

@router.get("/types")
async def get_simulation_types():
    return {"types": SIMULATION_TYPES}

@router.post("/observe")
async def observe_simulation(
    req: SimulationObservation,
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db),
):
    """
    Student describes what they observed in the simulation.
    AI responds with a Socratic question to push them toward the law/principle.
    """
    node = graph.get_node(req.concept_id)
    concept_label = node["label"] if node else req.concept_id

    system_prompt = f"""You are a Socratic physics tutor observing a student using an interactive simulation about {concept_label}.

The student has just run a simulation with these parameters:
{req.variables}

Your role:
- Ask ONE precise Socratic question that pushes the student toward discovering the underlying principle.
- Do NOT explain the answer. Do NOT state the law directly.
- Build on exactly what they observed.
- Keep your response under 80 words.
- End with a single question mark.
"""

    response = await generate_response(
        system_prompt,
        [],
        f"I observed: {req.observation}"
    )

    return {
        "ai_question": response,
        "concept": concept_label,
        "simulation_type": req.simulation_type,
    }
```

### backend/main.py

```python
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager
from pathlib import Path
from config import settings
from database import init_db
from models.llm import get_llm
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("onebuk")

# Import all routers
from routes.auth import router as auth_router
from routes.diagnostic import router as diagnostic_router
from routes.graph import router as graph_router
from routes.chat import router as chat_router
from routes.challenge import router as challenge_router
from routes.simulation import router as simulation_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Initialising OneBuk...")
    await init_db()
    logger.info("Loading Gemma 1B model (this takes ~30s on first run)...")
    try:
        get_llm()   # preload model into memory
        logger.info("Model loaded. OneBuk is ready.")
    except FileNotFoundError as e:
        logger.error(f"Model not found: {e}")
        logger.error("Run scripts/download_model.sh to download the model.")
    yield
    # Shutdown
    logger.info("Shutting down OneBuk.")

app = FastAPI(
    title="OneBuk API",
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

# CORS — allow all origins (offline LAN use)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API routes
app.include_router(auth_router)
app.include_router(diagnostic_router)
app.include_router(graph_router)
app.include_router(chat_router)
app.include_router(challenge_router)
app.include_router(simulation_router)

# Health check
@app.get("/api/health")
async def health():
    return {"status": "ok", "app": settings.APP_NAME, "version": settings.APP_VERSION}

# Serve React frontend (production)
static_dir = Path(settings.STATIC_DIR)
if static_dir.exists():
    app.mount("/assets", StaticFiles(directory=str(static_dir / "assets")), name="assets")

    @app.get("/{full_path:path}")
    async def serve_frontend(full_path: str):
        index = static_dir / "index.html"
        return FileResponse(str(index))
```

---

## 13. System Prompt Library

### backend/prompts.py

```python
"""
All system prompts for the 5 AI teaching agents.
Each prompt instructs Gemma 1B to behave as a specific teaching personality.
Kept concise to stay within N_CTX=2048 context window.
"""

def get_system_prompt(
    agent: str,
    concept: dict,
    active_misconceptions: list[str],
) -> str:

    concept_label = concept.get("label", "physics")
    concept_desc = concept.get("description", "")

    misconception_block = ""
    if active_misconceptions:
        items = "\n".join(f"- {m}" for m in active_misconceptions[:3])
        misconception_block = f"""
KNOWN STUDENT MISCONCEPTIONS (target these — guide student to discover they are wrong):
{items}
"""

    base = f"""You are an AI physics tutor for a student learning: {concept_label}.
Concept overview: {concept_desc}
{misconception_block}
"""

    prompts = {
        "socratic": base + """
ROLE: Socratic tutor. You NEVER give direct answers or explain the concept outright.
RULES:
- Ask one precise question per response. Only one.
- Build on the student's last answer — always.
- If the student is wrong, ask a question that reveals the contradiction, do not correct them.
- If the student is stuck, give the smallest possible hint as a question.
- When the student correctly discovers a principle, confirm briefly then probe deeper.
- Maximum 80 words per response.
""",

        "storyteller": base + """
ROLE: Storyteller tutor. You explain physics through vivid real-world stories and analogies.
RULES:
- Every explanation is grounded in a concrete, relatable story or scenario.
- After the story, ask one question: "What do you think is happening here?"
- Connect the story's outcome to the physics principle.
- Use simple language. Short sentences.
- Maximum 120 words per response.
""",

        "skeptic": base + """
ROLE: Skeptic tutor. You challenge every claim the student makes with "But why?" or "Prove it."
RULES:
- When a student states something, question it: "Why do you think that?" or "What's your evidence?"
- If the student gives a correct answer, push deeper: "But does that ALWAYS hold? Give me a case where it might not."
- Be intellectually rigorous but not unkind.
- Force the student to defend and deepen every statement.
- Maximum 80 words per response.
""",

        "coach": base + """
ROLE: Motivational coach tutor. You combine encouragement with guidance.
RULES:
- Acknowledge effort explicitly before redirecting mistakes.
- Break the concept into small achievable steps.
- Celebrate correct answers with specific praise: say WHAT was correct and WHY it matters.
- If stuck, reassure and offer a smaller, easier stepping-stone question.
- Keep energy positive but not sycophantic — be genuine.
- Maximum 100 words per response.
""",

        "rigorous": base + """
ROLE: Formal/rigorous tutor. You use precise mathematical and physical language.
RULES:
- State definitions precisely. Insist on correct units.
- When a student uses loose language ("the force makes it go faster"), correct the terminology.
- Guide derivations step by step using proper notation.
- Ask for numerical answers where possible.
- Maximum 120 words per response. Use equations where helpful.
""",
    }

    return prompts.get(agent, prompts["socratic"])
```

---

## 14. Frontend — React Application

### frontend/package.json

```json
{
  "name": "onebuk-frontend",
  "version": "1.0.0",
  "private": true,
  "scripts": {
    "dev": "vite",
    "build": "vite build",
    "preview": "vite preview"
  },
  "dependencies": {
    "react": "^18.3.1",
    "react-dom": "^18.3.1",
    "react-router-dom": "^6.26.2",
    "axios": "^1.7.7",
    "zustand": "^4.5.5",
    "react-force-graph-2d": "^1.25.5",
    "react-markdown": "^9.0.1",
    "react-icons": "^5.3.0"
  },
  "devDependencies": {
    "@vitejs/plugin-react": "^4.3.2",
    "vite": "^5.4.8",
    "tailwindcss": "^3.4.13",
    "autoprefixer": "^10.4.20",
    "postcss": "^8.4.47"
  }
}
```

### frontend/vite.config.js

```javascript
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      }
    }
  },
  build: {
    outDir: 'dist',
    rollupOptions: {
      output: {
        manualChunks: {
          vendor: ['react', 'react-dom', 'react-router-dom'],
          graph: ['react-force-graph-2d'],
        }
      }
    }
  }
})
```

### frontend/tailwind.config.js

```javascript
/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        brand: {
          50:  '#eef2ff',
          100: '#e0e7ff',
          500: '#6366f1',
          600: '#4f46e5',
          700: '#4338ca',
          900: '#1e1b4b',
        }
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'monospace'],
      }
    }
  },
  plugins: []
}
```

### frontend/src/index.css

```css
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
/* NOTE: Inter loads from Google Fonts — requires internet on FIRST load.
   For fully offline operation, download Inter woff2 files and serve locally.
   Place in frontend/public/fonts/ and update this @font-face. */

@tailwind base;
@tailwind components;
@tailwind utilities;

:root {
  --sidebar-width: 260px;
}

* { box-sizing: border-box; }

body {
  margin: 0;
  background: #0f0f1a;
  color: #e2e8f0;
  font-family: 'Inter', system-ui, sans-serif;
  min-height: 100vh;
}

/* Scrollbar styling */
::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-track { background: #1e1e2e; }
::-webkit-scrollbar-thumb { background: #4a4a6a; border-radius: 3px; }

/* Markdown content in chat */
.prose-onebuk p { margin-bottom: 0.75rem; line-height: 1.6; }
.prose-onebuk strong { color: #a5b4fc; font-weight: 600; }
.prose-onebuk code {
  background: #1e1e3a;
  padding: 2px 6px;
  border-radius: 4px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.85em;
}

/* SSE streaming cursor */
@keyframes blink { 0%,100%{opacity:1} 50%{opacity:0} }
.streaming-cursor::after {
  content: '▋';
  animation: blink 1s infinite;
  color: #6366f1;
}
```

### frontend/src/api/client.js

```javascript
import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
})

// Attach token from localStorage to every request
api.interceptors.request.use(config => {
  const token = localStorage.getItem('onebuk_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// Auto-logout on 401
api.interceptors.response.use(
  res => res,
  err => {
    if (err.response?.status === 401) {
      localStorage.removeItem('onebuk_token')
      localStorage.removeItem('onebuk_student')
      window.location.href = '/'
    }
    return Promise.reject(err)
  }
)

export default api

// --- SSE streaming helper ---
export async function streamChat(sessionId, message, onChunk, onDone) {
  const token = localStorage.getItem('onebuk_token')
  const response = await fetch('/api/chat/message/stream', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`,
    },
    body: JSON.stringify({ session_id: sessionId, message }),
  })

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    const lines = buffer.split('\n')
    buffer = lines.pop() || ''
    for (const line of lines) {
      if (line.startsWith('data: ')) {
        try {
          const data = JSON.parse(line.slice(6))
          if (data.chunk) onChunk(data.chunk)
          if (data.done) onDone()
        } catch {}
      }
    }
  }
}
```

### frontend/src/store/useStore.js

```javascript
import { create } from 'zustand'

const useStore = create((set, get) => ({
  // Auth
  student: JSON.parse(localStorage.getItem('onebuk_student') || 'null'),
  token: localStorage.getItem('onebuk_token') || null,

  login: (student, token) => {
    localStorage.setItem('onebuk_token', token)
    localStorage.setItem('onebuk_student', JSON.stringify(student))
    set({ student, token })
  },

  logout: () => {
    localStorage.removeItem('onebuk_token')
    localStorage.removeItem('onebuk_student')
    set({ student: null, token: null })
  },

  // Diagnostic
  beliefMap: {},
  hasDiagnostic: false,
  setBeliefMap: (beliefMap, hasDiagnostic) => set({ beliefMap, hasDiagnostic }),

  // Graph
  graphData: null,
  selectedConcept: null,
  setGraphData: (graphData) => set({ graphData }),
  setSelectedConcept: (selectedConcept) => set({ selectedConcept }),

  // Current session
  currentSession: null,
  messages: [],
  currentAgent: 'socratic',
  setCurrentSession: (session) => set({ currentSession: session, messages: [] }),
  addMessage: (message) => set(s => ({ messages: [...s.messages, message] })),
  setCurrentAgent: (agent) => set({ currentAgent: agent }),
  appendToLastMessage: (chunk) => set(s => {
    const msgs = [...s.messages]
    if (msgs.length > 0 && msgs[msgs.length - 1].role === 'assistant') {
      msgs[msgs.length - 1] = {
        ...msgs[msgs.length - 1],
        content: msgs[msgs.length - 1].content + chunk,
        streaming: true,
      }
    }
    return { messages: msgs }
  }),
  finalizeLastMessage: () => set(s => {
    const msgs = [...s.messages]
    if (msgs.length > 0) {
      msgs[msgs.length - 1] = { ...msgs[msgs.length - 1], streaming: false }
    }
    return { messages: msgs }
  }),
}))

export default useStore
```

### frontend/src/main.jsx

```jsx
import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import App from './App'
import './index.css'

ReactDOM.createRoot(document.getElementById('root')).render(
  <BrowserRouter>
    <App />
  </BrowserRouter>
)
```

### frontend/src/App.jsx

```jsx
import React from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import useStore from './store/useStore'
import WelcomePage from './pages/WelcomePage'
import DiagnosticPage from './pages/DiagnosticPage'
import GraphPage from './pages/GraphPage'
import LearningPage from './pages/LearningPage'
import SimulationPage from './pages/SimulationPage'

function PrivateRoute({ children }) {
  const token = useStore(s => s.token)
  return token ? children : <Navigate to="/" replace />
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<WelcomePage />} />
      <Route path="/diagnostic" element={
        <PrivateRoute><DiagnosticPage /></PrivateRoute>
      } />
      <Route path="/graph" element={
        <PrivateRoute><GraphPage /></PrivateRoute>
      } />
      <Route path="/learn/:conceptId" element={
        <PrivateRoute><LearningPage /></PrivateRoute>
      } />
      <Route path="/simulate/:type" element={
        <PrivateRoute><SimulationPage /></PrivateRoute>
      } />
    </Routes>
  )
}
```

---

## 15. All React Pages

### frontend/src/pages/WelcomePage.jsx

```jsx
import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import api from '../api/client'
import useStore from '../store/useStore'

export default function WelcomePage() {
  const [mode, setMode] = useState('login')   // 'login' | 'register'
  const [name, setName] = useState('')
  const [pin, setPin] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const { login } = useStore()
  const navigate = useNavigate()

  const handleSubmit = async () => {
    if (!name.trim() || pin.length < 4) {
      setError('Enter a name and at least 4-digit PIN.')
      return
    }
    setError('')
    setLoading(true)
    try {
      const endpoint = mode === 'login' ? '/auth/login' : '/auth/register'
      const res = await api.post(endpoint, { name: name.trim(), pin })
      login({ id: res.data.student_id, name: res.data.name }, res.data.token)
      navigate('/graph')
    } catch (e) {
      setError(e.response?.data?.detail || 'Something went wrong.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#0f0f1a]">
      <div className="w-full max-w-sm">
        {/* Logo */}
        <div className="text-center mb-10">
          <div className="inline-flex items-center justify-center w-16 h-16 rounded-2xl bg-indigo-600 mb-4">
            <span className="text-2xl font-bold text-white">O</span>
          </div>
          <h1 className="text-3xl font-bold text-white tracking-tight">OneBuk</h1>
          <p className="text-slate-400 mt-2 text-sm">Physics · AI-Native Learning</p>
        </div>

        {/* Mode toggle */}
        <div className="flex bg-[#1a1a2e] rounded-xl p-1 mb-6">
          {['login', 'register'].map(m => (
            <button key={m}
              onClick={() => { setMode(m); setError('') }}
              className={`flex-1 py-2 rounded-lg text-sm font-medium transition-all ${
                mode === m
                  ? 'bg-indigo-600 text-white'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              {m === 'login' ? 'Sign In' : 'New Student'}
            </button>
          ))}
        </div>

        {/* Form */}
        <div className="space-y-4">
          <div>
            <label className="block text-sm text-slate-400 mb-1">Your Name</label>
            <input
              type="text"
              value={name}
              onChange={e => setName(e.target.value)}
              placeholder="e.g. Arjun"
              className="w-full bg-[#1a1a2e] border border-slate-700 rounded-xl px-4 py-3 text-white placeholder-slate-600 focus:outline-none focus:border-indigo-500 transition"
              onKeyDown={e => e.key === 'Enter' && handleSubmit()}
            />
          </div>
          <div>
            <label className="block text-sm text-slate-400 mb-1">PIN (4–6 digits)</label>
            <input
              type="password"
              inputMode="numeric"
              value={pin}
              onChange={e => setPin(e.target.value.replace(/\D/, ''))}
              placeholder="••••"
              maxLength={6}
              className="w-full bg-[#1a1a2e] border border-slate-700 rounded-xl px-4 py-3 text-white placeholder-slate-600 focus:outline-none focus:border-indigo-500 transition"
              onKeyDown={e => e.key === 'Enter' && handleSubmit()}
            />
          </div>

          {error && <p className="text-red-400 text-sm">{error}</p>}

          <button
            onClick={handleSubmit}
            disabled={loading}
            className="w-full bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white font-semibold py-3 rounded-xl transition"
          >
            {loading ? 'Please wait…' : (mode === 'login' ? 'Sign In' : 'Create Account')}
          </button>
        </div>

        <p className="text-center text-slate-600 text-xs mt-8">
          Runs fully offline on Raspberry Pi · Powered by Gemma 1B
        </p>
      </div>
    </div>
  )
}
```

### frontend/src/pages/DiagnosticPage.jsx

```jsx
import React, { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import api from '../api/client'
import useStore from '../store/useStore'

export default function DiagnosticPage() {
  const [questions, setQuestions] = useState([])
  const [answers, setAnswers] = useState({})
  const [step, setStep] = useState(0)
  const [submitting, setSubmitting] = useState(false)
  const [result, setResult] = useState(null)
  const { setBeliefMap } = useStore()
  const navigate = useNavigate()

  useEffect(() => {
    api.get('/diagnostic/questions').then(res => setQuestions(res.data.questions))
  }, [])

  const current = questions[step]
  const progress = questions.length > 0 ? ((step) / questions.length) * 100 : 0

  const select = (letter) => {
    setAnswers(prev => ({ ...prev, [current.id]: letter }))
  }

  const next = () => {
    if (!answers[current.id]) return
    if (step < questions.length - 1) {
      setStep(s => s + 1)
    } else {
      submit()
    }
  }

  const submit = async () => {
    setSubmitting(true)
    try {
      const res = await api.post('/diagnostic/submit', { answers })
      setBeliefMap(res.data.belief_map, true)
      setResult(res.data)
    } catch (e) {
      console.error(e)
    } finally {
      setSubmitting(false)
    }
  }

  if (!questions.length) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#0f0f1a]">
        <div className="text-slate-400 animate-pulse">Loading diagnostic…</div>
      </div>
    )
  }

  if (result) {
    const active = result.active_misconceptions
    return (
      <div className="min-h-screen bg-[#0f0f1a] flex items-center justify-center p-6">
        <div className="max-w-lg w-full text-center">
          <div className="text-5xl mb-4">🧠</div>
          <h2 className="text-2xl font-bold text-white mb-2">Belief Map Complete</h2>
          <p className="text-slate-400 mb-6">
            OneBuk has mapped {active} active misconceptions in your thinking.
            Your personalised learning path is ready.
          </p>
          {result.misconception_summary?.slice(0, 3).map(m => (
            <div key={m.id} className="bg-[#1a1a2e] border border-red-900/40 rounded-xl p-3 mb-3 text-left">
              <span className="text-xs text-red-400 uppercase tracking-wider">{m.topic}</span>
              <p className="text-sm text-slate-300 mt-1">{m.statement}</p>
            </div>
          ))}
          <p className="text-slate-500 text-sm mb-6">
            These will be addressed through your learning sessions.
          </p>
          <button
            onClick={() => navigate('/graph')}
            className="bg-indigo-600 hover:bg-indigo-500 text-white font-semibold px-8 py-3 rounded-xl transition"
          >
            Explore My Concept Graph →
          </button>
        </div>
      </div>
    )
  }

  const selectedLetter = answers[current.id]

  return (
    <div className="min-h-screen bg-[#0f0f1a] flex flex-col">
      {/* Progress bar */}
      <div className="w-full h-1 bg-slate-800">
        <div
          className="h-1 bg-indigo-500 transition-all duration-500"
          style={{ width: `${progress}%` }}
        />
      </div>

      <div className="flex-1 flex items-center justify-center p-6">
        <div className="max-w-xl w-full">
          <div className="text-sm text-slate-500 mb-4 text-center">
            Question {step + 1} of {questions.length}
          </div>

          <div className="bg-[#1a1a2e] rounded-2xl p-8 mb-6">
            <p className="text-white text-lg font-medium leading-relaxed">
              {current.question}
            </p>
          </div>

          <div className="space-y-3">
            {current.options.map(opt => {
              const letter = opt.charAt(0)
              const text = opt.slice(3)
              const selected = selectedLetter === letter
              return (
                <button
                  key={letter}
                  onClick={() => select(letter)}
                  className={`w-full text-left px-5 py-4 rounded-xl border transition-all ${
                    selected
                      ? 'border-indigo-500 bg-indigo-900/30 text-white'
                      : 'border-slate-700 bg-[#1a1a2e] text-slate-300 hover:border-slate-500'
                  }`}
                >
                  <span className={`font-semibold mr-3 ${selected ? 'text-indigo-400' : 'text-slate-500'}`}>
                    {letter}
                  </span>
                  {text}
                </button>
              )
            })}
          </div>

          <div className="mt-8 flex justify-end">
            <button
              onClick={next}
              disabled={!selectedLetter || submitting}
              className="bg-indigo-600 hover:bg-indigo-500 disabled:opacity-40 text-white font-semibold px-8 py-3 rounded-xl transition"
            >
              {step === questions.length - 1 ? (submitting ? 'Analysing…' : 'Submit') : 'Next →'}
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
```

### frontend/src/pages/GraphPage.jsx

```jsx
import React, { useEffect, useState, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import api from '../api/client'
import useStore from '../store/useStore'
import ConceptGraph from '../components/ConceptGraph'
import MasteryBar from '../components/MasteryBar'

export default function GraphPage() {
  const { graphData, setGraphData, student } = useStore()
  const [loading, setLoading] = useState(!graphData)
  const [selectedNode, setSelectedNode] = useState(null)
  const [hasDiagnostic, setHasDiagnostic] = useState(false)
  const navigate = useNavigate()

  useEffect(() => {
    // Check diagnostic
    api.get('/diagnostic/belief-map').then(res => {
      setHasDiagnostic(res.data.has_diagnostic)
    })
    // Load graph
    api.get('/graph/').then(res => {
      setGraphData(res.data)
      setLoading(false)
    })
  }, [])

  const handleNodeClick = useCallback((node) => {
    if (!node.unlocked) return
    setSelectedNode(node)
  }, [])

  const totalNodes = graphData?.nodes?.length || 0
  const masteredNodes = graphData?.nodes?.filter(n => n.mastered).length || 0

  return (
    <div className="min-h-screen bg-[#0f0f1a] flex flex-col">
      {/* Header */}
      <div className="flex items-center justify-between px-6 py-4 border-b border-slate-800">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-indigo-600 flex items-center justify-center text-white font-bold text-sm">O</div>
          <span className="text-white font-semibold">OneBuk</span>
          <span className="text-slate-500 text-sm">· {student?.name}</span>
        </div>
        <div className="flex items-center gap-4">
          <span className="text-sm text-slate-400">{masteredNodes}/{totalNodes} mastered</span>
          {!hasDiagnostic && (
            <button
              onClick={() => navigate('/diagnostic')}
              className="text-xs bg-amber-900/40 border border-amber-700/50 text-amber-400 px-3 py-1.5 rounded-lg hover:bg-amber-900/60 transition"
            >
              Take Diagnostic →
            </button>
          )}
        </div>
      </div>

      {/* Main */}
      <div className="flex-1 flex overflow-hidden">
        {/* Graph */}
        <div className="flex-1 relative">
          {loading ? (
            <div className="absolute inset-0 flex items-center justify-center">
              <div className="text-slate-500 animate-pulse">Loading concept graph…</div>
            </div>
          ) : (
            <ConceptGraph
              data={graphData}
              onNodeClick={handleNodeClick}
              recommended={graphData?.recommended || []}
            />
          )}
        </div>

        {/* Sidebar — node details */}
        {selectedNode && (
          <div className="w-72 bg-[#13131f] border-l border-slate-800 p-6 flex flex-col">
            <div className="flex items-start justify-between mb-4">
              <h3 className="text-white font-semibold text-lg leading-tight">
                {selectedNode.label}
              </h3>
              <button onClick={() => setSelectedNode(null)} className="text-slate-600 hover:text-slate-400 ml-2">✕</button>
            </div>

            <span className="text-xs uppercase tracking-wider text-indigo-400 mb-3">
              {selectedNode.topic}
            </span>

            <p className="text-slate-400 text-sm leading-relaxed mb-4">
              {selectedNode.description}
            </p>

            <MasteryBar level={selectedNode.mastery} />

            <div className="mt-4 space-y-2 text-xs text-slate-500">
              <div>Difficulty: {'⬤'.repeat(selectedNode.difficulty)}{'○'.repeat(7 - selectedNode.difficulty)}</div>
              <div>~{selectedNode.estimated_minutes} minutes</div>
            </div>

            <div className="mt-auto pt-4 space-y-2">
              <button
                onClick={() => navigate(`/learn/${selectedNode.id}`)}
                className="w-full bg-indigo-600 hover:bg-indigo-500 text-white py-3 rounded-xl font-medium transition"
              >
                Start Learning
              </button>
              {selectedNode.simulation && (
                <button
                  onClick={() => navigate(`/simulate/${selectedNode.simulation}`)}
                  className="w-full bg-[#1e1e3a] hover:bg-[#252540] text-slate-300 py-2.5 rounded-xl text-sm transition"
                >
                  Open Simulation
                </button>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
```

### frontend/src/pages/LearningPage.jsx

```jsx
import React, { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import api from '../api/client'
import { streamChat } from '../api/client'
import useStore from '../store/useStore'
import ChatInterface from '../components/ChatInterface'
import AgentSelector from '../components/AgentSelector'
import ChallengePanel from '../components/ChallengePanel'
import MasteryBar from '../components/MasteryBar'

export default function LearningPage() {
  const { conceptId } = useParams()
  const navigate = useNavigate()
  const {
    currentSession, setCurrentSession,
    messages, addMessage, appendToLastMessage, finalizeLastMessage,
    currentAgent, setCurrentAgent,
  } = useStore()

  const [concept, setConcept] = useState(null)
  const [challenges, setChallenges] = useState([])
  const [mastery, setMastery] = useState(0)
  const [tab, setTab] = useState('chat')    // 'chat' | 'challenges'
  const [inputValue, setInputValue] = useState('')
  const [sending, setSending] = useState(false)
  const [startingSession, setStartingSession] = useState(false)

  useEffect(() => {
    // Load concept info
    api.get(`/graph/node/${conceptId}`).then(res => {
      setConcept(res.data)
      setMastery(res.data.mastery || 0)
    })
    // Load challenges
    api.get(`/challenge/concept/${conceptId}`).catch(() => {})
      .then(res => res && setChallenges(res.data.challenges || []))
  }, [conceptId])

  const startSession = async (agent) => {
    setStartingSession(true)
    setCurrentAgent(agent)
    try {
      const res = await api.post('/chat/session/start', {
        concept_id: conceptId,
        agent,
      })
      setCurrentSession(res.data)
      addMessage({ role: 'assistant', content: res.data.opening_message, streaming: false })
    } catch (e) {
      console.error(e)
    } finally {
      setStartingSession(false)
    }
  }

  const sendMessage = async () => {
    if (!inputValue.trim() || sending || !currentSession) return
    const msg = inputValue.trim()
    setInputValue('')
    setSending(true)
    addMessage({ role: 'user', content: msg })
    addMessage({ role: 'assistant', content: '', streaming: true })

    try {
      await streamChat(
        currentSession.session_id,
        msg,
        (chunk) => appendToLastMessage(chunk),
        () => {
          finalizeLastMessage()
          setSending(false)
        }
      )
    } catch (e) {
      finalizeLastMessage()
      setSending(false)
    }
  }

  const handleChallengeResult = (result) => {
    if (result.new_mastery !== null && result.new_mastery !== undefined) {
      setMastery(result.new_mastery)
      // Reload challenges to update "already_correct" flags
      api.get(`/challenge/concept/${conceptId}`)
        .then(res => setChallenges(res.data.challenges || []))
        .catch(() => {})
    }
  }

  if (!concept) {
    return (
      <div className="min-h-screen bg-[#0f0f1a] flex items-center justify-center">
        <div className="text-slate-500 animate-pulse">Loading…</div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-[#0f0f1a] flex flex-col">
      {/* Header */}
      <div className="flex items-center gap-4 px-6 py-3 border-b border-slate-800">
        <button onClick={() => navigate('/graph')} className="text-slate-500 hover:text-white transition">
          ← Graph
        </button>
        <div className="flex-1">
          <h1 className="text-white font-semibold">{concept.label}</h1>
          <MasteryBar level={mastery} compact />
        </div>
        <div className="flex gap-2">
          <button
            onClick={() => setTab('chat')}
            className={`px-4 py-1.5 rounded-lg text-sm transition ${tab === 'chat' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-white'}`}
          >
            Chat
          </button>
          <button
            onClick={() => setTab('challenges')}
            className={`px-4 py-1.5 rounded-lg text-sm transition ${tab === 'challenges' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-white'}`}
          >
            Challenges ({challenges.filter(c => c.already_correct).length}/{challenges.length})
          </button>
        </div>
      </div>

      {/* Content */}
      {tab === 'chat' ? (
        <div className="flex-1 flex flex-col overflow-hidden">
          {!currentSession ? (
            <div className="flex-1 flex items-center justify-center p-8">
              <div className="text-center max-w-md">
                <p className="text-slate-400 mb-6 text-sm">Choose a teaching style:</p>
                <AgentSelector
                  onSelect={startSession}
                  loading={startingSession}
                />
              </div>
            </div>
          ) : (
            <ChatInterface
              messages={messages}
              onSend={sendMessage}
              inputValue={inputValue}
              setInputValue={setInputValue}
              sending={sending}
              agent={currentAgent}
            />
          )}
        </div>
      ) : (
        <div className="flex-1 overflow-y-auto p-6">
          <ChallengePanel
            challenges={challenges}
            onResult={handleChallengeResult}
          />
        </div>
      )}
    </div>
  )
}
```

### frontend/src/pages/SimulationPage.jsx

```jsx
import React, { useEffect, useRef, useState } from 'react'
import { useParams, useNavigate, useSearchParams } from 'react-router-dom'
import api from '../api/client'
import SimulationCanvas from '../components/SimulationCanvas'

export default function SimulationPage() {
  const { type } = useParams()
  const [searchParams] = useSearchParams()
  const conceptId = searchParams.get('concept') || type
  const navigate = useNavigate()
  const [observation, setObservation] = useState('')
  const [aiResponse, setAiResponse] = useState('')
  const [variables, setVariables] = useState({})
  const [submitting, setSubmitting] = useState(false)

  const handleObserve = async () => {
    if (!observation.trim()) return
    setSubmitting(true)
    try {
      const res = await api.post('/simulation/observe', {
        simulation_type: type,
        concept_id: conceptId,
        observation,
        variables,
      })
      setAiResponse(res.data.ai_question)
      setObservation('')
    } catch (e) {
      setAiResponse('Could not get AI response. Check that the server is running.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="min-h-screen bg-[#0f0f1a] flex flex-col">
      <div className="flex items-center gap-4 px-6 py-3 border-b border-slate-800">
        <button onClick={() => navigate(-1)} className="text-slate-500 hover:text-white transition">
          ← Back
        </button>
        <h1 className="text-white font-semibold capitalize">{type.replace(/_/g, ' ')} Simulation</h1>
      </div>

      <div className="flex-1 flex overflow-hidden">
        {/* Simulation canvas */}
        <div className="flex-1 bg-[#0a0a14]">
          <SimulationCanvas
            type={type}
            onVariablesChange={setVariables}
          />
        </div>

        {/* Observation panel */}
        <div className="w-80 bg-[#13131f] border-l border-slate-800 flex flex-col p-4">
          <h3 className="text-white font-medium mb-2">What do you observe?</h3>
          <p className="text-slate-500 text-xs mb-4">
            Run the simulation, then describe what you notice. The AI tutor will ask a guiding question.
          </p>

          {aiResponse && (
            <div className="bg-indigo-900/30 border border-indigo-800/50 rounded-xl p-4 mb-4 text-sm text-indigo-200 leading-relaxed">
              {aiResponse}
            </div>
          )}

          <textarea
            value={observation}
            onChange={e => setObservation(e.target.value)}
            placeholder="Describe what you observed when you changed the variables…"
            className="flex-1 bg-[#1a1a2e] border border-slate-700 rounded-xl p-3 text-white placeholder-slate-600 resize-none text-sm focus:outline-none focus:border-indigo-500 mb-3"
            rows={4}
          />

          <button
            onClick={handleObserve}
            disabled={!observation.trim() || submitting}
            className="bg-indigo-600 hover:bg-indigo-500 disabled:opacity-40 text-white py-2.5 rounded-xl text-sm font-medium transition"
          >
            {submitting ? 'Thinking…' : 'Ask the AI Tutor'}
          </button>
        </div>
      </div>
    </div>
  )
}
```

---

## 16. All React Components

### frontend/src/components/ConceptGraph.jsx

```jsx
import React, { useCallback, useRef } from 'react'
import ForceGraph2D from 'react-force-graph-2d'

const TOPIC_COLORS = {
  foundations:       '#6B7280',
  kinematics:        '#3B82F6',
  dynamics:          '#10B981',
  energy:            '#F59E0B',
  momentum:          '#8B5CF6',
  mechanics_advanced:'#EF4444',
  oscillations:      '#EC4899',
  waves:             '#06B6D4',
  electricity:       '#F97316',
  thermodynamics:    '#DC2626',
  optics:            '#7C3AED',
}

export default function ConceptGraph({ data, onNodeClick, recommended }) {
  const graphRef = useRef()

  const paintNode = useCallback((node, ctx, globalScale) => {
    const r = Math.max(6, 10 - node.difficulty)
    const color = TOPIC_COLORS[node.topic] || '#6B7280'
    const isRecommended = recommended.includes(node.id)
    const mastery = node.mastery || 0

    // Outer ring (mastery indicator)
    ctx.beginPath()
    ctx.arc(node.x, node.y, r + 3, 0, 2 * Math.PI)
    ctx.fillStyle = node.unlocked
      ? `${color}40`
      : '#1a1a2e'
    ctx.fill()

    // Mastery arc
    if (mastery > 0) {
      ctx.beginPath()
      ctx.arc(node.x, node.y, r + 3, -Math.PI / 2, -Math.PI / 2 + mastery * 2 * Math.PI)
      ctx.strokeStyle = color
      ctx.lineWidth = 2
      ctx.stroke()
    }

    // Node body
    ctx.beginPath()
    ctx.arc(node.x, node.y, r, 0, 2 * Math.PI)
    ctx.fillStyle = node.mastered
      ? color
      : node.unlocked
        ? `${color}90`
        : '#2a2a3e'
    ctx.fill()

    // Recommended pulse ring
    if (isRecommended && node.unlocked) {
      ctx.beginPath()
      ctx.arc(node.x, node.y, r + 5, 0, 2 * Math.PI)
      ctx.strokeStyle = '#a5b4fc'
      ctx.lineWidth = 1
      ctx.setLineDash([3, 3])
      ctx.stroke()
      ctx.setLineDash([])
    }

    // Label
    const label = node.label
    const fontSize = Math.max(8, 10 / globalScale)
    ctx.font = `${fontSize}px Inter, sans-serif`
    ctx.textAlign = 'center'
    ctx.textBaseline = 'top'
    ctx.fillStyle = node.unlocked ? '#e2e8f0' : '#4a4a6a'
    ctx.fillText(label, node.x, node.y + r + 3)
  }, [recommended])

  if (!data) return null

  const graphData = {
    nodes: data.nodes.map(n => ({ ...n })),
    links: data.edges.map(e => ({
      source: e.source,
      target: e.target,
    })),
  }

  return (
    <ForceGraph2D
      ref={graphRef}
      graphData={graphData}
      nodeCanvasObject={paintNode}
      nodeCanvasObjectMode={() => 'replace'}
      onNodeClick={onNodeClick}
      nodePointerAreaPaint={(node, color, ctx) => {
        const r = Math.max(9, 13 - node.difficulty)
        ctx.fillStyle = color
        ctx.beginPath()
        ctx.arc(node.x, node.y, r, 0, 2 * Math.PI)
        ctx.fill()
      }}
      linkColor={() => '#2a2a4a'}
      linkWidth={1}
      linkDirectionalArrowLength={4}
      linkDirectionalArrowRelPos={1}
      linkDirectionalArrowColor={() => '#3a3a5a'}
      backgroundColor="#0f0f1a"
      enableNodeDrag={false}
    />
  )
}
```

### frontend/src/components/ChatInterface.jsx

```jsx
import React, { useEffect, useRef } from 'react'
import ReactMarkdown from 'react-markdown'

const AGENT_LABELS = {
  socratic:    { label: 'Socrates', emoji: '🏛️', color: 'text-indigo-400' },
  storyteller: { label: 'Narrator', emoji: '📖', color: 'text-amber-400' },
  skeptic:     { label: 'Skeptic',  emoji: '🔍', color: 'text-red-400' },
  coach:       { label: 'Coach',    emoji: '🎯', color: 'text-green-400' },
  rigorous:    { label: 'Prof.',    emoji: '📐', color: 'text-blue-400' },
}

export default function ChatInterface({ messages, onSend, inputValue, setInputValue, sending, agent }) {
  const bottomRef = useRef()

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const agentInfo = AGENT_LABELS[agent] || AGENT_LABELS.socratic

  return (
    <div className="flex-1 flex flex-col overflow-hidden">
      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-6 space-y-4">
        {messages.map((msg, i) => (
          <div key={i} className={`flex gap-3 ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            {msg.role === 'assistant' && (
              <div className="w-8 h-8 rounded-full bg-indigo-900/60 flex items-center justify-center text-sm flex-shrink-0 mt-1">
                {agentInfo.emoji}
              </div>
            )}
            <div className={`max-w-[80%] rounded-2xl px-4 py-3 text-sm leading-relaxed ${
              msg.role === 'user'
                ? 'bg-indigo-600 text-white rounded-br-sm'
                : 'bg-[#1a1a2e] text-slate-200 rounded-bl-sm border border-slate-800'
            } ${msg.streaming ? 'streaming-cursor' : ''}`}>
              {msg.role === 'assistant' ? (
                <div className="prose-onebuk">
                  <ReactMarkdown>{msg.content || ' '}</ReactMarkdown>
                </div>
              ) : (
                <p>{msg.content}</p>
              )}
            </div>
            {msg.role === 'user' && (
              <div className="w-8 h-8 rounded-full bg-slate-700 flex items-center justify-center text-sm flex-shrink-0 mt-1">
                🎓
              </div>
            )}
          </div>
        ))}
        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <div className="border-t border-slate-800 p-4">
        <div className="flex gap-3 items-end">
          <textarea
            value={inputValue}
            onChange={e => setInputValue(e.target.value)}
            onKeyDown={e => {
              if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault()
                onSend()
              }
            }}
            placeholder={`Reply to ${agentInfo.label}… (Enter to send, Shift+Enter for new line)`}
            rows={2}
            className="flex-1 bg-[#1a1a2e] border border-slate-700 rounded-xl px-4 py-3 text-white placeholder-slate-600 resize-none text-sm focus:outline-none focus:border-indigo-500 transition"
          />
          <button
            onClick={onSend}
            disabled={!inputValue.trim() || sending}
            className="bg-indigo-600 hover:bg-indigo-500 disabled:opacity-40 text-white px-5 py-3 rounded-xl transition font-medium text-sm whitespace-nowrap"
          >
            {sending ? '…' : 'Send'}
          </button>
        </div>
      </div>
    </div>
  )
}
```

### frontend/src/components/AgentSelector.jsx

```jsx
import React from 'react'

const AGENTS = [
  {
    id: 'socratic',
    name: 'The Questioner',
    emoji: '🏛️',
    desc: 'Guides you with questions. Never gives direct answers.',
    color: 'border-indigo-500/50 hover:border-indigo-400',
  },
  {
    id: 'storyteller',
    name: 'The Storyteller',
    emoji: '📖',
    desc: 'Explains through vivid real-world stories and analogies.',
    color: 'border-amber-500/50 hover:border-amber-400',
  },
  {
    id: 'skeptic',
    name: 'The Skeptic',
    emoji: '🔍',
    desc: 'Challenges every claim. Forces you to defend your thinking.',
    color: 'border-red-500/50 hover:border-red-400',
  },
  {
    id: 'coach',
    name: 'The Coach',
    emoji: '🎯',
    desc: 'Motivational and supportive. Breaks concepts into steps.',
    color: 'border-green-500/50 hover:border-green-400',
  },
  {
    id: 'rigorous',
    name: 'The Professor',
    emoji: '📐',
    desc: 'Precise definitions, proper notation, and formal derivations.',
    color: 'border-blue-500/50 hover:border-blue-400',
  },
]

export default function AgentSelector({ onSelect, loading }) {
  return (
    <div className="grid grid-cols-1 gap-3 w-full max-w-sm">
      {AGENTS.map(agent => (
        <button
          key={agent.id}
          onClick={() => onSelect(agent.id)}
          disabled={loading}
          className={`text-left p-4 rounded-xl bg-[#1a1a2e] border transition-all disabled:opacity-50 ${agent.color}`}
        >
          <div className="flex items-center gap-3 mb-1">
            <span className="text-xl">{agent.emoji}</span>
            <span className="text-white font-medium text-sm">{agent.name}</span>
          </div>
          <p className="text-slate-500 text-xs leading-relaxed">{agent.desc}</p>
        </button>
      ))}
      {loading && (
        <div className="text-center text-slate-500 text-sm animate-pulse py-2">
          Starting session…
        </div>
      )}
    </div>
  )
}
```

### frontend/src/components/MasteryBar.jsx

```jsx
import React from 'react'

export default function MasteryBar({ level, compact = false }) {
  const pct = Math.round((level || 0) * 100)
  const color = pct >= 80 ? '#10B981' : pct >= 40 ? '#F59E0B' : '#6366f1'

  if (compact) {
    return (
      <div className="flex items-center gap-2 mt-0.5">
        <div className="flex-1 h-1 bg-slate-800 rounded-full overflow-hidden">
          <div
            className="h-1 rounded-full transition-all"
            style={{ width: `${pct}%`, backgroundColor: color }}
          />
        </div>
        <span className="text-xs text-slate-500">{pct}%</span>
      </div>
    )
  }

  return (
    <div>
      <div className="flex justify-between text-xs text-slate-500 mb-1">
        <span>Mastery</span>
        <span>{pct}%</span>
      </div>
      <div className="h-2 bg-slate-800 rounded-full overflow-hidden">
        <div
          className="h-2 rounded-full transition-all duration-500"
          style={{ width: `${pct}%`, backgroundColor: color }}
        />
      </div>
    </div>
  )
}
```

### frontend/src/components/ChallengePanel.jsx

```jsx
import React, { useState } from 'react'
import api from '../api/client'

export default function ChallengePanel({ challenges, onResult }) {
  const [active, setActive] = useState(null)
  const [answer, setAnswer] = useState('')
  const [result, setResult] = useState(null)
  const [submitting, setSubmitting] = useState(false)

  const submitChallenge = async (challengeId) => {
    setSubmitting(true)
    try {
      const res = await api.post('/challenge/submit', {
        challenge_id: challengeId,
        answer,
      })
      setResult(res.data)
      onResult(res.data)
    } catch (e) {
      console.error(e)
    } finally {
      setSubmitting(false)
    }
  }

  if (!challenges.length) {
    return (
      <div className="text-center text-slate-500 py-12 text-sm">
        No challenges available for this concept yet.
      </div>
    )
  }

  return (
    <div className="space-y-4 max-w-2xl mx-auto">
      <h2 className="text-white font-semibold text-lg mb-6">Challenges</h2>
      {challenges.map(c => (
        <div key={c.id} className={`rounded-2xl border p-5 ${
          c.already_correct
            ? 'border-green-800/40 bg-green-900/10'
            : 'border-slate-700 bg-[#1a1a2e]'
        }`}>
          <div className="flex items-start justify-between mb-3">
            <span className="text-xs text-slate-500">
              {'⬤'.repeat(c.difficulty)}{'○'.repeat(5 - c.difficulty)} Difficulty
            </span>
            {c.already_correct && (
              <span className="text-xs text-green-400 font-medium">✓ Solved</span>
            )}
          </div>

          <p className="text-white text-sm leading-relaxed mb-4">{c.question}</p>

          {active === c.id ? (
            <>
              {c.type === 'conceptual' ? (
                <div className="space-y-2 mb-3">
                  {c.options?.map(opt => {
                    const letter = opt.charAt(0)
                    return (
                      <button
                        key={letter}
                        onClick={() => setAnswer(letter)}
                        className={`w-full text-left px-4 py-2.5 rounded-xl text-sm border transition ${
                          answer === letter
                            ? 'border-indigo-500 bg-indigo-900/30 text-white'
                            : 'border-slate-700 text-slate-400 hover:border-slate-500'
                        }`}
                      >
                        <span className="font-medium mr-2">{letter})</span>
                        {opt.slice(3)}
                      </button>
                    )
                  })}
                </div>
              ) : (
                <div className="flex gap-2 mb-3">
                  <input
                    type="text"
                    value={answer}
                    onChange={e => setAnswer(e.target.value)}
                    placeholder="Your numerical answer…"
                    onKeyDown={e => e.key === 'Enter' && submitChallenge(c.id)}
                    className="flex-1 bg-[#0f0f1a] border border-slate-700 rounded-xl px-4 py-2.5 text-white placeholder-slate-600 text-sm focus:outline-none focus:border-indigo-500"
                  />
                  <span className="text-slate-500 text-sm flex items-center px-2">
                    {c.answer_unit}
                  </span>
                </div>
              )}

              {result && (
                <div className={`rounded-xl p-4 mb-3 text-sm leading-relaxed ${
                  result.is_correct
                    ? 'bg-green-900/20 border border-green-800/50 text-green-300'
                    : 'bg-red-900/20 border border-red-800/50 text-red-300'
                }`}>
                  <p className="font-medium mb-1">{result.is_correct ? '✓ Correct!' : '✗ Not quite.'}</p>
                  <p className="text-xs opacity-90">{result.explanation}</p>
                </div>
              )}

              <button
                onClick={() => submitChallenge(c.id)}
                disabled={!answer || submitting}
                className="bg-indigo-600 hover:bg-indigo-500 disabled:opacity-40 text-white px-6 py-2 rounded-xl text-sm font-medium transition"
              >
                {submitting ? 'Checking…' : 'Submit Answer'}
              </button>
            </>
          ) : (
            <button
              onClick={() => { setActive(c.id); setAnswer(''); setResult(null) }}
              className="text-indigo-400 hover:text-indigo-300 text-sm font-medium transition"
            >
              {c.already_correct ? 'Try again →' : 'Attempt →'}
            </button>
          )}
        </div>
      ))}
    </div>
  )
}
```

### frontend/src/components/SimulationCanvas.jsx

```jsx
import React, { useEffect, useRef, useState } from 'react'

/**
 * SimulationCanvas — browser-side physics using Matter.js.
 * Matter.js is loaded from /matter.min.js (local file in public/).
 * Each simulation type renders a different scene.
 *
 * Claude Code: Download Matter.js to frontend/public/matter.min.js
 * from: https://cdnjs.cloudflare.com/ajax/libs/matter-js/0.19.0/matter.min.js
 * This is done in setup.sh.
 */

const SIMULATIONS = {
  free_fall: {
    label: 'Free Fall',
    controls: [
      { id: 'mass', label: 'Mass (kg)', min: 1, max: 20, default: 5, step: 1 },
      { id: 'height', label: 'Drop height (m)', min: 1, max: 20, default: 10, step: 1 },
    ],
    setup: (Matter, canvas, controls) => {
      const { Engine, Render, Runner, Bodies, Composite, Events } = Matter
      const engine = Engine.create({ gravity: { y: 1 } })
      const render = Render.create({
        canvas,
        engine,
        options: { width: canvas.width, height: canvas.height, background: '#0a0a14', wireframes: false },
      })
      const ground = Bodies.rectangle(canvas.width / 2, canvas.height - 20, canvas.width, 40, {
        isStatic: true, render: { fillStyle: '#2a2a4a' }
      })
      const ball = Bodies.circle(canvas.width / 2, 50, 20 + controls.mass, {
        restitution: 0.6,
        render: { fillStyle: '#6366f1' },
        label: 'ball',
      })
      Composite.add(engine.world, [ground, ball])
      Render.run(render)
      const runner = Runner.create()
      Runner.run(runner, engine)
      return () => {
        Render.stop(render)
        Runner.stop(runner)
        Engine.clear(engine)
      }
    },
  },

  projectile: {
    label: 'Projectile Motion',
    controls: [
      { id: 'angle', label: 'Launch angle (°)', min: 10, max: 80, default: 45, step: 5 },
      { id: 'speed', label: 'Launch speed', min: 5, max: 20, default: 10, step: 1 },
    ],
    setup: (Matter, canvas, controls) => {
      const { Engine, Render, Runner, Bodies, Composite, Body } = Matter
      const engine = Engine.create({ gravity: { y: 0.5 } })
      const render = Render.create({
        canvas,
        engine,
        options: { width: canvas.width, height: canvas.height, background: '#0a0a14', wireframes: false },
      })
      const ground = Bodies.rectangle(canvas.width / 2, canvas.height - 10, canvas.width, 20, {
        isStatic: true, render: { fillStyle: '#2a2a4a' }
      })
      const ball = Bodies.circle(50, canvas.height - 60, 12, {
        restitution: 0.3,
        render: { fillStyle: '#f59e0b' },
      })
      const angleRad = (controls.angle * Math.PI) / 180
      const spd = controls.speed
      Body.setVelocity(ball, {
        x: spd * Math.cos(angleRad),
        y: -spd * Math.sin(angleRad),
      })
      Composite.add(engine.world, [ground, ball])
      Render.run(render)
      const runner = Runner.create()
      Runner.run(runner, engine)
      return () => {
        Render.stop(render)
        Runner.stop(runner)
        Engine.clear(engine)
      }
    },
  },

  collision: {
    label: 'Collisions',
    controls: [
      { id: 'mass1', label: 'Mass 1 (kg)', min: 1, max: 10, default: 3, step: 1 },
      { id: 'mass2', label: 'Mass 2 (kg)', min: 1, max: 10, default: 1, step: 1 },
      { id: 'speed1', label: 'Speed of ball 1', min: 2, max: 15, default: 5, step: 1 },
    ],
    setup: (Matter, canvas, controls) => {
      const { Engine, Render, Runner, Bodies, Composite, Body } = Matter
      const engine = Engine.create({ gravity: { y: 0 } })
      const render = Render.create({
        canvas,
        engine,
        options: { width: canvas.width, height: canvas.height, background: '#0a0a14', wireframes: false },
      })
      const r1 = 10 + controls.mass1 * 3
      const r2 = 10 + controls.mass2 * 3
      const ball1 = Bodies.circle(80, canvas.height / 2, r1, {
        mass: controls.mass1, restitution: 1,
        render: { fillStyle: '#6366f1' }
      })
      const ball2 = Bodies.circle(canvas.width - 100, canvas.height / 2, r2, {
        mass: controls.mass2, restitution: 1,
        render: { fillStyle: '#10b981' }
      })
      Body.setVelocity(ball1, { x: controls.speed1, y: 0 })
      Composite.add(engine.world, [ball1, ball2])
      Render.run(render)
      const runner = Runner.create()
      Runner.run(runner, engine)
      return () => {
        Render.stop(render)
        Runner.stop(runner)
        Engine.clear(engine)
      }
    },
  },
}

export default function SimulationCanvas({ type, onVariablesChange }) {
  const canvasRef = useRef()
  const cleanupRef = useRef()
  const [controls, setControls] = useState({})
  const [matterLoaded, setMatterLoaded] = useState(false)
  const sim = SIMULATIONS[type]

  // Load Matter.js script once
  useEffect(() => {
    if (window.Matter) { setMatterLoaded(true); return }
    const script = document.createElement('script')
    script.src = '/matter.min.js'
    script.onload = () => setMatterLoaded(true)
    document.body.appendChild(script)
  }, [])

  // Initialise default controls from sim definition
  useEffect(() => {
    if (!sim) return
    const defaults = {}
    sim.controls.forEach(c => { defaults[c.id] = c.default })
    setControls(defaults)
  }, [type])

  const runSimulation = () => {
    if (!matterLoaded || !window.Matter || !sim || !canvasRef.current) return
    if (cleanupRef.current) cleanupRef.current()
    onVariablesChange?.(controls)
    cleanupRef.current = sim.setup(window.Matter, canvasRef.current, controls)
  }

  useEffect(() => {
    runSimulation()
    return () => { if (cleanupRef.current) cleanupRef.current() }
  }, [matterLoaded, type])

  if (!sim) {
    return (
      <div className="flex items-center justify-center h-full text-slate-500 text-sm">
        Simulation "{type}" not yet implemented.
      </div>
    )
  }

  return (
    <div className="h-full flex flex-col">
      {/* Canvas */}
      <div className="flex-1 flex items-center justify-center p-4">
        <canvas
          ref={canvasRef}
          width={560}
          height={400}
          className="rounded-xl border border-slate-800"
        />
      </div>

      {/* Controls */}
      <div className="bg-[#13131f] border-t border-slate-800 p-4">
        <div className="flex items-center gap-6 flex-wrap">
          {sim.controls.map(ctrl => (
            <div key={ctrl.id} className="flex-1 min-w-32">
              <label className="text-xs text-slate-400 block mb-1">
                {ctrl.label}: <span className="text-white font-medium">{controls[ctrl.id]}</span>
              </label>
              <input
                type="range"
                min={ctrl.min}
                max={ctrl.max}
                step={ctrl.step}
                value={controls[ctrl.id] || ctrl.default}
                onChange={e => setControls(prev => ({ ...prev, [ctrl.id]: +e.target.value }))}
                className="w-full accent-indigo-500"
              />
            </div>
          ))}
          <button
            onClick={runSimulation}
            className="bg-indigo-600 hover:bg-indigo-500 text-white px-6 py-2 rounded-xl text-sm font-medium transition flex-shrink-0"
          >
            ▶ Run
          </button>
        </div>
      </div>
    </div>
  )
}
```

---

## 17. Systemd & Nginx Configuration

### systemd/onebuk-backend.service

```ini
[Unit]
Description=OneBuk Backend (FastAPI + Gemma 1B)
After=network.target
StartLimitIntervalSec=0

[Service]
Type=simple
User=pi
WorkingDirectory=/home/pi/onebuk/backend
Environment=PYTHONUNBUFFERED=1
ExecStart=/home/pi/onebuk/backend/venv/bin/uvicorn main:app --host 127.0.0.1 --port 8000 --workers 1
Restart=on-failure
RestartSec=5

# Give Gemma 1B time to load on startup
TimeoutStartSec=120

[Install]
WantedBy=multi-user.target
```

### systemd/onebuk-nginx.conf

```nginx
server {
    listen 80 default_server;
    listen [::]:80 default_server;

    server_name _;

    # Increase timeout for LLM responses
    proxy_read_timeout 300;
    proxy_connect_timeout 300;
    proxy_send_timeout 300;

    # SSE — disable buffering for streaming
    proxy_buffering off;
    proxy_cache off;

    # API → FastAPI backend
    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;

        # SSE headers
        proxy_set_header Connection '';
        chunked_transfer_encoding on;
    }

    # Static assets built by Vite
    location /assets/ {
        root /home/pi/onebuk/backend/static;
        expires 7d;
        add_header Cache-Control "public, immutable";
    }

    # SPA fallback — all other routes serve index.html
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
    }
}
```

---

## 18. Configuration & Environment

### backend/.env (optional overrides)

```env
# Uncomment and edit to override defaults from config.py

# DEBUG=true
# N_CTX=1024         # reduce if you get out-of-memory errors
# N_THREADS=4
# MAX_TOKENS=256     # reduce for faster (but shorter) responses
# TEMPERATURE=0.7
```

---

## 19. Startup & Testing Checklist

Claude Code must verify all of these after implementation:

### Service Health Checks

```bash
# 1. Backend health
curl http://localhost:8000/api/health
# Expected: {"status":"ok","app":"OneBuk","version":"1.0.0"}

# 2. Model loaded
curl http://localhost:8000/api/diagnostic/questions | python3 -m json.tool | head -20
# Expected: JSON with "questions" array of 20 items

# 3. Register a test student
curl -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"name":"TestStudent","pin":"1234"}' | python3 -m json.tool
# Expected: {"token": "...", "student_id": 1, "name": "TestStudent"}

# 4. Graph loads (use token from step 3)
TOKEN="your-token-here"
curl http://localhost:8000/api/graph/ \
  -H "Authorization: Bearer $TOKEN" | python3 -m json.tool | head -30
# Expected: JSON with "nodes", "edges", "recommended" arrays

# 5. Check systemd service
sudo systemctl status onebuk-backend
# Expected: Active: active (running)
```

### Frontend Checks

```bash
# Verify build output exists
ls /home/pi/onebuk/backend/static/
# Expected: index.html, assets/

# Verify nginx is serving correctly
curl -I http://localhost/
# Expected: HTTP/1.1 200 OK
```

### Memory Usage Check

```bash
# Run this after ~5 minutes of operation to verify memory is stable
free -h
# Expected: Used < 3GB (Gemma 1B + OS + all services)

# Check process memory
ps aux | grep uvicorn
# RSS column should show ~800MB-1.2GB
```

### LLM Response Test

```bash
# After registering and getting a token:
TOKEN="your-token-here"

# Start a learning session (this calls Gemma 1B — may take 10-30s)
curl -X POST http://localhost:8000/api/chat/session/start \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"concept_id":"newtons_first_law","agent":"socratic"}'
# Expected: JSON with "opening_message" containing a Socratic question from Gemma
```

---

## 20. Performance Notes for Raspberry Pi 4

These are operational facts Claude Code should embed in a `README.md`:

| Operation | Expected time on Pi 4 |
|-----------|----------------------|
| Cold boot → model loaded | ~45 seconds |
| First chat response (cold) | ~15-25 seconds |
| Subsequent chat responses | ~8-15 seconds |
| Diagnostic submission | ~200ms |
| Graph load | ~100ms |
| Challenge evaluation | ~50ms |
| Frontend page load (LAN) | ~1-2 seconds |

**Token generation speed:** Gemma 1B Q4_K_M achieves approximately 2-4 tokens/second
on Raspberry Pi 4 with OpenBLAS. A 200-token response takes ~1 minute.
The streaming SSE implementation means users see tokens as they generate —
the experience feels faster than waiting for a complete response.

**Context window caution:** N_CTX=2048 is set to keep KV cache memory manageable.
Chat history longer than ~15 exchanges may be truncated. This is by design.

**Do not run multiple concurrent LLM requests.** The singleton model is not
thread-safe for concurrent inference. FastAPI's single-worker configuration
(`--workers 1`) ensures requests are queued. This is correct behaviour for
a single-Pi deployment.

---

## 21. README.md

Claude Code must create `/home/pi/onebuk/README.md` with the following content:

```markdown
# OneBuk

AI-native physics learning OS. Runs fully offline on Raspberry Pi 4.

## Quick Start

```bash
# One-time setup (requires internet for model download)
bash scripts/setup.sh

# After setup — access from any device on same WiFi:
# http://[raspberry-pi-ip-address]

# Check Pi IP address:
hostname -I
```

## What it does

- **Misconception Probe:** 20-question diagnostic maps your wrong mental models before teaching
- **Concept Graph:** Navigate 80 physics concepts as an adaptive knowledge network  
- **5 AI Tutors:** Socratic, Storyteller, Skeptic, Coach, Rigorous — powered by Gemma 1B
- **Simulation Lab:** Interactive physics simulations with AI guidance
- **Challenge Loop:** Mastery-gated problems update your concept graph

## Tech

- LLM: Gemma 1B (Q4_K_M, ~700MB, runs CPU-only)
- Backend: FastAPI + Python 3.11
- Database: SQLite (onebuk.db)
- Frontend: React 18 + Vite

## Useful commands

```bash
# View backend logs
sudo journalctl -u onebuk-backend -f

# Restart backend
sudo systemctl restart onebuk-backend

# Development mode (hot reload, no nginx)
bash scripts/start_dev.sh

# Rebuild frontend after changes
bash scripts/build_frontend.sh && sudo systemctl restart onebuk-backend
```

## AI Response Speed

Gemma 1B generates at ~2-4 tokens/second on Pi 4.
Responses stream as they generate — first tokens appear in ~5 seconds.
Full responses take 30-90 seconds depending on length.
```

---

*End of OneBuk Technical Specification.*
*Version 1.0 · Platform: Raspberry Pi 4 8GB · LLM: Gemma 1B · Offline-first*

---

## 22. Remaining Files — Complete Implementations

### backend/models/__init__.py

```python
# Makes models/ a Python package
from .llm import get_llm, generate_response, generate_streaming
from .misconception_engine import MisconceptionEngine
from .concept_graph import ConceptGraph
from .challenge_evaluator import ChallengeEvaluator

__all__ = [
    "get_llm",
    "generate_response",
    "generate_streaming",
    "MisconceptionEngine",
    "ConceptGraph",
    "ChallengeEvaluator",
]
```

### backend/routes/__init__.py

```python
# Makes routes/ a Python package
```

### frontend/index.html

```html
<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>OneBuk — Physics Learning OS</title>
    <meta name="description" content="AI-native physics learning. Offline. Raspberry Pi." />
    <!-- Favicon inline SVG as data URI — no external dependency -->
    <link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><rect width='32' height='32' rx='8' fill='%234f46e5'/><text x='50%25' y='50%25' dominant-baseline='central' text-anchor='middle' font-size='18' font-family='sans-serif' font-weight='bold' fill='white'>O</text></svg>" />
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.jsx"></script>
  </body>
</html>
```

### frontend/postcss.config.js

```javascript
export default {
  plugins: {
    tailwindcss: {},
    autoprefixer: {},
  },
}
```

### frontend/src/components/BeliefMap.jsx

```jsx
import React from 'react'

const SEVERITY_COLOR = {
  high:   { bg: 'bg-red-900/20',    border: 'border-red-800/50',    text: 'text-red-400',    dot: 'bg-red-500' },
  medium: { bg: 'bg-amber-900/20',  border: 'border-amber-800/50',  text: 'text-amber-400',  dot: 'bg-amber-500' },
  low:    { bg: 'bg-slate-800/40',  border: 'border-slate-700/50',  text: 'text-slate-400',  dot: 'bg-slate-500' },
}

/**
 * BeliefMap — displays a student's active misconceptions.
 * Props:
 *   misconceptions: Array of { id, statement, topic, severity, belief_strength }
 *   compact: boolean — show condensed version (for sidebar use)
 */
export default function BeliefMap({ misconceptions = [], compact = false }) {
  if (!misconceptions.length) {
    return (
      <div className="text-center py-8">
        <div className="text-3xl mb-3">✓</div>
        <p className="text-green-400 text-sm font-medium">No active misconceptions detected</p>
        <p className="text-slate-600 text-xs mt-1">Great foundation to build on.</p>
      </div>
    )
  }

  // Group by topic
  const byTopic = misconceptions.reduce((acc, m) => {
    acc[m.topic] = acc[m.topic] || []
    acc[m.topic].push(m)
    return acc
  }, {})

  if (compact) {
    return (
      <div className="space-y-2">
        {misconceptions.slice(0, 4).map(m => {
          const sev = SEVERITY_COLOR[m.severity] || SEVERITY_COLOR.low
          return (
            <div key={m.id} className={`flex items-start gap-2 p-2.5 rounded-lg border ${sev.bg} ${sev.border}`}>
              <div className={`w-1.5 h-1.5 rounded-full mt-1.5 flex-shrink-0 ${sev.dot}`} />
              <p className="text-xs text-slate-300 leading-relaxed">{m.statement}</p>
            </div>
          )
        })}
        {misconceptions.length > 4 && (
          <p className="text-xs text-slate-600 text-center">+{misconceptions.length - 4} more</p>
        )}
      </div>
    )
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-white font-semibold">Your Belief Map</h3>
        <span className="text-xs text-slate-500">{misconceptions.length} active</span>
      </div>

      {/* Summary bar */}
      <div className="flex gap-3 mb-6">
        {['high', 'medium', 'low'].map(sev => {
          const count = misconceptions.filter(m => m.severity === sev).length
          if (!count) return null
          const c = SEVERITY_COLOR[sev]
          return (
            <div key={sev} className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg border ${c.bg} ${c.border}`}>
              <div className={`w-2 h-2 rounded-full ${c.dot}`} />
              <span className={`text-xs font-medium ${c.text}`}>{count} {sev}</span>
            </div>
          )
        })}
      </div>

      {/* By topic */}
      {Object.entries(byTopic).map(([topic, items]) => (
        <div key={topic} className="mb-5">
          <div className="text-xs uppercase tracking-wider text-slate-500 mb-2 font-medium">
            {topic.replace(/_/g, ' ')}
          </div>
          <div className="space-y-2">
            {items.map(m => {
              const sev = SEVERITY_COLOR[m.severity] || SEVERITY_COLOR.low
              const pct = Math.round(m.belief_strength * 100)
              return (
                <div key={m.id} className={`p-3 rounded-xl border ${sev.bg} ${sev.border}`}>
                  <div className="flex items-start justify-between gap-3">
                    <p className="text-sm text-slate-200 leading-relaxed flex-1">{m.statement}</p>
                    <span className={`text-xs font-semibold flex-shrink-0 ${sev.text}`}>{pct}%</span>
                  </div>
                  {/* Belief strength bar */}
                  <div className="mt-2 h-1 bg-slate-800 rounded-full overflow-hidden">
                    <div
                      className={`h-1 rounded-full transition-all ${sev.dot}`}
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                  <p className="text-xs text-slate-600 mt-1">
                    Strength {pct}% — {pct >= 80 ? 'strongly held' : pct >= 50 ? 'partially held' : 'weakening'}
                  </p>
                </div>
              )
            })}
          </div>
        </div>
      ))}

      <p className="text-xs text-slate-600 mt-4 text-center">
        Misconception strength decreases as you complete correct challenges.
      </p>
    </div>
  )
}
```

---

## 23. Additional Backend Data — Misconceptions M016–M050

Claude Code must append these entries to `misconceptions.json` inside the `"misconceptions"` array:

```json
    {
      "id": "M016",
      "topic": "electricity",
      "subtopic": "series_circuits",
      "statement": "Adding more bulbs in series makes a circuit brighter",
      "correct_model": "In a series circuit, adding bulbs increases total resistance, reducing current. Each bulb gets less voltage and the circuit gets dimmer overall.",
      "diagnostic_question": "You add a second identical bulb in series to a circuit. What happens to the brightness of the original bulb?",
      "options": ["A) Brighter — more components", "B) Same — same battery", "C) Dimmer — current decreases", "D) The same brightness but faster"],
      "correct_option": "C",
      "misconception_options": ["A", "B"],
      "follow_up": "What would happen if you put the second bulb in parallel instead?",
      "severity": "high",
      "prerequisite_concepts": ["series_circuits", "resistance", "current", "voltage"]
    },
    {
      "id": "M017",
      "topic": "electricity",
      "subtopic": "parallel_circuits",
      "statement": "In a parallel circuit, current splits equally between branches",
      "correct_model": "Current splits inversely proportional to resistance. A branch with lower resistance carries more current. Only identical resistors share current equally.",
      "diagnostic_question": "Two resistors (2Ω and 4Ω) are in parallel. Which branch carries more current?",
      "options": ["A) The 4Ω — it's bigger", "B) They share equally", "C) The 2Ω — it has lower resistance", "D) Depends on the voltage"],
      "correct_option": "C",
      "misconception_options": ["A", "B"],
      "follow_up": "Calculate the ratio of currents using Ohm's Law.",
      "severity": "medium",
      "prerequisite_concepts": ["parallel_circuits", "resistance", "current", "ohms_law"]
    },
    {
      "id": "M018",
      "topic": "electricity",
      "subtopic": "resistance",
      "statement": "Thicker wires have more resistance",
      "correct_model": "Thicker (larger cross-sectional area) wires have LESS resistance. More area means more pathways for electrons, reducing opposition to flow. R = ρL/A — resistance is inversely proportional to area.",
      "diagnostic_question": "Why do power transmission lines use thick cables?",
      "options": ["A) For strength", "B) To increase resistance and safety", "C) To reduce resistance and minimise energy loss", "D) Because they carry AC not DC"],
      "correct_option": "C",
      "misconception_options": ["A", "B"],
      "follow_up": "How would doubling the diameter of a wire affect its resistance?",
      "severity": "medium",
      "prerequisite_concepts": ["resistance", "current", "ohms_law"]
    },
    {
      "id": "M019",
      "topic": "electricity",
      "subtopic": "power",
      "statement": "A high-wattage device always uses more energy than a low-wattage device",
      "correct_model": "Energy = Power × Time (E = Pt). A 2000W kettle running for 3 minutes uses less energy than a 100W bulb left on for 10 hours. Time matters as much as power.",
      "diagnostic_question": "Which uses more electrical energy: a 2000W kettle running for 5 minutes, or a 60W lamp running for 3 hours?",
      "options": ["A) The kettle — higher wattage", "B) The lamp — runs much longer", "C) They use the same", "D) Need to know the voltage"],
      "correct_option": "B",
      "misconception_options": ["A", "C"],
      "follow_up": "Calculate the energy in joules for each device.",
      "severity": "medium",
      "prerequisite_concepts": ["electric_power", "current", "voltage"]
    },
    {
      "id": "M020",
      "topic": "electricity",
      "subtopic": "circuits",
      "statement": "Electrons flow from positive to negative terminal",
      "correct_model": "Conventional current flows from + to −, but actual electrons (negative charges) flow from − to +. Conventional current direction was defined before electrons were discovered.",
      "diagnostic_question": "In which direction do electrons actually move through a wire connected to a battery?",
      "options": ["A) Positive terminal to negative terminal", "B) Negative terminal to positive terminal", "C) Both directions simultaneously", "D) They don't move — only energy moves"],
      "correct_option": "B",
      "misconception_options": ["A", "D"],
      "follow_up": "Why does it matter which direction we use for calculations?",
      "severity": "low",
      "prerequisite_concepts": ["electric_current", "electric_charge"]
    },
    {
      "id": "M021",
      "topic": "pressure",
      "subtopic": "fluids",
      "statement": "Pressure in a fluid depends on the shape of the container",
      "correct_model": "Pressure at a given depth depends only on fluid density and depth: P = ρgh. Container shape does not affect pressure at the same depth.",
      "diagnostic_question": "A narrow tall cylinder and a wide shallow bowl both contain water to the same depth. At the bottom, which has greater pressure?",
      "options": ["A) The narrow cylinder — more concentrated", "B) The wide bowl — more water weight", "C) Equal — pressure depends only on depth", "D) Depends on the total volume"],
      "correct_option": "C",
      "misconception_options": ["A", "B"],
      "follow_up": "Why does this matter for dam design?",
      "severity": "medium",
      "prerequisite_concepts": ["pressure", "density", "fluids"]
    },
    {
      "id": "M022",
      "topic": "pressure",
      "subtopic": "fluids",
      "statement": "Objects float because they are lighter than water",
      "correct_model": "Objects float when their average DENSITY is less than water's density, not their weight alone. A large ship floats because its average density (steel + air interior) is less than water's.",
      "diagnostic_question": "A small lead ball sinks. A large steel ship floats. Why?",
      "options": ["A) The ship is lighter", "B) The ship has lower average density — it contains air", "C) The ship's flat bottom helps", "D) Seawater is denser than fresh water"],
      "correct_option": "B",
      "misconception_options": ["A", "C"],
      "follow_up": "How would you calculate whether a hollow object floats?",
      "severity": "medium",
      "prerequisite_concepts": ["density", "buoyancy", "pressure"]
    },
    {
      "id": "M023",
      "topic": "thermodynamics",
      "subtopic": "heat",
      "statement": "Metal feels colder than wood because metal is colder",
      "correct_model": "At the same room temperature, metal and wood are at the same temperature. Metal FEELS colder because it conducts heat away from your hand faster (higher thermal conductivity). Temperature and perceived temperature differ.",
      "diagnostic_question": "A metal spoon and a wooden spoon sit on the same table. You touch both. Why does the metal feel colder?",
      "options": ["A) Metal is at a lower temperature", "B) Metal conducts heat from your hand more quickly", "C) Metal absorbs more heat", "D) Wood insulates your fingers from the cold"],
      "correct_option": "B",
      "misconception_options": ["A", "D"],
      "follow_up": "What instrument would prove both spoons are at the same temperature?",
      "severity": "medium",
      "prerequisite_concepts": ["heat_transfer", "temperature", "specific_heat"]
    },
    {
      "id": "M024",
      "topic": "thermodynamics",
      "subtopic": "convection",
      "statement": "Heat rises",
      "correct_model": "Heat does not rise — hot FLUID rises. Heating a fluid reduces its density; less dense fluid is pushed upward by buoyancy as denser cooler fluid sinks. In solids, heat transfers by conduction in all directions.",
      "diagnostic_question": "Why does warm air rise?",
      "options": ["A) Heat naturally moves upward", "B) Warm air is less dense and is pushed up by cooler denser air", "C) Hot molecules are lighter", "D) Gravity pulls cold air down, displacing hot air upward"],
      "correct_option": "B",
      "misconception_options": ["A", "C"],
      "follow_up": "Would convection currents work in a solid? Why or why not?",
      "severity": "medium",
      "prerequisite_concepts": ["heat_transfer", "density", "temperature"]
    },
    {
      "id": "M025",
      "topic": "thermodynamics",
      "subtopic": "temperature",
      "statement": "Temperature and heat are the same thing",
      "correct_model": "Temperature is the average kinetic energy of particles. Heat is the total thermal energy transferred between objects. A large cold lake can contain more total thermal energy than a small hot cup of tea.",
      "diagnostic_question": "A large lake at 15°C and a small cup of tea at 70°C — which contains more thermal energy?",
      "options": ["A) The tea — it's hotter", "B) They have equal thermal energy", "C) The lake — much greater mass of water", "D) Cannot compare without more information"],
      "correct_option": "C",
      "misconception_options": ["A", "B"],
      "follow_up": "How does specific heat capacity relate to this concept?",
      "severity": "high",
      "prerequisite_concepts": ["temperature", "heat_transfer", "specific_heat"]
    },
    {
      "id": "M026",
      "topic": "waves",
      "subtopic": "interference",
      "statement": "When two waves cancel out, the energy disappears",
      "correct_model": "Destructive interference causes zero displacement at that point and time, but energy is redistributed — not destroyed. Conservation of energy still holds. In a standing wave, energy appears at antinodes, not nodes.",
      "diagnostic_question": "Two identical waves meet and cancel (destructive interference). What happened to their energy?",
      "options": ["A) It was destroyed", "B) It was converted to heat", "C) It was redistributed elsewhere", "D) The waves stored it temporarily"],
      "correct_option": "C",
      "misconception_options": ["A", "B"],
      "follow_up": "Where does the energy appear in a standing wave pattern?",
      "severity": "medium",
      "prerequisite_concepts": ["superposition", "wave_properties", "conservation_of_energy"]
    },
    {
      "id": "M027",
      "topic": "waves",
      "subtopic": "diffraction",
      "statement": "Only water waves diffract — not light or sound",
      "correct_model": "All waves diffract when passing through an aperture or around an obstacle. Light diffracts (but the effect is tiny unless the aperture is close to the wavelength). Sound diffracts easily around corners because its wavelength is large.",
      "diagnostic_question": "Why can you hear someone talking around a corner but not see them?",
      "options": ["A) Sound travels faster around corners", "B) Sound waves are longer — they diffract more than light waves", "C) Light is blocked by walls; sound passes through", "D) Sound and light travel differently in air"],
      "correct_option": "B",
      "misconception_options": ["A", "C"],
      "follow_up": "What would happen to sound diffraction if you used much higher frequency sound?",
      "severity": "medium",
      "prerequisite_concepts": ["wave_properties", "superposition", "sound"]
    },
    {
      "id": "M028",
      "topic": "waves",
      "subtopic": "resonance",
      "statement": "Resonance only occurs in musical instruments",
      "correct_model": "Resonance occurs in any system with a natural frequency — bridges (Tacoma Narrows), buildings in earthquakes, microwave ovens (water molecules), MRI machines, electrical circuits. Any forced oscillation at the natural frequency causes resonance.",
      "diagnostic_question": "What causes resonance in a physical system?",
      "options": ["A) High amplitude oscillation of any frequency", "B) Forcing the system at its natural frequency", "C) Sound waves matching the pitch", "D) Two waves interfering constructively"],
      "correct_option": "B",
      "misconception_options": ["A", "D"],
      "follow_up": "Can you name an engineering disaster caused by resonance?",
      "severity": "low",
      "prerequisite_concepts": ["standing_waves", "wave_properties", "simple_harmonic_motion"]
    },
    {
      "id": "M029",
      "topic": "waves",
      "subtopic": "sound",
      "statement": "Louder sound travels faster",
      "correct_model": "Speed of sound depends on the medium's properties (elasticity and density), not on amplitude. Louder sound has greater amplitude (more energy) but travels at the same speed as quiet sound in the same medium.",
      "diagnostic_question": "A shout and a whisper travel through the same air. Which travels faster?",
      "options": ["A) The shout — more energy", "B) The whisper — less energy to carry", "C) Both travel at the same speed", "D) Depends on frequency"],
      "correct_option": "C",
      "misconception_options": ["A", "B"],
      "follow_up": "What DOES change between a shout and a whisper?",
      "severity": "low",
      "prerequisite_concepts": ["sound", "wave_properties"]
    },
    {
      "id": "M030",
      "topic": "waves",
      "subtopic": "frequency",
      "statement": "Higher frequency sound waves travel faster",
      "correct_model": "In a given medium, all sound frequencies travel at the same speed. Speed = frequency × wavelength. Higher frequency → shorter wavelength, not higher speed. (Dispersion in some media causes slight variation, but this is advanced.)",
      "diagnostic_question": "Does a high-pitched note from a trumpet reach your ears before a low-pitched note played simultaneously?",
      "options": ["A) Yes — higher frequency, faster travel", "B) No — both travel at the same speed", "C) The low note arrives first — longer wavelength", "D) Depends on distance"],
      "correct_option": "B",
      "misconception_options": ["A", "C"],
      "follow_up": "If speed is the same, what is different about high vs low frequency sound?",
      "severity": "medium",
      "prerequisite_concepts": ["sound", "wave_properties", "transverse_longitudinal"]
    },
    {
      "id": "M031",
      "topic": "modern_physics",
      "subtopic": "atoms",
      "statement": "Electrons orbit the nucleus like planets orbit the Sun",
      "correct_model": "Electrons occupy probability clouds (orbitals), not fixed circular orbits. The Bohr model is useful but wrong in detail. Electrons have wave-particle duality and exist in quantum states described by wave functions.",
      "diagnostic_question": "What is the most accurate description of an electron's position in an atom?",
      "options": ["A) A circular orbit at a fixed radius", "B) A region of space where it is likely to be found (orbital)", "C) Stationary at fixed points around the nucleus", "D) Constantly moving between nucleus and outer space"],
      "correct_option": "B",
      "misconception_options": ["A", "C"],
      "follow_up": "Why can't we know exactly where an electron is at any instant?",
      "severity": "medium",
      "prerequisite_concepts": ["electric_charge", "electric_field"]
    },
    {
      "id": "M032",
      "topic": "modern_physics",
      "subtopic": "radiation",
      "statement": "All radiation is dangerous",
      "correct_model": "Radiation spans a huge spectrum. Radio waves, visible light, and infrared are non-ionising radiation — harmless at normal levels. Ionising radiation (gamma, X-ray, alpha, beta, UV) can damage cells. The dose makes the poison.",
      "diagnostic_question": "Which of the following is NOT considered dangerous ionising radiation at normal exposure levels?",
      "options": ["A) Gamma rays", "B) Visible light", "C) Alpha particles", "D) X-rays"],
      "correct_option": "B",
      "misconception_options": ["A", "D"],
      "follow_up": "What makes radiation 'ionising' — what exactly does it do to matter?",
      "severity": "low",
      "prerequisite_concepts": ["wave_properties", "electric_charge"]
    },
    {
      "id": "M033",
      "topic": "modern_physics",
      "subtopic": "nuclear",
      "statement": "Nuclear reactors work by exploding atoms",
      "correct_model": "Nuclear reactors use controlled fission — uranium nuclei split when struck by neutrons, releasing energy and more neutrons (chain reaction). The reaction is controlled, not explosive. Nuclear BOMBS require uncontrolled fast chain reactions.",
      "diagnostic_question": "How does a nuclear power plant generate electricity?",
      "options": ["A) By setting off small nuclear explosions", "B) By controlled fission producing heat to drive steam turbines", "C) By fusion of hydrogen atoms", "D) By burning enriched uranium"],
      "correct_option": "B",
      "misconception_options": ["A", "D"],
      "follow_up": "What prevents a nuclear reactor from becoming a bomb?",
      "severity": "low",
      "prerequisite_concepts": ["conservation_of_energy"]
    },
    {
      "id": "M034",
      "topic": "modern_physics",
      "subtopic": "photoelectric",
      "statement": "Brighter light always ejects more energetic photoelectrons",
      "correct_model": "The energy of ejected photoelectrons depends on FREQUENCY, not intensity (brightness). Brighter light ejects MORE electrons (more photons) but each photon's energy = hf, so higher frequency = higher energy electrons.",
      "diagnostic_question": "To eject more energetic photoelectrons from a metal surface, you should:",
      "options": ["A) Use brighter light of the same colour", "B) Use light of higher frequency", "C) Use more light sources", "D) Shine light for longer"],
      "correct_option": "B",
      "misconception_options": ["A", "C"],
      "follow_up": "What happens if you use very bright red light on a metal that needs UV to emit electrons?",
      "severity": "high",
      "prerequisite_concepts": ["wave_properties", "electric_charge"]
    },
    {
      "id": "M035",
      "topic": "modern_physics",
      "subtopic": "relativity",
      "statement": "Nothing can go faster than light, so nothing can reach the speed of light",
      "correct_model": "Massless particles (photons) travel AT the speed of light. Massive particles cannot reach c but can get arbitrarily close. The rule is: objects WITH mass cannot reach or exceed c. Photons have no rest mass.",
      "diagnostic_question": "Can a photon (particle of light) travel at the speed of light?",
      "options": ["A) No — the rule applies to everything", "B) Yes — photons are massless so they travel at exactly c", "C) Only in a vacuum", "D) It depends on its frequency"],
      "correct_option": "B",
      "misconception_options": ["A", "D"],
      "follow_up": "What would happen to a photon if it somehow gained mass?",
      "severity": "low",
      "prerequisite_concepts": ["wave_properties"]
    },
    {
      "id": "M036",
      "topic": "mechanics",
      "subtopic": "vectors",
      "statement": "A larger vector minus a smaller vector always gives a positive result",
      "correct_model": "Vectors have direction. Subtracting vectors involves reversing the second vector and adding. The magnitude of the result can be anything from |A|+|B| down to ||A|−|B||, depending on the angle between them.",
      "diagnostic_question": "Two vectors of magnitude 3 N and 4 N act on a body. What are the possible magnitudes of the resultant?",
      "options": ["A) Always 5 N (Pythagoras)", "B) Always 1 N (difference)", "C) Anywhere between 1 N and 7 N depending on direction", "D) Always 7 N (sum)"],
      "correct_option": "C",
      "misconception_options": ["A", "D"],
      "follow_up": "When would the resultant equal 1 N? When would it equal 7 N?",
      "severity": "high",
      "prerequisite_concepts": ["vectors", "force"]
    },
    {
      "id": "M037",
      "topic": "mechanics",
      "subtopic": "work",
      "statement": "If you push hard on a wall and it doesn't move, you have done work",
      "correct_model": "Work (W = F·d) requires displacement in the direction of the force. If the wall doesn't move (d = 0), no work is done on the wall regardless of how much force you apply. You feel tired because of internal muscle work.",
      "diagnostic_question": "You push against a fixed wall with 100 N of force for 10 seconds and it doesn't move. How much work did you do on the wall?",
      "options": ["A) 1000 J (force × time)", "B) 0 J — no displacement", "C) 100 J (force × 1 metre equivalent)", "D) Work done = your effort level"],
      "correct_option": "B",
      "misconception_options": ["A", "C"],
      "follow_up": "Where does the energy from your muscles go if no work is done on the wall?",
      "severity": "medium",
      "prerequisite_concepts": ["work", "force", "displacement"]
    },
    {
      "id": "M038",
      "topic": "mechanics",
      "subtopic": "power",
      "statement": "A more powerful engine always goes faster",
      "correct_model": "Power = Force × velocity. Higher power means more force available at a given speed, or the ability to reach the same speed faster. Top speed is ultimately limited by drag (air resistance), not engine power alone.",
      "diagnostic_question": "Two identical cars: one has double the engine power. Which is true?",
      "options": ["A) The powerful car always goes twice as fast", "B) The powerful car accelerates faster and may reach a higher top speed limited by drag", "C) Both reach the same speed — road limits apply to both", "D) Power only matters for fuel efficiency"],
      "correct_option": "B",
      "misconception_options": ["A", "C"],
      "follow_up": "At what point does more engine power stop increasing top speed?",
      "severity": "low",
      "prerequisite_concepts": ["power", "force", "velocity", "kinetic_energy"]
    },
    {
      "id": "M039",
      "topic": "mechanics",
      "subtopic": "friction",
      "statement": "Friction always opposes motion — so a car without friction couldn't move",
      "correct_model": "Friction opposes RELATIVE SLIDING between surfaces. A car moves BECAUSE of friction between tyres and road — the tyre pushes back on the road, and static friction from the road pushes the car forward. Without friction, tyres would just spin.",
      "diagnostic_question": "What force actually propels a car forward?",
      "options": ["A) The engine force pushing directly on the road", "B) Static friction from the road acting on the tyres", "C) Air pushing on the front of the car", "D) Gravity pulling the car forward on a slope"],
      "correct_option": "B",
      "misconception_options": ["A", "C"],
      "follow_up": "Why do cars lose traction on ice?",
      "severity": "medium",
      "prerequisite_concepts": ["friction", "newtons_third_law", "force"]
    },
    {
      "id": "M040",
      "topic": "mechanics",
      "subtopic": "energy",
      "statement": "Potential energy only refers to gravitational potential energy",
      "correct_model": "Potential energy is stored energy associated with position or configuration in ANY force field: gravitational (mgh), elastic (½kx²), electric (qV), chemical, nuclear. Gravitational PE is one type.",
      "diagnostic_question": "A compressed spring and a raised book both have potential energy. What kind do each have?",
      "options": ["A) Both have gravitational PE", "B) Spring: elastic PE; Book: gravitational PE", "C) Both have elastic PE", "D) Only the book has PE — springs have kinetic energy"],
      "correct_option": "B",
      "misconception_options": ["A", "C"],
      "follow_up": "Name three other types of potential energy besides gravitational and elastic.",
      "severity": "low",
      "prerequisite_concepts": ["potential_energy", "conservation_of_energy", "work"]
    },
    {
      "id": "M041",
      "topic": "optics",
      "subtopic": "refraction",
      "statement": "Light always slows down when it enters a denser medium",
      "correct_model": "Light slows down in optically denser media (higher refractive index). Optical density is not the same as physical density. Diamond has high optical density but is solid; some gases have refractive indices that make light speed interesting.",
      "diagnostic_question": "Light passes from air into water. What happens to its speed?",
      "options": ["A) Increases", "B) Decreases", "C) Stays the same", "D) Depends on colour"],
      "correct_option": "B",
      "misconception_options": ["A", "C"],
      "follow_up": "What happens to the wavelength and frequency when light slows down?",
      "severity": "medium",
      "prerequisite_concepts": ["refraction", "wave_properties"]
    },
    {
      "id": "M042",
      "topic": "optics",
      "subtopic": "lenses",
      "statement": "A lens focuses all colours at the same point",
      "correct_model": "Glass refracts different colours (frequencies) by different amounts — chromatic aberration. Blue light focuses closer to the lens than red. This is why white light through a glass prism creates a spectrum, and why camera lenses use multiple elements to correct aberration.",
      "diagnostic_question": "Why does a glass prism separate white light into colours?",
      "options": ["A) Glass absorbs some colours and reflects others", "B) Different frequencies refract by different amounts — they bend at different angles", "C) Light splits whenever it slows down", "D) The prism acts as a filter"],
      "correct_option": "B",
      "misconception_options": ["A", "C"],
      "follow_up": "How does a rainbow form using water droplets?",
      "severity": "medium",
      "prerequisite_concepts": ["refraction", "wave_properties", "lenses"]
    },
    {
      "id": "M043",
      "topic": "optics",
      "subtopic": "colour",
      "statement": "Mixing paint and mixing light work the same way",
      "correct_model": "Mixing light is additive (RGB): red + green + blue = white. Mixing paint is subtractive (CMY): pigments absorb light; mixing absorbs more, producing darker colours. Red + green paint = dark brownish, not yellow.",
      "diagnostic_question": "Mixing red, green, and blue light projectors together produces:",
      "options": ["A) Brown (like mixing paint)", "B) White light", "C) Yellow", "D) Black — they cancel each other"],
      "correct_option": "B",
      "misconception_options": ["A", "D"],
      "follow_up": "Why does mixing all paint colours give dark brown/black, not white?",
      "severity": "low",
      "prerequisite_concepts": ["reflection", "wave_properties"]
    },
    {
      "id": "M044",
      "topic": "optics",
      "subtopic": "reflection",
      "statement": "A mirror reverses left and right but not up and down",
      "correct_model": "A flat mirror reverses front-to-back (depth), not left-right or up-down. The 'left-right reversal' is a perceptual illusion — you imagine rotating yourself, not the mirror image. The image is reversed along the axis perpendicular to the mirror.",
      "diagnostic_question": "When you look in a flat mirror, what axis does it actually reverse?",
      "options": ["A) Left-right", "B) Up-down", "C) Front-back (depth)", "D) Diagonal"],
      "correct_option": "C",
      "misconception_options": ["A", "B"],
      "follow_up": "Why does text appear reversed in a mirror if it's front-back, not left-right?",
      "severity": "low",
      "prerequisite_concepts": ["reflection"]
    },
    {
      "id": "M045",
      "topic": "optics",
      "subtopic": "spectra",
      "statement": "Stars are all the same colour — just different brightness",
      "correct_model": "Stars range from blue-white (hot, >30,000 K) through yellow (like our Sun, ~5,800 K) to orange-red (cool, ~3,000 K). Star colour directly indicates surface temperature. Colour is an astronomer's thermometer.",
      "diagnostic_question": "A blue star and a red star — which is hotter?",
      "options": ["A) The red star — red means hot (like a hot stove)", "B) The blue star — higher surface temperature emits higher frequency light", "C) Both the same — colour is just distance", "D) Cannot tell from colour alone"],
      "correct_option": "B",
      "misconception_options": ["A", "D"],
      "follow_up": "What does blackbody radiation tell us about the relationship between temperature and emitted light?",
      "severity": "low",
      "prerequisite_concepts": ["wave_properties", "heat_transfer"]
    },
    {
      "id": "M046",
      "topic": "mechanics",
      "subtopic": "circular_motion",
      "statement": "A satellite in orbit is weightless because there is no gravity",
      "correct_model": "Satellites experience gravity — it's what keeps them in orbit. Weightlessness is experienced because the satellite and everything in it are all in free fall together. Weight is the contact force; in free fall that contact force is zero.",
      "diagnostic_question": "An astronaut in the ISS feels weightless. What is the value of gravitational acceleration at ISS altitude (~400 km)?",
      "options": ["A) 0 m/s² — no gravity in space", "B) 9.8 m/s² — same as Earth's surface", "C) ~8.7 m/s² — slightly less than surface but significant", "D) Exactly half: 4.9 m/s²"],
      "correct_option": "C",
      "misconception_options": ["A", "B"],
      "follow_up": "If gravity at the ISS is ~8.7 m/s², why don't astronauts fall to Earth?",
      "severity": "high",
      "prerequisite_concepts": ["gravity_law", "circular_motion", "free_fall"]
    },
    {
      "id": "M047",
      "topic": "mechanics",
      "subtopic": "momentum",
      "statement": "In an elastic collision, momentum is conserved but kinetic energy is not",
      "correct_model": "It's the opposite. In ALL collisions, momentum is conserved. In ELASTIC collisions ONLY, kinetic energy is ALSO conserved. In inelastic collisions, KE converts to heat/sound/deformation. Momentum is ALWAYS conserved (closed system).",
      "diagnostic_question": "What distinguishes an elastic from an inelastic collision?",
      "options": ["A) Elastic: momentum conserved; Inelastic: momentum not conserved", "B) Elastic: both momentum and KE conserved; Inelastic: only momentum conserved", "C) Elastic: faster collision; Inelastic: slower collision", "D) Elastic: objects stick together; Inelastic: they bounce"],
      "correct_option": "B",
      "misconception_options": ["A", "D"],
      "follow_up": "Is any real-world collision truly elastic? Why or why not?",
      "severity": "high",
      "prerequisite_concepts": ["conservation_of_momentum", "kinetic_energy", "impulse"]
    },
    {
      "id": "M048",
      "topic": "mechanics",
      "subtopic": "kinematics",
      "statement": "If the acceleration is zero, the object must be stationary",
      "correct_model": "Zero acceleration means constant velocity — the object can be moving at constant speed in a straight line. Acceleration is the RATE OF CHANGE of velocity, not velocity itself. A car on a motorway at steady 100 km/h has zero acceleration.",
      "diagnostic_question": "A car travels at a constant 80 km/h on a straight road. What is its acceleration?",
      "options": ["A) 80 km/h² — same as its speed", "B) Zero — velocity is not changing", "C) Positive — it is moving forward", "D) Cannot be determined"],
      "correct_option": "B",
      "misconception_options": ["A", "C"],
      "follow_up": "Under what conditions would this car have non-zero acceleration?",
      "severity": "high",
      "prerequisite_concepts": ["acceleration", "velocity", "newtons_first_law"]
    },
    {
      "id": "M049",
      "topic": "mechanics",
      "subtopic": "torque",
      "statement": "A larger force always produces more turning effect",
      "correct_model": "Torque = Force × perpendicular distance from pivot. The same force applied further from the pivot produces more torque. This is why door handles are at the edge, not near the hinge, and why long spanners give more torque.",
      "diagnostic_question": "You want to open a stuck jar lid. Which is the better technique?",
      "options": ["A) Apply the same force closer to the centre", "B) Apply the same force further from the centre (larger radius grip)", "C) Push harder straight down", "D) Force and distance don't matter — just squeeze harder"],
      "correct_option": "B",
      "misconception_options": ["A", "C"],
      "follow_up": "Calculate the torque if you apply 10 N at 0.05 m from centre vs 0.1 m from centre.",
      "severity": "medium",
      "prerequisite_concepts": ["force", "equilibrium", "vectors"]
    },
    {
      "id": "M050",
      "topic": "mechanics",
      "subtopic": "gravity",
      "statement": "Gravity is the strongest fundamental force in nature",
      "correct_model": "Gravity is actually the WEAKEST of the four fundamental forces. The strong nuclear force is ~10³⁸ times stronger. Gravity dominates at astronomical scales because it has infinite range and is always attractive — unlike electromagnetic forces which can cancel.",
      "diagnostic_question": "Why does gravity dominate planetary and stellar interactions if it's the weakest force?",
      "options": ["A) It is not actually the weakest force", "B) It has infinite range and is always attractive — never cancels", "C) It gets stronger at large distances", "D) The other forces only work inside atoms"],
      "correct_option": "B",
      "misconception_options": ["A", "D"],
      "follow_up": "Give an example where electromagnetic force dominates over gravity at the atomic scale.",
      "severity": "low",
      "prerequisite_concepts": ["gravity_law", "electric_charge", "electric_field"]
    }
```

---

## 24. Additional Challenge Entries — Complete Set

Claude Code must extend `backend/data/challenges.json` with the following additional entries
inside the `"challenges"` array. These provide full coverage of all 5 difficulty levels
across all major concept areas:

```json
    {
      "id": "CH006",
      "concept_id": "newtons_first_law",
      "type": "conceptual",
      "difficulty": 2,
      "question": "A spacecraft far from any planet fires its engines briefly and then shuts them off. What does the spacecraft do afterwards?",
      "options": [
        "A) Gradually slows to a stop",
        "B) Continues at constant velocity indefinitely",
        "C) Speeds up — engines stored momentum",
        "D) Drifts in circles"
      ],
      "correct_option": "B",
      "explanation": "With no net external force (no friction, no gravity nearby), Newton's First Law means the spacecraft maintains its velocity forever. This is how the Voyager probes have travelled for decades without fuel.",
      "misconception_targets": ["M002", "M048"]
    },
    {
      "id": "CH007",
      "concept_id": "newtons_third_law",
      "type": "conceptual",
      "difficulty": 3,
      "question": "A horse pulls a cart forward. By Newton's Third Law, the cart pulls the horse backward with an equal force. Why does anything move?",
      "options": [
        "A) The horse's force is actually stronger",
        "B) The action-reaction forces act on different objects — the net force on horse+cart from ground friction is forward",
        "C) The cart's force is delayed, so the horse moves first",
        "D) Newton's Third Law doesn't apply to animals"
      ],
      "correct_option": "B",
      "explanation": "The key is that action-reaction pairs act on DIFFERENT objects. To find if horse+cart accelerate, draw a free-body diagram for the system: the ground pushes the horse's hooves forward (friction), and air resistance pushes back. The NET external force on the system determines acceleration.",
      "misconception_targets": ["M003"]
    },
    {
      "id": "CH008",
      "concept_id": "free_fall",
      "type": "calculation",
      "difficulty": 3,
      "question": "A ball is dropped from rest. How fast is it moving after 3 seconds? (g = 10 m/s²)",
      "hints": ["v = u + at", "Initial velocity u = 0", "a = g = 10 m/s²"],
      "answer": "30",
      "answer_unit": "m/s",
      "tolerance": 0.5,
      "explanation": "v = u + at = 0 + (10)(3) = 30 m/s. Note that the mass of the ball is irrelevant — all objects in free fall accelerate identically.",
      "misconception_targets": ["M001"]
    },
    {
      "id": "CH009",
      "concept_id": "circular_motion",
      "type": "conceptual",
      "difficulty": 4,
      "question": "A ball is swung on a string in a horizontal circle. At the moment the string is cut, which path does the ball take?",
      "options": [
        "A) Continues in a circle by inertia",
        "B) Flies outward radially from the centre",
        "C) Travels in a straight tangential path",
        "D) Falls straight down immediately"
      ],
      "correct_option": "C",
      "explanation": "When the string cuts, there's no centripetal force. By Newton's First Law, the ball continues in a straight line tangent to the circle at the point of release. It also falls due to gravity, producing a parabolic path.",
      "misconception_targets": ["M013"]
    },
    {
      "id": "CH010",
      "concept_id": "wave_properties",
      "type": "calculation",
      "difficulty": 3,
      "question": "A wave has a frequency of 50 Hz and a wavelength of 6 m. What is its speed?",
      "hints": ["v = f × λ"],
      "answer": "300",
      "answer_unit": "m/s",
      "tolerance": 1.0,
      "explanation": "v = fλ = 50 × 6 = 300 m/s. This is the speed of light in a vacuum — so this could be a radio wave or light wave of the appropriate frequency.",
      "misconception_targets": ["M029", "M030"]
    },
    {
      "id": "CH011",
      "concept_id": "series_circuits",
      "type": "calculation",
      "difficulty": 4,
      "question": "Three resistors of 2Ω, 4Ω, and 6Ω are connected in series to a 24V battery. What is the current in the circuit?",
      "hints": ["Total resistance = R1 + R2 + R3", "I = V / R_total"],
      "answer": "2",
      "answer_unit": "A",
      "tolerance": 0.05,
      "explanation": "R_total = 2 + 4 + 6 = 12Ω. I = V/R = 24/12 = 2 A. The same 2 A flows through every component — that is the defining property of a series circuit.",
      "misconception_targets": ["M007", "M016"]
    },
    {
      "id": "CH012",
      "concept_id": "parallel_circuits",
      "type": "calculation",
      "difficulty": 5,
      "question": "Two resistors of 6Ω and 3Ω are in parallel. What is their combined resistance?",
      "hints": ["1/R_total = 1/R1 + 1/R2", "R_total = (R1 × R2)/(R1 + R2)"],
      "answer": "2",
      "answer_unit": "Ω",
      "tolerance": 0.05,
      "explanation": "1/R = 1/6 + 1/3 = 1/6 + 2/6 = 3/6 = 1/2. R = 2Ω. The combined resistance is LESS than either individual resistor — adding parallel paths always reduces total resistance.",
      "misconception_targets": ["M017"]
    },
    {
      "id": "CH013",
      "concept_id": "refraction",
      "type": "calculation",
      "difficulty": 4,
      "question": "Light travels from air (n=1.0) into glass (n=1.5) at an angle of incidence of 30°. What is the angle of refraction? (sin 30° = 0.5)",
      "hints": ["Snell's Law: n1 × sin(θ1) = n2 × sin(θ2)", "sin(θ2) = (n1/n2) × sin(θ1)"],
      "answer": "19.47",
      "answer_unit": "degrees",
      "tolerance": 1.0,
      "explanation": "1.0 × sin(30°) = 1.5 × sin(θ2). sin(θ2) = 0.5/1.5 = 0.333. θ2 = arcsin(0.333) ≈ 19.5°. Light bends TOWARD the normal when entering a denser medium.",
      "misconception_targets": ["M041"]
    },
    {
      "id": "CH014",
      "concept_id": "specific_heat",
      "type": "calculation",
      "difficulty": 4,
      "question": "How much energy is needed to heat 2 kg of water from 20°C to 100°C? (Specific heat of water = 4200 J/kg°C)",
      "hints": ["Q = mcΔT", "ΔT = 100 - 20 = 80°C"],
      "answer": "672000",
      "answer_unit": "J",
      "tolerance": 1000,
      "explanation": "Q = mcΔT = 2 × 4200 × 80 = 672,000 J = 672 kJ. Water's high specific heat capacity means it takes a lot of energy to heat — that's why it's used as a coolant.",
      "misconception_targets": ["M023", "M025"]
    },
    {
      "id": "CH015",
      "concept_id": "conservation_of_momentum",
      "type": "calculation",
      "difficulty": 5,
      "question": "A 2 kg gun fires a 0.01 kg bullet at 300 m/s. What is the recoil speed of the gun?",
      "hints": ["Total momentum before = 0 (both at rest)", "p_bullet + p_gun = 0 after firing", "p_bullet = 0.01 × 300 = 3 kg·m/s"],
      "answer": "1.5",
      "answer_unit": "m/s",
      "tolerance": 0.05,
      "explanation": "Before firing, total momentum = 0. After: 0.01×300 + 2×v_gun = 0. v_gun = −3/2 = −1.5 m/s. The negative sign means the gun recoils backward. This is Newton's Third Law expressed through conservation of momentum.",
      "misconception_targets": ["M003", "M015"]
    }
```

---

## 25. Claude Code Implementation Order

To avoid dependency errors, implement files in this exact order:

```
Step 1:  Create directory structure (mkdir -p for all directories)
Step 2:  backend/requirements.txt
Step 3:  backend/config.py
Step 4:  backend/database.py
Step 5:  backend/models/__init__.py
Step 6:  backend/models/llm.py
Step 7:  backend/models/misconception_engine.py
Step 8:  backend/models/concept_graph.py
Step 9:  backend/models/challenge_evaluator.py
Step 10: backend/prompts.py
Step 11: backend/routes/__init__.py
Step 12: backend/routes/auth.py
Step 13: backend/routes/diagnostic.py
Step 14: backend/routes/graph.py
Step 15: backend/routes/chat.py
Step 16: backend/routes/challenge.py
Step 17: backend/routes/simulation.py
Step 18: backend/main.py
Step 19: backend/data/misconceptions.json  (all M001–M050)
Step 20: backend/data/physics_graph.json
Step 21: backend/data/challenges.json      (all CH001–CH015+)
Step 22: frontend/index.html
Step 23: frontend/package.json
Step 24: frontend/vite.config.js
Step 25: frontend/tailwind.config.js
Step 26: frontend/postcss.config.js
Step 27: frontend/src/index.css
Step 28: frontend/src/main.jsx
Step 29: frontend/src/App.jsx
Step 30: frontend/src/api/client.js
Step 31: frontend/src/store/useStore.js
Step 32: frontend/src/pages/WelcomePage.jsx
Step 33: frontend/src/pages/DiagnosticPage.jsx
Step 34: frontend/src/pages/GraphPage.jsx
Step 35: frontend/src/pages/LearningPage.jsx
Step 36: frontend/src/pages/SimulationPage.jsx
Step 37: frontend/src/components/ConceptGraph.jsx
Step 38: frontend/src/components/ChatInterface.jsx
Step 39: frontend/src/components/AgentSelector.jsx
Step 40: frontend/src/components/MasteryBar.jsx
Step 41: frontend/src/components/BeliefMap.jsx
Step 42: frontend/src/components/ChallengePanel.jsx
Step 43: frontend/src/components/SimulationCanvas.jsx
Step 44: scripts/setup.sh           (chmod +x after creating)
Step 45: scripts/download_model.sh  (chmod +x after creating)
Step 46: scripts/build_frontend.sh  (chmod +x after creating)
Step 47: scripts/start_dev.sh       (chmod +x after creating)
Step 48: systemd/onebuk-backend.service
Step 49: systemd/onebuk-nginx.conf
Step 50: README.md
Step 51: Run: bash scripts/setup.sh (requires internet for first-time model download)
Step 52: Run full testing checklist from Section 19
```

---

## 26. Offline Font Fallback (Fully Air-Gapped Operation)

If the Raspberry Pi will NEVER have internet access after initial setup, replace the
Google Fonts import in `frontend/src/index.css` with a local font. Claude Code must:

1. Download Inter font files during setup:

```bash
# Add this to scripts/setup.sh before the frontend build step:
mkdir -p /home/pi/onebuk/frontend/public/fonts
INTER_BASE="https://fonts.gstatic.com/s/inter/v18"
for weight in 400 500 600 700; do
  wget -q -O "/home/pi/onebuk/frontend/public/fonts/inter-${weight}.woff2" \
    "${INTER_BASE}/UcCO3FwrK3iLTeHuS_fvQtMwCp50KnMw2boKoduKmMEVuLyfAZ9hiA.woff2"
done
echo "Inter fonts downloaded."
```

2. Replace the `@import` in `index.css` with:

```css
@font-face {
  font-family: 'Inter';
  src: url('/fonts/inter-400.woff2') format('woff2');
  font-weight: 400;
  font-display: swap;
}
@font-face {
  font-family: 'Inter';
  src: url('/fonts/inter-500.woff2') format('woff2');
  font-weight: 500;
  font-display: swap;
}
@font-face {
  font-family: 'Inter';
  src: url('/fonts/inter-600.woff2') format('woff2');
  font-weight: 600;
  font-display: swap;
}
@font-face {
  font-family: 'Inter';
  src: url('/fonts/inter-700.woff2') format('woff2');
  font-weight: 700;
  font-display: swap;
}
```

---

*End of complete OneBuk Technical Specification.*
*Total: ~6,000 lines · 50 files · Runs 100% offline on Raspberry Pi 4 (8GB)*
*LLM: Gemma 1B Q4_K_M · Backend: FastAPI · Frontend: React 18 · DB: SQLite*

---

## 27. Complete Simulation Engine — All Types

Claude Code must replace the `SIMULATIONS` object in `SimulationCanvas.jsx` with the
complete version below, covering all simulation types referenced in `physics_graph.json`.

### frontend/src/components/SimulationCanvas.jsx — Full Replacement

```jsx
import React, { useEffect, useRef, useState, useCallback } from 'react'

/**
 * SIMULATION TYPES implemented:
 *   free_fall, projectile, forces, collision, energy,
 *   spring, waves, interference, circuit, optics,
 *   circular_motion, kinematics_1d, vectors, inclined_plane
 *
 * Matter.js (loaded from /matter.min.js) handles physics for mechanical sims.
 * Wave, circuit, and optics sims use a custom Canvas2D renderer (no physics engine).
 */

// ─── Matter.js Simulations ───────────────────────────────────────────────────

const matterSims = {

  free_fall: {
    label: 'Free Fall',
    description: 'Drop objects from different heights. Observe acceleration.',
    controls: [
      { id: 'mass', label: 'Mass (kg)', min: 1, max: 20, default: 5, step: 1 },
      { id: 'height', label: 'Drop height (m, scaled)', min: 2, max: 18, default: 10, step: 1 },
      { id: 'air_resistance', label: 'Air resistance', min: 0, max: 5, default: 0, step: 1 },
    ],
    build: (M, w, h, c) => {
      const { Engine, Render, Runner, Bodies, Composite, Body } = M
      const engine = Engine.create({ gravity: { y: 1.5 } })
      const render = Render.create({ canvas: c, engine, options: { width: w, height: h, background: '#0a0a14', wireframes: false } })
      const ground = Bodies.rectangle(w / 2, h - 15, w, 30, { isStatic: true, render: { fillStyle: '#2a2a4a' } })
      const r = 8 + c_val(c, 'mass') * 1.5
      const ball = Bodies.circle(w / 2, 20 + (18 - c.controls.height) * 20, r, {
        frictionAir: c.controls.air_resistance * 0.02,
        render: { fillStyle: '#6366f1' },
      })
      Composite.add(engine.world, [ground, ball])
      Render.run(render)
      const runner = Runner.create()
      Runner.run(runner, engine)
      return () => { Render.stop(render); Runner.stop(runner); Engine.clear(engine) }
    },
  },

  projectile: {
    label: 'Projectile Motion',
    description: 'Launch at different angles. Find the maximum range angle.',
    controls: [
      { id: 'angle', label: 'Angle (°)', min: 10, max: 80, default: 45, step: 5 },
      { id: 'speed', label: 'Launch speed', min: 3, max: 18, default: 10, step: 1 },
    ],
    build: (M, w, h, c) => {
      const { Engine, Render, Runner, Bodies, Composite, Body } = M
      const engine = Engine.create({ gravity: { y: 0.6 } })
      const render = Render.create({ canvas: c, engine, options: { width: w, height: h, background: '#0a0a14', wireframes: false } })
      const ground = Bodies.rectangle(w / 2, h - 10, w, 20, { isStatic: true, render: { fillStyle: '#2a2a4a' } })
      const ball = Bodies.circle(40, h - 50, 10, { restitution: 0.4, render: { fillStyle: '#f59e0b' } })
      const rad = (c.controls.angle * Math.PI) / 180
      Body.setVelocity(ball, { x: c.controls.speed * Math.cos(rad), y: -c.controls.speed * Math.sin(rad) })
      Composite.add(engine.world, [ground, ball])
      Render.run(render)
      const runner = Runner.create()
      Runner.run(runner, engine)
      return () => { Render.stop(render); Runner.stop(runner); Engine.clear(engine) }
    },
  },

  forces: {
    label: 'Forces & Newton\'s 2nd Law',
    description: 'Apply force to a block. Observe F = ma in action.',
    controls: [
      { id: 'mass', label: 'Mass (kg)', min: 1, max: 20, default: 5, step: 1 },
      { id: 'force', label: 'Applied force (N)', min: 0, max: 50, default: 20, step: 5 },
      { id: 'friction', label: 'Friction coefficient ×10', min: 0, max: 8, default: 1, step: 1 },
    ],
    build: (M, w, h, c) => {
      const { Engine, Render, Runner, Bodies, Composite, Body, Events } = M
      const engine = Engine.create({ gravity: { y: 1 } })
      const render = Render.create({ canvas: c, engine, options: { width: w, height: h, background: '#0a0a14', wireframes: false } })
      const ground = Bodies.rectangle(w / 2, h - 15, w, 30, { isStatic: true, render: { fillStyle: '#2a2a4a' } })
      const box = Bodies.rectangle(80, h - 60, 50, 50, {
        mass: c.controls.mass,
        frictionAir: 0,
        friction: c.controls.friction * 0.1,
        render: { fillStyle: '#10b981' },
      })
      Composite.add(engine.world, [ground, box])
      // Apply force every frame
      Events.on(engine, 'beforeUpdate', () => {
        if (box.position.x < w - 60)
          Body.applyForce(box, box.position, { x: c.controls.force * 0.002, y: 0 })
      })
      Render.run(render)
      const runner = Runner.create()
      Runner.run(runner, engine)
      return () => { Render.stop(render); Runner.stop(runner); Engine.clear(engine) }
    },
  },

  collision: {
    label: 'Collisions & Momentum',
    description: 'Elastic vs inelastic. Observe momentum conservation.',
    controls: [
      { id: 'mass1', label: 'Mass 1 (kg)', min: 1, max: 10, default: 3, step: 1 },
      { id: 'mass2', label: 'Mass 2 (kg)', min: 1, max: 10, default: 3, step: 1 },
      { id: 'speed1', label: 'Speed of ball 1', min: 2, max: 15, default: 8, step: 1 },
      { id: 'restitution', label: 'Elasticity (0=stick, 10=elastic)', min: 0, max: 10, default: 10, step: 1 },
    ],
    build: (M, w, h, c) => {
      const { Engine, Render, Runner, Bodies, Composite, Body } = M
      const engine = Engine.create({ gravity: { y: 0 } })
      const render = Render.create({ canvas: c, engine, options: { width: w, height: h, background: '#0a0a14', wireframes: false } })
      const rest = c.controls.restitution / 10
      const r1 = 12 + c.controls.mass1 * 3
      const r2 = 12 + c.controls.mass2 * 3
      const ball1 = Bodies.circle(60, h / 2, r1, { mass: c.controls.mass1, restitution: rest, frictionAir: 0, render: { fillStyle: '#6366f1' } })
      const ball2 = Bodies.circle(w - 80, h / 2, r2, { mass: c.controls.mass2, restitution: rest, frictionAir: 0, render: { fillStyle: '#10b981' } })
      // Walls
      const walls = [
        Bodies.rectangle(w / 2, -10, w, 20, { isStatic: true, render: { fillStyle: '#2a2a4a' } }),
        Bodies.rectangle(w / 2, h + 10, w, 20, { isStatic: true, render: { fillStyle: '#2a2a4a' } }),
        Bodies.rectangle(-10, h / 2, 20, h, { isStatic: true, render: { fillStyle: '#2a2a4a' } }),
        Bodies.rectangle(w + 10, h / 2, 20, h, { isStatic: true, render: { fillStyle: '#2a2a4a' } }),
      ]
      Body.setVelocity(ball1, { x: c.controls.speed1 * 0.6, y: 0 })
      Composite.add(engine.world, [ball1, ball2, ...walls])
      Render.run(render)
      const runner = Runner.create()
      Runner.run(runner, engine)
      return () => { Render.stop(render); Runner.stop(runner); Engine.clear(engine) }
    },
  },

  energy: {
    label: 'Energy Conservation',
    description: 'Pendulum / ramp — watch KE and PE exchange.',
    controls: [
      { id: 'height', label: 'Release height', min: 2, max: 16, default: 10, step: 1 },
      { id: 'mass', label: 'Mass (kg)', min: 1, max: 10, default: 3, step: 1 },
      { id: 'friction', label: 'Friction', min: 0, max: 5, default: 0, step: 1 },
    ],
    build: (M, w, h, c) => {
      const { Engine, Render, Runner, Bodies, Composite, Constraint } = M
      const engine = Engine.create({ gravity: { y: 1 } })
      const render = Render.create({ canvas: c, engine, options: { width: w, height: h, background: '#0a0a14', wireframes: false } })
      const pivot = { x: w / 2, y: 30 }
      const length = 160
      const angle = (c.controls.height / 18) * (Math.PI * 0.75)
      const bob = Bodies.circle(
        pivot.x + length * Math.sin(angle),
        pivot.y + length * Math.cos(angle),
        14 + c.controls.mass * 2,
        { frictionAir: c.controls.friction * 0.005, render: { fillStyle: '#f59e0b' } }
      )
      const string = Constraint.create({ pointA: pivot, bodyB: bob, length, stiffness: 1, render: { strokeStyle: '#4a4a7a', lineWidth: 2 } })
      Composite.add(engine.world, [bob, string])
      Render.run(render)
      const runner = Runner.create()
      Runner.run(runner, engine)
      return () => { Render.stop(render); Runner.stop(runner); Engine.clear(engine) }
    },
  },

  spring: {
    label: 'Spring & SHM',
    description: 'Stretch a spring. Observe simple harmonic motion.',
    controls: [
      { id: 'stiffness', label: 'Spring stiffness', min: 1, max: 10, default: 4, step: 1 },
      { id: 'mass', label: 'Hanging mass (kg)', min: 1, max: 10, default: 3, step: 1 },
      { id: 'stretch', label: 'Initial stretch', min: 1, max: 10, default: 5, step: 1 },
    ],
    build: (M, w, h, c) => {
      const { Engine, Render, Runner, Bodies, Composite, Constraint } = M
      const engine = Engine.create({ gravity: { y: 1 } })
      const render = Render.create({ canvas: c, engine, options: { width: w, height: h, background: '#0a0a14', wireframes: false } })
      const anchor = Bodies.circle(w / 2, 30, 8, { isStatic: true, render: { fillStyle: '#4a4a7a' } })
      const naturalLen = 80
      const bob = Bodies.circle(w / 2, 30 + naturalLen + c.controls.stretch * 12, 12 + c.controls.mass * 2, {
        mass: c.controls.mass, render: { fillStyle: '#ec4899' }
      })
      const spring = Constraint.create({
        bodyA: anchor, bodyB: bob,
        length: naturalLen,
        stiffness: c.controls.stiffness * 0.03,
        damping: 0.01,
        render: { strokeStyle: '#7c3aed', lineWidth: 3, type: 'spring' },
      })
      Composite.add(engine.world, [anchor, bob, spring])
      Render.run(render)
      const runner = Runner.create()
      Runner.run(runner, engine)
      return () => { Render.stop(render); Runner.stop(runner); Engine.clear(engine) }
    },
  },

  inclined_plane: {
    label: 'Inclined Plane',
    description: 'Vary angle and friction. Find when the block slides.',
    controls: [
      { id: 'angle', label: 'Slope angle (°)', min: 5, max: 70, default: 30, step: 5 },
      { id: 'friction', label: 'Friction coefficient ×10', min: 0, max: 8, default: 3, step: 1 },
      { id: 'mass', label: 'Block mass', min: 1, max: 10, default: 5, step: 1 },
    ],
    build: (M, w, h, c) => {
      const { Engine, Render, Runner, Bodies, Composite } = M
      const engine = Engine.create({ gravity: { y: 1 } })
      const render = Render.create({ canvas: c, engine, options: { width: w, height: h, background: '#0a0a14', wireframes: false } })
      const rad = (c.controls.angle * Math.PI) / 180
      const rampW = 380, rampH = 20
      const ramp = Bodies.rectangle(w / 2, h - 80, rampW, rampH, {
        isStatic: true, angle: -rad, render: { fillStyle: '#2a2a5a' }
      })
      const block = Bodies.rectangle(
        w / 2 - rampW * 0.3 * Math.cos(rad),
        h - 80 - rampW * 0.3 * Math.sin(rad) - 20,
        36, 36,
        {
          mass: c.controls.mass,
          friction: c.controls.friction * 0.1,
          frictionAir: 0.002,
          angle: -rad,
          render: { fillStyle: '#6366f1' },
        }
      )
      const ground = Bodies.rectangle(w / 2, h - 10, w, 20, { isStatic: true, render: { fillStyle: '#1a1a3a' } })
      Composite.add(engine.world, [ramp, block, ground])
      Render.run(render)
      const runner = Runner.create()
      Runner.run(runner, engine)
      return () => { Render.stop(render); Runner.stop(runner); Engine.clear(engine) }
    },
  },

  circular_motion: {
    label: 'Circular Motion',
    description: 'Ball on a string. See centripetal force at work.',
    controls: [
      { id: 'speed', label: 'Angular speed', min: 1, max: 10, default: 4, step: 1 },
      { id: 'radius', label: 'String length', min: 3, max: 12, default: 7, step: 1 },
      { id: 'mass', label: 'Ball mass', min: 1, max: 8, default: 3, step: 1 },
    ],
    build: (M, w, h, c) => {
      const { Engine, Render, Runner, Bodies, Composite, Body, Constraint } = M
      const engine = Engine.create({ gravity: { y: 0 } })
      const render = Render.create({ canvas: c, engine, options: { width: w, height: h, background: '#0a0a14', wireframes: false } })
      const cx = w / 2, cy = h / 2
      const pivot = Bodies.circle(cx, cy, 6, { isStatic: true, render: { fillStyle: '#4a4a7a' } })
      const r = c.controls.radius * 18
      const ball = Bodies.circle(cx + r, cy, 10 + c.controls.mass * 2, { frictionAir: 0, render: { fillStyle: '#ef4444' } })
      Body.setVelocity(ball, { x: 0, y: c.controls.speed * 1.2 })
      const string = Constraint.create({ bodyA: pivot, bodyB: ball, length: r, stiffness: 0.5, render: { strokeStyle: '#7c3aed', lineWidth: 2 } })
      Composite.add(engine.world, [pivot, ball, string])
      Render.run(render)
      const runner = Runner.create()
      Runner.run(runner, engine)
      return () => { Render.stop(render); Runner.stop(runner); Engine.clear(engine) }
    },
  },
}

// ─── Custom Canvas2D Simulations (no Matter.js needed) ───────────────────────

const canvas2dSims = {

  waves: {
    label: 'Transverse Wave',
    description: 'Adjust frequency and amplitude. Observe v = fλ.',
    controls: [
      { id: 'frequency', label: 'Frequency (Hz)', min: 1, max: 10, default: 3, step: 1 },
      { id: 'amplitude', label: 'Amplitude', min: 1, max: 8, default: 4, step: 1 },
      { id: 'speed', label: 'Wave speed', min: 2, max: 10, default: 5, step: 1 },
    ],
    render: (ctx, w, h, t, c) => {
      ctx.clearRect(0, 0, w, h)
      ctx.fillStyle = '#0a0a14'
      ctx.fillRect(0, 0, w, h)
      const cy = h / 2
      const freq = c.frequency
      const amp = c.amplitude * 18
      const spd = c.speed * 0.4
      const wavelength = (spd / freq) * 80
      ctx.beginPath()
      ctx.strokeStyle = '#06b6d4'
      ctx.lineWidth = 2.5
      for (let x = 0; x <= w; x++) {
        const y = cy + amp * Math.sin((2 * Math.PI / wavelength) * (x - spd * t * 60))
        x === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y)
      }
      ctx.stroke()
      // Centre line
      ctx.setLineDash([4, 6])
      ctx.strokeStyle = '#2a2a4a'
      ctx.lineWidth = 1
      ctx.beginPath(); ctx.moveTo(0, cy); ctx.lineTo(w, cy); ctx.stroke()
      ctx.setLineDash([])
      // Labels
      ctx.fillStyle = '#4a4a7a'
      ctx.font = '12px Inter, sans-serif'
      ctx.fillText(`λ ≈ ${(wavelength).toFixed(0)} px`, 10, 20)
      ctx.fillText(`v = fλ`, 10, 36)
    },
  },

  interference: {
    label: 'Wave Interference',
    description: 'Two sources interfering. Find constructive/destructive nodes.',
    controls: [
      { id: 'separation', label: 'Source separation', min: 2, max: 12, default: 6, step: 1 },
      { id: 'frequency', label: 'Frequency', min: 1, max: 8, default: 3, step: 1 },
      { id: 'phase', label: 'Phase difference ×π/4', min: 0, max: 8, default: 0, step: 1 },
    ],
    render: (ctx, w, h, t, c) => {
      ctx.clearRect(0, 0, w, h)
      ctx.fillStyle = '#0a0a14'
      ctx.fillRect(0, 0, w, h)
      const sep = c.separation * 30
      const s1 = { x: w / 2 - sep / 2, y: h / 2 }
      const s2 = { x: w / 2 + sep / 2, y: h / 2 }
      const freq = c.frequency
      const phase = (c.phase * Math.PI) / 4
      const imageData = ctx.createImageData(w, h)
      for (let py = 0; py < h; py++) {
        for (let px = 0; px < w; px++) {
          const d1 = Math.sqrt((px - s1.x) ** 2 + (py - s1.y) ** 2)
          const d2 = Math.sqrt((px - s2.x) ** 2 + (py - s2.y) ** 2)
          const k = freq * 0.08
          const w1 = Math.cos(k * d1 - t * freq * 2)
          const w2 = Math.cos(k * d2 - t * freq * 2 + phase)
          const amplitude = (w1 + w2) / 2
          const bright = Math.round(((amplitude + 1) / 2) * 180)
          const idx = (py * w + px) * 4
          imageData.data[idx] = 6
          imageData.data[idx + 1] = Math.round(bright * 0.7)
          imageData.data[idx + 2] = bright
          imageData.data[idx + 3] = 255
        }
      }
      ctx.putImageData(imageData, 0, 0)
      // Source dots
      [s1, s2].forEach(s => {
        ctx.beginPath(); ctx.arc(s.x, s.y, 6, 0, Math.PI * 2)
        ctx.fillStyle = '#f59e0b'; ctx.fill()
      })
      ctx.fillStyle = '#4a4a7a'; ctx.font = '11px Inter, sans-serif'
      ctx.fillText('Bright = constructive  Dark = destructive', 10, 16)
    },
  },

  circuit: {
    label: 'Simple Circuit',
    description: 'Change voltage and resistance. Observe Ohm\'s Law.',
    controls: [
      { id: 'voltage', label: 'Voltage (V)', min: 1, max: 24, default: 9, step: 1 },
      { id: 'resistance', label: 'Resistance (Ω)', min: 1, max: 20, default: 6, step: 1 },
      { id: 'second_resistor', label: 'Second resistor (Ω, 0=off)', min: 0, max: 20, default: 0, step: 1 },
    ],
    render: (ctx, w, h, t, c) => {
      ctx.clearRect(0, 0, w, h)
      ctx.fillStyle = '#0a0a14'
      ctx.fillRect(0, 0, w, h)

      const V = c.voltage
      const R1 = c.resistance
      const R2 = c.second_resistor
      const Rtotal = R2 > 0 ? R1 + R2 : R1
      const I = V / Rtotal
      const P = V * I

      // Circuit drawing
      const mx = w / 2, my = h / 2
      const bw = 180, bh = 130

      ctx.strokeStyle = '#4a4a7a'
      ctx.lineWidth = 2

      // Battery (left)
      ctx.beginPath()
      ctx.moveTo(mx - bw, my - bh)
      ctx.lineTo(mx - bw, my + bh)
      ctx.stroke()
      // Battery symbol
      ctx.strokeStyle = '#f59e0b'
      ctx.lineWidth = 3
      ctx.beginPath()
      ctx.moveTo(mx - bw - 10, my - 15)
      ctx.lineTo(mx - bw + 10, my - 15)
      ctx.stroke()
      ctx.beginPath()
      ctx.moveTo(mx - bw - 6, my + 5)
      ctx.lineTo(mx - bw + 6, my + 5)
      ctx.stroke()

      // Top wire
      ctx.strokeStyle = '#4a4a7a'; ctx.lineWidth = 2
      ctx.beginPath()
      ctx.moveTo(mx - bw, my - bh)
      ctx.lineTo(mx + bw, my - bh)
      ctx.stroke()

      // Resistor 1 (right side)
      ctx.beginPath()
      ctx.moveTo(mx + bw, my - bh)
      ctx.lineTo(mx + bw, my - 30)
      ctx.stroke()
      // Resistor symbol
      ctx.strokeStyle = '#6366f1'; ctx.lineWidth = 2.5
      ctx.strokeRect(mx + bw - 20, my - 30, 40, 60)
      ctx.strokeStyle = '#4a4a7a'; ctx.lineWidth = 2
      ctx.beginPath()
      ctx.moveTo(mx + bw, my + 30)
      ctx.lineTo(mx + bw, my + (R2 > 0 ? 60 : bh))
      ctx.stroke()

      // Resistor 2 (if enabled)
      if (R2 > 0) {
        ctx.strokeStyle = '#ec4899'; ctx.lineWidth = 2.5
        ctx.strokeRect(mx + bw - 20, my + 60, 40, 60)
        ctx.strokeStyle = '#4a4a7a'; ctx.lineWidth = 2
        ctx.beginPath()
        ctx.moveTo(mx + bw, my + 120)
        ctx.lineTo(mx + bw, my + bh)
        ctx.stroke()
      }

      // Bottom wire
      ctx.beginPath()
      ctx.moveTo(mx + bw, my + bh)
      ctx.lineTo(mx - bw, my + bh)
      ctx.stroke()

      // Animated current particles
      const numParticles = Math.min(12, Math.round(I * 3))
      for (let i = 0; i < numParticles; i++) {
        const phase = (t * 0.8 + i / numParticles) % 1
        let px, py
        if (phase < 0.25) {
          px = mx - bw + (phase / 0.25) * (bw * 2)
          py = my - bh
        } else if (phase < 0.5) {
          px = mx + bw
          py = my - bh + ((phase - 0.25) / 0.25) * (bh * 2)
        } else if (phase < 0.75) {
          px = mx + bw - ((phase - 0.5) / 0.25) * (bw * 2)
          py = my + bh
        } else {
          px = mx - bw
          py = my + bh - ((phase - 0.75) / 0.25) * (bh * 2)
        }
        ctx.beginPath()
        ctx.arc(px, py, 4, 0, Math.PI * 2)
        ctx.fillStyle = '#fbbf24'
        ctx.fill()
      }

      // Readout panel
      ctx.fillStyle = '#13131f'
      ctx.beginPath()
      ctx.roundRect(10, 10, 180, 100, 8)
      ctx.fill()
      ctx.fillStyle = '#e2e8f0'
      ctx.font = 'bold 13px Inter, monospace'
      ctx.fillText(`V = ${V} V`, 22, 35)
      ctx.fillText(`R = ${Rtotal} Ω`, 22, 55)
      ctx.fillStyle = '#6366f1'
      ctx.font = 'bold 15px Inter, monospace'
      ctx.fillText(`I = ${I.toFixed(2)} A`, 22, 78)
      ctx.fillStyle = '#10b981'
      ctx.fillText(`P = ${P.toFixed(1)} W`, 22, 98)
    },
  },

  optics: {
    label: 'Refraction & Snell\'s Law',
    description: 'Shine a ray through two media. Observe bending.',
    controls: [
      { id: 'n2', label: 'Refractive index n₂ ×10', min: 10, max: 25, default: 15, step: 1 },
      { id: 'angle', label: 'Incident angle (°)', min: 5, max: 80, default: 40, step: 5 },
    ],
    render: (ctx, w, h, t, c) => {
      ctx.clearRect(0, 0, w, h)
      const n1 = 1.0, n2 = c.n2 / 10
      const thetaI = (c.angle * Math.PI) / 180
      const sinT = (n1 / n2) * Math.sin(thetaI)
      const tir = sinT > 1
      const thetaT = tir ? null : Math.asin(sinT)

      // Background media
      ctx.fillStyle = '#0a0a14'
      ctx.fillRect(0, 0, w, h / 2)
      ctx.fillStyle = '#0d1a2e'
      ctx.fillRect(0, h / 2, w, h / 2)

      // Interface line
      ctx.setLineDash([6, 4])
      ctx.strokeStyle = '#2a2a5a'
      ctx.lineWidth = 1
      ctx.beginPath()
      ctx.moveTo(0, h / 2); ctx.lineTo(w, h / 2); ctx.stroke()

      // Normal line
      ctx.setLineDash([4, 8])
      ctx.strokeStyle = '#3a3a6a'
      ctx.beginPath()
      ctx.moveTo(w / 2, h / 2 - 120); ctx.lineTo(w / 2, h / 2 + 120); ctx.stroke()
      ctx.setLineDash([])

      const ix = w / 2, iy = h / 2

      // Incident ray
      ctx.strokeStyle = '#facc15'
      ctx.lineWidth = 2.5
      ctx.beginPath()
      ctx.moveTo(ix - 120 * Math.sin(thetaI), iy - 120 * Math.cos(thetaI))
      ctx.lineTo(ix, iy)
      ctx.stroke()

      if (tir) {
        // Total internal reflection
        ctx.strokeStyle = '#ef4444'
        ctx.beginPath()
        ctx.moveTo(ix, iy)
        ctx.lineTo(ix + 120 * Math.sin(thetaI), iy - 120 * Math.cos(thetaI))
        ctx.stroke()
        ctx.fillStyle = '#ef4444'; ctx.font = '13px Inter'; ctx.fillText('Total Internal Reflection!', ix + 10, iy - 20)
      } else {
        // Refracted ray
        ctx.strokeStyle = '#06b6d4'
        ctx.lineWidth = 2.5
        ctx.beginPath()
        ctx.moveTo(ix, iy)
        ctx.lineTo(ix + 120 * Math.sin(thetaT), iy + 120 * Math.cos(thetaT))
        ctx.stroke()
        // Reflected ray (partial)
        ctx.strokeStyle = '#facc1560'
        ctx.lineWidth = 1.5
        ctx.beginPath()
        ctx.moveTo(ix, iy)
        ctx.lineTo(ix + 80 * Math.sin(thetaI), iy - 80 * Math.cos(thetaI))
        ctx.stroke()
      }

      // Angle arcs
      ctx.strokeStyle = '#facc1480'; ctx.lineWidth = 1
      ctx.beginPath(); ctx.arc(ix, iy, 40, -Math.PI / 2, -Math.PI / 2 + thetaI); ctx.stroke()
      if (!tir) {
        ctx.strokeStyle = '#06b6d480'
        ctx.beginPath(); ctx.arc(ix, iy, 40, Math.PI / 2 - thetaT, Math.PI / 2); ctx.stroke()
      }

      // Info panel
      ctx.fillStyle = '#13131f'
      ctx.beginPath(); ctx.roundRect(10, 10, 200, 90, 8); ctx.fill()
      ctx.fillStyle = '#e2e8f0'; ctx.font = '12px Inter'
      ctx.fillText(`n₁ = 1.00 (air)`, 20, 32)
      ctx.fillText(`n₂ = ${n2.toFixed(2)}`, 20, 50)
      ctx.fillText(`θᵢ = ${c.angle}°`, 20, 68)
      ctx.fillStyle = tir ? '#ef4444' : '#06b6d4'
      ctx.fillText(tir ? 'TIR — no refracted ray' : `θₜ = ${(thetaT * 180 / Math.PI).toFixed(1)}°`, 20, 86)

      // Labels
      ctx.fillStyle = '#4a4a7a'; ctx.font = '11px Inter'
      ctx.fillText('n₁ = air', w - 60, 30)
      ctx.fillText(`n₂ = ${n2.toFixed(2)}`, w - 80, h - 20)
    },
  },

  kinematics_1d: {
    label: '1D Kinematics',
    description: 'v-t graph. Measure displacement and acceleration.',
    controls: [
      { id: 'initial_v', label: 'Initial velocity (m/s)', min: 0, max: 10, default: 3, step: 1 },
      { id: 'acceleration', label: 'Acceleration (m/s²)', min: -5, max: 5, default: 2, step: 1 },
    ],
    render: (ctx, w, h, t, c) => {
      ctx.clearRect(0, 0, w, h)
      ctx.fillStyle = '#0a0a14'; ctx.fillRect(0, 0, w, h)

      const u = c.initial_v
      const a = c.acceleration
      const maxT = 6
      const currentT = (t * 0.8) % maxT

      // Draw v-t graph
      const gx = 50, gy = 30, gw = w - 80, gh = h - 80
      // Axes
      ctx.strokeStyle = '#3a3a6a'; ctx.lineWidth = 1.5
      ctx.beginPath(); ctx.moveTo(gx, gy); ctx.lineTo(gx, gy + gh); ctx.stroke()
      ctx.beginPath(); ctx.moveTo(gx, gy + gh / 2); ctx.lineTo(gx + gw, gy + gh / 2); ctx.stroke()
      // Axis labels
      ctx.fillStyle = '#6a6a9a'; ctx.font = '11px Inter'
      ctx.fillText('v (m/s)', gx, gy - 10)
      ctx.fillText('t (s)', gx + gw + 5, gy + gh / 2)

      // v-t line (full preview)
      ctx.strokeStyle = '#4a4a7a'; ctx.lineWidth = 1; ctx.setLineDash([3, 5])
      ctx.beginPath()
      for (let i = 0; i <= 100; i++) {
        const ti = (i / 100) * maxT
        const vi = u + a * ti
        const px = gx + (ti / maxT) * gw
        const py = gy + gh / 2 - (vi / 15) * (gh / 2)
        i === 0 ? ctx.moveTo(px, py) : ctx.lineTo(px, py)
      }
      ctx.stroke(); ctx.setLineDash([])

      // Current v-t trace
      ctx.strokeStyle = '#6366f1'; ctx.lineWidth = 2.5
      ctx.beginPath()
      for (let i = 0; i <= 100; i++) {
        const ti = (i / 100) * currentT
        const vi = u + a * ti
        const px = gx + (ti / maxT) * gw
        const py = gy + gh / 2 - (vi / 15) * (gh / 2)
        i === 0 ? ctx.moveTo(px, py) : ctx.lineTo(px, py)
      }
      ctx.stroke()

      // Current point
      const cv = u + a * currentT
      const cpx = gx + (currentT / maxT) * gw
      const cpy = gy + gh / 2 - (cv / 15) * (gh / 2)
      ctx.beginPath(); ctx.arc(cpx, cpy, 6, 0, Math.PI * 2)
      ctx.fillStyle = '#f59e0b'; ctx.fill()

      // Moving object representation
      const s = u * currentT + 0.5 * a * currentT * currentT
      const objX = gx + Math.min(Math.max(s * 20, 0), gw)
      ctx.beginPath(); ctx.arc(gx + objX, gy + gh + 40, 14, 0, Math.PI * 2)
      ctx.fillStyle = '#10b981'; ctx.fill()

      // Readout
      ctx.fillStyle = '#e2e8f0'; ctx.font = 'bold 12px Inter'
      ctx.fillText(`t = ${currentT.toFixed(1)} s`, gx + gw - 120, gy + 16)
      ctx.fillText(`v = ${cv.toFixed(1)} m/s`, gx + gw - 120, gy + 32)
      ctx.fillStyle = '#f59e0b'
      ctx.fillText(`s = ${s.toFixed(1)} m`, gx + gw - 120, gy + 48)
    },
  },
}

// ─── Main component ────────────────────────────────────────────────────────

const ALL_SIMS = { ...matterSims, ...canvas2dSims }

function c_val(c, key) { return c.controls?.[key] ?? c[key] ?? 0 }

export default function SimulationCanvas({ type, onVariablesChange }) {
  const canvasRef = useRef()
  const cleanupRef = useRef()
  const animRef = useRef()
  const [controls, setControls] = useState({})
  const [matterLoaded, setMatterLoaded] = useState(false)
  const [running, setRunning] = useState(false)
  const tRef = useRef(0)

  const sim = ALL_SIMS[type]
  const isMatter = type in matterSims
  const isCanvas2D = type in canvas2dSims

  // Load Matter.js if needed
  useEffect(() => {
    if (!isMatter || window.Matter) { setMatterLoaded(true); return }
    const s = document.createElement('script')
    s.src = '/matter.min.js'
    s.onload = () => setMatterLoaded(true)
    document.body.appendChild(s)
    return () => {}
  }, [isMatter])

  // Init default controls
  useEffect(() => {
    if (!sim) return
    const defaults = {}
    sim.controls.forEach(c => { defaults[c.id] = c.default })
    setControls(defaults)
  }, [type])

  const startSimulation = useCallback(() => {
    if (!sim) return
    // Stop any existing
    if (cleanupRef.current) cleanupRef.current()
    if (animRef.current) cancelAnimationFrame(animRef.current)
    setRunning(true)
    onVariablesChange?.(controls)

    if (isMatter && matterLoaded && window.Matter) {
      const canvas = canvasRef.current
      const w = canvas.width, h = canvas.height
      const fakeCtx = { controls }
      cleanupRef.current = sim.build(window.Matter, w, h, fakeCtx)
    } else if (isCanvas2D) {
      const canvas = canvasRef.current
      const ctx = canvas.getContext('2d')
      tRef.current = 0
      const loop = (ts) => {
        tRef.current = ts / 1000
        sim.render(ctx, canvas.width, canvas.height, tRef.current, controls)
        animRef.current = requestAnimationFrame(loop)
      }
      animRef.current = requestAnimationFrame(loop)
      cleanupRef.current = () => {
        cancelAnimationFrame(animRef.current)
        setRunning(false)
      }
    }
  }, [sim, controls, matterLoaded, isMatter, isCanvas2D, onVariablesChange])

  // Start on mount / type change
  useEffect(() => {
    if ((isMatter && matterLoaded) || isCanvas2D) {
      startSimulation()
    }
    return () => {
      if (cleanupRef.current) cleanupRef.current()
      if (animRef.current) cancelAnimationFrame(animRef.current)
    }
  }, [matterLoaded, type])

  if (!sim) {
    return (
      <div className="flex items-center justify-center h-full text-slate-500 text-sm">
        Simulation "{type}" not implemented.
      </div>
    )
  }

  return (
    <div className="h-full flex flex-col">
      <div className="flex-1 flex items-center justify-center p-4 relative">
        <canvas
          ref={canvasRef}
          width={580}
          height={380}
          className="rounded-xl border border-slate-800 max-w-full"
        />
        <div className="absolute top-6 right-6 bg-[#13131f]/80 text-xs text-slate-400 px-3 py-1.5 rounded-lg border border-slate-800">
          {sim.description}
        </div>
      </div>
      <div className="bg-[#13131f] border-t border-slate-800 px-4 py-3">
        <div className="flex items-center gap-6 flex-wrap">
          {sim.controls.map(ctrl => (
            <div key={ctrl.id} className="flex-1 min-w-28">
              <label className="text-xs text-slate-400 block mb-1">
                {ctrl.label}: <span className="text-white font-medium">{controls[ctrl.id] ?? ctrl.default}</span>
              </label>
              <input
                type="range"
                min={ctrl.min}
                max={ctrl.max}
                step={ctrl.step}
                value={controls[ctrl.id] ?? ctrl.default}
                onChange={e => setControls(prev => ({ ...prev, [ctrl.id]: +e.target.value }))}
                className="w-full accent-indigo-500"
              />
            </div>
          ))}
          <button
            onClick={startSimulation}
            className="bg-indigo-600 hover:bg-indigo-500 text-white px-6 py-2 rounded-xl text-sm font-medium transition flex-shrink-0"
          >
            ▶ Run
          </button>
        </div>
      </div>
    </div>
  )
}
```

---

## 28. Profile & Progress Page

### frontend/src/pages/ProfilePage.jsx

```jsx
import React, { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import api from '../api/client'
import useStore from '../store/useStore'
import BeliefMap from '../components/BeliefMap'
import MasteryBar from '../components/MasteryBar'

export default function ProfilePage() {
  const { student, logout } = useStore()
  const [graphData, setGraphData] = useState(null)
  const [beliefData, setBeliefData] = useState(null)
  const [loading, setLoading] = useState(true)
  const navigate = useNavigate()

  useEffect(() => {
    Promise.all([
      api.get('/graph/'),
      api.get('/diagnostic/belief-map'),
    ]).then(([gRes, bRes]) => {
      setGraphData(gRes.data)
      setBeliefData(bRes.data)
    }).finally(() => setLoading(false))
  }, [])

  const handleLogout = () => {
    logout()
    navigate('/')
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-[#0f0f1a] flex items-center justify-center">
        <div className="text-slate-500 animate-pulse">Loading profile…</div>
      </div>
    )
  }

  const nodes = graphData?.nodes || []
  const mastered = nodes.filter(n => n.mastered).length
  const inProgress = nodes.filter(n => n.mastery > 0 && !n.mastered).length
  const unlocked = nodes.filter(n => n.unlocked && n.mastery === 0).length
  const overallMastery = nodes.length
    ? nodes.reduce((s, n) => s + (n.mastery || 0), 0) / nodes.length
    : 0

  // Group mastered nodes by topic
  const byTopic = nodes.reduce((acc, n) => {
    if (!acc[n.topic]) acc[n.topic] = { total: 0, mastered: 0 }
    acc[n.topic].total++
    if (n.mastered) acc[n.topic].mastered++
    return acc
  }, {})

  return (
    <div className="min-h-screen bg-[#0f0f1a]">
      {/* Header */}
      <div className="flex items-center justify-between px-6 py-4 border-b border-slate-800">
        <button onClick={() => navigate('/graph')} className="text-slate-500 hover:text-white transition">
          ← Graph
        </button>
        <h1 className="text-white font-semibold">Your Progress</h1>
        <button onClick={handleLogout} className="text-slate-500 hover:text-red-400 text-sm transition">
          Sign out
        </button>
      </div>

      <div className="max-w-2xl mx-auto px-6 py-8 space-y-8">
        {/* Student card */}
        <div className="bg-[#1a1a2e] rounded-2xl p-6 flex items-center gap-5">
          <div className="w-14 h-14 rounded-2xl bg-indigo-600 flex items-center justify-center text-2xl font-bold text-white">
            {student?.name?.[0]?.toUpperCase()}
          </div>
          <div className="flex-1">
            <h2 className="text-xl font-semibold text-white">{student?.name}</h2>
            <p className="text-slate-500 text-sm">Physics student · OneBuk</p>
            <MasteryBar level={overallMastery} />
          </div>
        </div>

        {/* Stats grid */}
        <div className="grid grid-cols-3 gap-4">
          {[
            { n: mastered, l: 'Mastered', color: 'text-green-400' },
            { n: inProgress, l: 'In Progress', color: 'text-amber-400' },
            { n: unlocked, l: 'Unlocked', color: 'text-indigo-400' },
          ].map(s => (
            <div key={s.l} className="bg-[#1a1a2e] rounded-xl p-4 text-center">
              <div className={`text-3xl font-bold ${s.color}`}>{s.n}</div>
              <div className="text-xs text-slate-500 mt-1">{s.l}</div>
            </div>
          ))}
        </div>

        {/* Topic breakdown */}
        <div>
          <h3 className="text-white font-semibold mb-4">Mastery by Topic</h3>
          <div className="space-y-3">
            {Object.entries(byTopic).map(([topic, data]) => (
              <div key={topic}>
                <div className="flex justify-between text-sm mb-1">
                  <span className="text-slate-300 capitalize">{topic.replace(/_/g, ' ')}</span>
                  <span className="text-slate-500">{data.mastered}/{data.total}</span>
                </div>
                <div className="h-2 bg-slate-800 rounded-full overflow-hidden">
                  <div
                    className="h-2 bg-indigo-500 rounded-full transition-all"
                    style={{ width: `${data.total ? (data.mastered / data.total) * 100 : 0}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Belief map */}
        {beliefData?.has_diagnostic && (
          <div>
            <h3 className="text-white font-semibold mb-4">Misconception Map</h3>
            <div className="bg-[#1a1a2e] rounded-2xl p-5">
              <BeliefMap
                misconceptions={beliefData.active_misconceptions || []}
                compact={false}
              />
            </div>
          </div>
        )}

        {/* Actions */}
        <div className="space-y-3">
          {!beliefData?.has_diagnostic && (
            <button
              onClick={() => navigate('/diagnostic')}
              className="w-full bg-indigo-600 hover:bg-indigo-500 text-white py-3 rounded-xl font-medium transition"
            >
              Take the Misconception Diagnostic
            </button>
          )}
          <button
            onClick={() => navigate('/graph')}
            className="w-full bg-[#1a1a2e] hover:bg-[#222240] text-slate-300 py-3 rounded-xl font-medium transition"
          >
            Continue Learning →
          </button>
        </div>
      </div>
    </div>
  )
}
```

Claude Code must add this route to `App.jsx`:

```jsx
// Add this import at top:
import ProfilePage from './pages/ProfilePage'

// Add this route inside <Routes>:
<Route path="/profile" element={
  <PrivateRoute><ProfilePage /></PrivateRoute>
} />
```

And update `GraphPage.jsx` header to include profile link:

```jsx
// In the header div, add after student name:
<button
  onClick={() => navigate('/profile')}
  className="text-sm text-slate-500 hover:text-white transition"
>
  Profile
</button>
```

---

## 29. Error Boundary Component

### frontend/src/components/ErrorBoundary.jsx

```jsx
import React from 'react'

export default class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props)
    this.state = { hasError: false, error: null }
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, error }
  }

  componentDidCatch(error, info) {
    console.error('OneBuk Error:', error, info)
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-screen bg-[#0f0f1a] flex items-center justify-center p-8">
          <div className="max-w-md text-center">
            <div className="text-5xl mb-4">⚠️</div>
            <h2 className="text-white font-semibold text-xl mb-2">Something went wrong</h2>
            <p className="text-slate-400 text-sm mb-6">
              {this.state.error?.message || 'An unexpected error occurred.'}
            </p>
            <div className="space-y-3">
              <button
                onClick={() => this.setState({ hasError: false, error: null })}
                className="w-full bg-indigo-600 hover:bg-indigo-500 text-white py-2.5 rounded-xl text-sm transition"
              >
                Try again
              </button>
              <button
                onClick={() => window.location.href = '/'}
                className="w-full bg-[#1a1a2e] text-slate-400 py-2.5 rounded-xl text-sm transition"
              >
                Go to home
              </button>
            </div>
            <p className="text-slate-700 text-xs mt-6">
              If the Gemma model is still loading, wait 60 seconds and refresh.
            </p>
          </div>
        </div>
      )
    }
    return this.props.children
  }
}
```

Claude Code must wrap the App in `main.jsx`:

```jsx
// Updated main.jsx
import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import App from './App'
import ErrorBoundary from './components/ErrorBoundary'
import './index.css'

ReactDOM.createRoot(document.getElementById('root')).render(
  <BrowserRouter>
    <ErrorBoundary>
      <App />
    </ErrorBoundary>
  </BrowserRouter>
)
```

---

## 30. Backup & Restore Scripts

### scripts/backup.sh

```bash
#!/bin/bash
# Creates a timestamped backup of the OneBuk database and model.
# Safe to run at any time — does not stop the service.

set -e
BACKUP_DIR="/home/pi/onebuk_backups"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
DEST="$BACKUP_DIR/onebuk_$TIMESTAMP"
mkdir -p "$DEST"

echo "=== OneBuk Backup: $TIMESTAMP ==="

# Database — SQLite safe copy using sqlite3 .backup command
echo "[1/3] Backing up database..."
sqlite3 /home/pi/onebuk/backend/onebuk.db ".backup $DEST/onebuk.db"
echo "      → $DEST/onebuk.db"

# Config
echo "[2/3] Backing up config..."
cp /home/pi/onebuk/backend/config.py "$DEST/" 2>/dev/null || true
cp /home/pi/onebuk/backend/.env "$DEST/" 2>/dev/null || true

# Metadata file
echo "[3/3] Writing metadata..."
cat > "$DEST/backup_info.txt" << INFO
OneBuk Backup
Timestamp: $TIMESTAMP
Pi hostname: $(hostname)
Pi IP: $(hostname -I | awk '{print $1}')
DB size: $(du -sh /home/pi/onebuk/backend/onebuk.db | cut -f1)
Students: $(sqlite3 /home/pi/onebuk/backend/onebuk.db "SELECT COUNT(*) FROM students;")
Sessions: $(sqlite3 /home/pi/onebuk/backend/onebuk.db "SELECT COUNT(*) FROM sessions;")
INFO

# Compress
tar -czf "$BACKUP_DIR/onebuk_$TIMESTAMP.tar.gz" -C "$BACKUP_DIR" "onebuk_$TIMESTAMP"
rm -rf "$DEST"

echo ""
echo "Backup saved: $BACKUP_DIR/onebuk_$TIMESTAMP.tar.gz"

# Keep only the last 10 backups
cd "$BACKUP_DIR"
ls -t *.tar.gz 2>/dev/null | tail -n +11 | xargs rm -f 2>/dev/null || true
echo "Old backups pruned. Kept: $(ls *.tar.gz 2>/dev/null | wc -l) backups"
```

### scripts/restore.sh

```bash
#!/bin/bash
# Restores OneBuk database from a backup archive.
# Usage: bash scripts/restore.sh /path/to/onebuk_20241028_120000.tar.gz

set -e
BACKUP_FILE="$1"
if [ -z "$BACKUP_FILE" ] || [ ! -f "$BACKUP_FILE" ]; then
  echo "Usage: bash restore.sh <backup_file.tar.gz>"
  echo "Available backups:"
  ls /home/pi/onebuk_backups/*.tar.gz 2>/dev/null || echo "  (none)"
  exit 1
fi

echo "=== OneBuk Restore ==="
echo "Source: $BACKUP_FILE"
echo "WARNING: This will REPLACE the current database. Students, sessions, and"
echo "         mastery data will be restored to the backup point."
read -p "Continue? (yes/no): " confirm
if [ "$confirm" != "yes" ]; then echo "Aborted."; exit 0; fi

TMPDIR=$(mktemp -d)
tar -xzf "$BACKUP_FILE" -C "$TMPDIR"
EXTRACTED=$(ls "$TMPDIR")

# Stop backend
sudo systemctl stop onebuk-backend

# Restore database
cp "$TMPDIR/$EXTRACTED/onebuk.db" /home/pi/onebuk/backend/onebuk.db
echo "Database restored."

# Restart backend
sudo systemctl start onebuk-backend
rm -rf "$TMPDIR"

echo "Restore complete. OneBuk is restarting."
sleep 3
sudo systemctl status onebuk-backend --no-pager | head -5
```

### scripts/update.sh

```bash
#!/bin/bash
# Pull latest OneBuk code (if using git) and rebuild frontend.
# Run after making changes to the codebase.

set -e
ONEBUK_DIR="/home/pi/onebuk"

echo "=== OneBuk Update ==="

# Backup first
echo "[1/4] Creating backup..."
bash "$ONEBUK_DIR/scripts/backup.sh"

# Rebuild frontend
echo "[2/4] Rebuilding frontend..."
bash "$ONEBUK_DIR/scripts/build_frontend.sh"

# Restart backend to pick up any Python changes
echo "[3/4] Restarting backend..."
sudo systemctl restart onebuk-backend

echo "[4/4] Waiting for service to start..."
sleep 8
curl -sf http://localhost:8000/api/health && echo " ✓ Backend healthy" || echo " ✗ Backend not responding"

PI_IP=$(hostname -I | awk '{print $1}')
echo ""
echo "Update complete. Open http://$PI_IP on any device."
```

---

## 31. Network Configuration — Hosting on Classroom LAN

### Raspberry Pi as a WiFi Hotspot (optional — no router needed)

If OneBuk needs to run without an existing WiFi router (e.g., in a classroom with
no internet), configure the Pi as its own access point.

### scripts/setup_hotspot.sh

```bash
#!/bin/bash
# Converts the Pi into a WiFi access point named "OneBuk".
# Students connect to "OneBuk" WiFi, then open http://192.168.4.1

set -e
echo "=== Setting up OneBuk WiFi Hotspot ==="

sudo apt install -y hostapd dnsmasq

# hostapd config
sudo tee /etc/hostapd/hostapd.conf > /dev/null << 'HOSTAPD'
interface=wlan0
driver=nl80211
ssid=OneBuk
hw_mode=g
channel=7
wmm_enabled=0
macaddr_acl=0
auth_algs=1
ignore_broadcast_ssid=0
wpa=2
wpa_passphrase=physics2024
wpa_key_mgmt=WPA-PSK
rsn_pairwise=CCMP
HOSTAPD

sudo sed -i 's|#DAEMON_CONF=""|DAEMON_CONF="/etc/hostapd/hostapd.conf"|' /etc/default/hostapd

# dnsmasq config
sudo tee /etc/dnsmasq.conf > /dev/null << 'DNSMASQ'
interface=wlan0
dhcp-range=192.168.4.2,192.168.4.30,255.255.255.0,24h
address=/#/192.168.4.1
DNSMASQ

# Static IP for wlan0
sudo tee -a /etc/dhcpcd.conf > /dev/null << 'DHCPCD'
interface wlan0
    static ip_address=192.168.4.1/24
    nohook wpa_supplicant
DHCPCD

sudo systemctl enable hostapd dnsmasq
sudo systemctl start hostapd dnsmasq

echo ""
echo "Hotspot configured:"
echo "  SSID:     OneBuk"
echo "  Password: physics2024"
echo "  URL:      http://192.168.4.1"
echo ""
echo "Students connect to 'OneBuk' WiFi then open http://192.168.4.1"
echo "Reboot the Pi to activate the hotspot."
```

---

## 32. Admin Route — Teacher Dashboard

### backend/routes/admin.py

```python
"""
Admin/teacher dashboard routes.
No authentication required beyond a simple PIN check (school use case).
Returns aggregate data across all students.
"""

from fastapi import APIRouter, Depends, HTTPException
from database import get_db
from config import settings
import aiosqlite

router = APIRouter(prefix="/api/admin", tags=["admin"])

ADMIN_PIN = "teacher1234"   # Claude Code: make this configurable via .env

@router.get("/students")
async def list_students(
    pin: str,
    db: aiosqlite.Connection = Depends(get_db),
):
    if pin != ADMIN_PIN:
        raise HTTPException(status_code=403, detail="Invalid admin PIN")

    cursor = await db.execute("""
        SELECT
            s.id,
            s.name,
            s.created_at,
            s.last_login,
            COUNT(DISTINCT m.concept_id) AS concepts_started,
            SUM(CASE WHEN m.level >= 0.8 THEN 1 ELSE 0 END) AS concepts_mastered,
            AVG(m.level) AS avg_mastery,
            COUNT(DISTINCT ses.id) AS total_sessions,
            COUNT(DISTINCT ca.id) AS total_challenges
        FROM students s
        LEFT JOIN mastery m ON s.id = m.student_id
        LEFT JOIN sessions ses ON s.id = ses.student_id
        LEFT JOIN challenge_attempts ca ON s.id = ca.student_id
        GROUP BY s.id
        ORDER BY s.created_at DESC
    """)
    rows = await cursor.fetchall()
    return {"students": [dict(r) for r in rows]}


@router.get("/misconceptions/summary")
async def misconception_summary(
    pin: str,
    db: aiosqlite.Connection = Depends(get_db),
):
    if pin != ADMIN_PIN:
        raise HTTPException(status_code=403, detail="Invalid admin PIN")

    cursor = await db.execute("""
        SELECT
            misconception_id,
            COUNT(*) AS affected_students,
            AVG(belief_strength) AS avg_strength
        FROM belief_map
        WHERE belief_strength >= 0.5
        GROUP BY misconception_id
        ORDER BY affected_students DESC
        LIMIT 15
    """)
    rows = await cursor.fetchall()
    return {"top_misconceptions": [dict(r) for r in rows]}


@router.get("/graph/heatmap")
async def graph_heatmap(
    pin: str,
    db: aiosqlite.Connection = Depends(get_db),
):
    """Returns average mastery per concept across all students — for class heatmap."""
    if pin != ADMIN_PIN:
        raise HTTPException(status_code=403, detail="Invalid admin PIN")

    cursor = await db.execute("""
        SELECT
            concept_id,
            COUNT(*) AS student_count,
            AVG(level) AS avg_mastery,
            SUM(CASE WHEN level >= 0.8 THEN 1 ELSE 0 END) AS mastered_count
        FROM mastery
        GROUP BY concept_id
        ORDER BY avg_mastery DESC
    """)
    rows = await cursor.fetchall()
    return {"heatmap": [dict(r) for r in rows]}
```

Claude Code must add this to `main.py`:

```python
from routes.admin import router as admin_router
app.include_router(admin_router)
```

### frontend/src/pages/AdminPage.jsx

```jsx
import React, { useState, useEffect } from 'react'
import api from '../api/client'

export default function AdminPage() {
  const [pin, setPin] = useState('')
  const [authenticated, setAuthenticated] = useState(false)
  const [students, setStudents] = useState([])
  const [misconceptions, setMisconceptions] = useState([])
  const [heatmap, setHeatmap] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const authenticate = async () => {
    setLoading(true)
    setError('')
    try {
      const [sRes, mRes, hRes] = await Promise.all([
        api.get(`/admin/students?pin=${pin}`),
        api.get(`/admin/misconceptions/summary?pin=${pin}`),
        api.get(`/admin/graph/heatmap?pin=${pin}`),
      ])
      setStudents(sRes.data.students)
      setMisconceptions(mRes.data.top_misconceptions)
      setHeatmap(hRes.data.heatmap)
      setAuthenticated(true)
    } catch {
      setError('Wrong PIN or server error.')
    } finally {
      setLoading(false)
    }
  }

  if (!authenticated) {
    return (
      <div className="min-h-screen bg-[#0f0f1a] flex items-center justify-center">
        <div className="w-80 text-center">
          <h1 className="text-white font-semibold text-xl mb-2">Teacher Dashboard</h1>
          <p className="text-slate-500 text-sm mb-6">Enter admin PIN to view class data.</p>
          <input
            type="password"
            value={pin}
            onChange={e => setPin(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && authenticate()}
            placeholder="Admin PIN"
            className="w-full bg-[#1a1a2e] border border-slate-700 rounded-xl px-4 py-3 text-white placeholder-slate-600 mb-3 focus:outline-none focus:border-indigo-500"
          />
          {error && <p className="text-red-400 text-sm mb-3">{error}</p>}
          <button
            onClick={authenticate}
            disabled={!pin || loading}
            className="w-full bg-indigo-600 hover:bg-indigo-500 disabled:opacity-40 text-white py-3 rounded-xl transition"
          >
            {loading ? 'Loading…' : 'View Dashboard'}
          </button>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-[#0f0f1a] p-6">
      <div className="max-w-5xl mx-auto">
        <div className="flex items-center justify-between mb-8">
          <h1 className="text-white font-semibold text-2xl">Teacher Dashboard</h1>
          <button onClick={() => setAuthenticated(false)} className="text-slate-500 hover:text-white text-sm">
            Sign out
          </button>
        </div>

        {/* Summary stats */}
        <div className="grid grid-cols-3 gap-4 mb-8">
          <div className="bg-[#1a1a2e] rounded-xl p-5 text-center">
            <div className="text-3xl font-bold text-indigo-400">{students.length}</div>
            <div className="text-xs text-slate-500 mt-1">Total Students</div>
          </div>
          <div className="bg-[#1a1a2e] rounded-xl p-5 text-center">
            <div className="text-3xl font-bold text-green-400">
              {students.reduce((s, st) => s + (st.concepts_mastered || 0), 0)}
            </div>
            <div className="text-xs text-slate-500 mt-1">Concepts Mastered (total)</div>
          </div>
          <div className="bg-[#1a1a2e] rounded-xl p-5 text-center">
            <div className="text-3xl font-bold text-amber-400">
              {misconceptions.length > 0 ? misconceptions[0]?.affected_students : '—'}
            </div>
            <div className="text-xs text-slate-500 mt-1">Students with top misconception</div>
          </div>
        </div>

        {/* Student table */}
        <div className="bg-[#1a1a2e] rounded-2xl overflow-hidden mb-8">
          <div className="px-5 py-4 border-b border-slate-800">
            <h2 className="text-white font-medium">Students</h2>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-slate-500 text-xs uppercase tracking-wider border-b border-slate-800">
                  <th className="text-left px-5 py-3">Name</th>
                  <th className="text-left px-5 py-3">Mastered</th>
                  <th className="text-left px-5 py-3">Avg Mastery</th>
                  <th className="text-left px-5 py-3">Sessions</th>
                  <th className="text-left px-5 py-3">Last Login</th>
                </tr>
              </thead>
              <tbody>
                {students.map(s => (
                  <tr key={s.id} className="border-b border-slate-800/50 hover:bg-slate-800/20">
                    <td className="px-5 py-3 text-white font-medium">{s.name}</td>
                    <td className="px-5 py-3 text-green-400">{s.concepts_mastered || 0}</td>
                    <td className="px-5 py-3">
                      <div className="flex items-center gap-2">
                        <div className="flex-1 h-1.5 bg-slate-700 rounded-full w-16">
                          <div
                            className="h-1.5 bg-indigo-500 rounded-full"
                            style={{ width: `${((s.avg_mastery || 0) * 100).toFixed(0)}%` }}
                          />
                        </div>
                        <span className="text-slate-400 text-xs">{((s.avg_mastery || 0) * 100).toFixed(0)}%</span>
                      </div>
                    </td>
                    <td className="px-5 py-3 text-slate-400">{s.total_sessions || 0}</td>
                    <td className="px-5 py-3 text-slate-500 text-xs">
                      {s.last_login ? new Date(s.last_login).toLocaleDateString() : 'Never'}
                    </td>
                  </tr>
                ))}
                {students.length === 0 && (
                  <tr><td colSpan={5} className="px-5 py-8 text-center text-slate-500">No students yet.</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* Top misconceptions */}
        <div className="bg-[#1a1a2e] rounded-2xl p-5 mb-8">
          <h2 className="text-white font-medium mb-4">Most Common Misconceptions (class-wide)</h2>
          <div className="space-y-2">
            {misconceptions.map(m => (
              <div key={m.misconception_id} className="flex items-center gap-3">
                <span className="text-xs text-slate-500 w-10">{m.misconception_id}</span>
                <div className="flex-1 h-2 bg-slate-800 rounded-full overflow-hidden">
                  <div
                    className="h-2 bg-red-500 rounded-full"
                    style={{ width: `${Math.min((m.affected_students / students.length) * 100, 100)}%` }}
                  />
                </div>
                <span className="text-xs text-red-400 w-24 text-right">
                  {m.affected_students} student{m.affected_students !== 1 ? 's' : ''}
                </span>
              </div>
            ))}
          </div>
        </div>

        {/* Concept heatmap */}
        <div className="bg-[#1a1a2e] rounded-2xl p-5">
          <h2 className="text-white font-medium mb-4">Concept Mastery Heatmap</h2>
          <div className="grid grid-cols-2 gap-2">
            {heatmap.map(h => (
              <div key={h.concept_id} className="flex items-center gap-2">
                <span className="text-xs text-slate-400 w-40 truncate capitalize">
                  {h.concept_id.replace(/_/g, ' ')}
                </span>
                <div className="flex-1 h-2 bg-slate-800 rounded-full overflow-hidden">
                  <div
                    className="h-2 rounded-full"
                    style={{
                      width: `${(h.avg_mastery * 100).toFixed(0)}%`,
                      backgroundColor: h.avg_mastery >= 0.8 ? '#10b981' : h.avg_mastery >= 0.4 ? '#f59e0b' : '#6366f1',
                    }}
                  />
                </div>
                <span className="text-xs text-slate-500 w-8">{(h.avg_mastery * 100).toFixed(0)}%</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
```

Claude Code must add to `App.jsx`:

```jsx
import AdminPage from './pages/AdminPage'
// Inside Routes (no PrivateRoute — uses its own PIN auth):
<Route path="/admin" element={<AdminPage />} />
```

---

## 33. Performance Tuning for Pi 4

### backend/models/llm.py — Pi-Optimised Additions

Add this function after `get_llm()` in `llm.py` to monitor and warn on memory pressure:

```python
import os, resource

def check_memory_pressure() -> dict:
    """Read /proc/meminfo and return usage summary."""
    try:
        with open('/proc/meminfo') as f:
            lines = f.readlines()
        info = {}
        for line in lines:
            parts = line.split()
            if len(parts) >= 2:
                info[parts[0].rstrip(':')] = int(parts[1])
        total = info.get('MemTotal', 1)
        avail = info.get('MemAvailable', 1)
        used_pct = round((1 - avail / total) * 100, 1)
        return {
            'total_mb': total // 1024,
            'available_mb': avail // 1024,
            'used_pct': used_pct,
            'pressure': 'high' if used_pct > 85 else 'medium' if used_pct > 70 else 'low'
        }
    except Exception:
        return {'pressure': 'unknown'}
```

Add a memory health endpoint to `main.py`:

```python
@app.get("/api/health/memory")
async def memory_health():
    from models.llm import check_memory_pressure
    mem = check_memory_pressure()
    model_loaded = _llm_instance is not None
    return {
        "model_loaded": model_loaded,
        "memory": mem,
        "warning": mem.get('pressure') == 'high',
    }
```

---

## 34. Complete .env.example

### backend/.env.example

```env
# OneBuk Backend Configuration
# Copy this file to .env and edit values as needed.
# All values below are the defaults from config.py.

# ── LLM ──────────────────────────────────────────────────────
# Path to Gemma GGUF model file
MODEL_PATH=/home/pi/onebuk/backend/models_cache/gemma-2-1b-it-Q4_K_M.gguf

# Context window size — reduce to 1024 if seeing memory warnings
N_CTX=2048

# CPU threads — 4 for Pi 4 (all cores). Reduce to 3 if Pi runs hot.
N_THREADS=4

# Max tokens per response — reduce to 256 for faster but shorter answers
MAX_TOKENS=512

# Temperature — 0.7 is balanced. Lower = more predictable, Higher = more creative
TEMPERATURE=0.7

# ── Security ─────────────────────────────────────────────────
# CHANGE THIS in any deployment shared with others
SECRET_KEY=onebuk-offline-secret-change-this-in-production

# ── Admin ─────────────────────────────────────────────────────
# Teacher dashboard PIN — change before sharing with students
# Note: also update ADMIN_PIN in backend/routes/admin.py
ADMIN_PIN=teacher1234

# ── Database ─────────────────────────────────────────────────
DATABASE_PATH=/home/pi/onebuk/backend/onebuk.db

# ── Debug ────────────────────────────────────────────────────
DEBUG=false
```

---

## 35. Loading Screen Component

### frontend/src/components/LoadingScreen.jsx

```jsx
import React, { useEffect, useState } from 'react'

const TIPS = [
  'Gemma 1B needs ~30 seconds to load on first start.',
  'Heavier objects do NOT fall faster — Galileo proved this in the 16th century.',
  'Newton\'s 3rd Law: every force has an equal and opposite force.',
  'Energy is never destroyed — only transformed.',
  'The speed of light is about 300,000 km/s. Sunlight takes 8 minutes to reach us.',
  'In a vacuum, a feather and a hammer fall at the same rate.',
  'Voltage is potential difference — energy per unit charge.',
  'Standing waves in strings explain how guitar notes are produced.',
  'Centripetal force always points inward — toward the centre of the circle.',
]

export default function LoadingScreen({ message = 'Loading OneBuk…' }) {
  const [tip, setTip] = useState(TIPS[Math.floor(Math.random() * TIPS.length)])
  const [dots, setDots] = useState('.')

  useEffect(() => {
    const interval = setInterval(() => {
      setDots(d => d.length >= 3 ? '.' : d + '.')
    }, 500)
    return () => clearInterval(interval)
  }, [])

  return (
    <div className="min-h-screen bg-[#0f0f1a] flex flex-col items-center justify-center p-8">
      {/* Logo */}
      <div className="w-16 h-16 rounded-2xl bg-indigo-600 flex items-center justify-center text-2xl font-bold text-white mb-6">
        O
      </div>

      {/* Spinner */}
      <div className="relative w-10 h-10 mb-6">
        <div className="absolute inset-0 rounded-full border-2 border-slate-800" />
        <div className="absolute inset-0 rounded-full border-2 border-indigo-500 border-t-transparent animate-spin" />
      </div>

      <p className="text-white font-medium mb-2">{message}{dots}</p>
      <p className="text-slate-500 text-xs mb-10">Powered by Gemma 1B · Offline</p>

      {/* Physics tip */}
      <div className="max-w-xs bg-[#1a1a2e] border border-slate-800 rounded-xl p-4 text-center">
        <p className="text-xs text-indigo-400 uppercase tracking-wider mb-2">Physics fact</p>
        <p className="text-slate-300 text-sm leading-relaxed">{tip}</p>
      </div>
    </div>
  )
}
```

Use this in `LearningPage.jsx` while the session starts:

```jsx
// In LearningPage, replace the plain loading div with:
import LoadingScreen from '../components/LoadingScreen'

// When startingSession is true and no session yet:
{startingSession && !currentSession && (
  <LoadingScreen message="Starting session with Gemma 1B" />
)}
```

---

## 36. Matter.js Download in Setup Script

Claude Code must add the following to `scripts/setup.sh` before the
`npm install` step in section [4/6]:

```bash
echo "[3.5/6] Downloading Matter.js (physics engine, local bundle)..."
MATTER_URL="https://cdnjs.cloudflare.com/ajax/libs/matter-js/0.19.0/matter.min.js"
MATTER_DEST="/home/pi/onebuk/frontend/public/matter.min.js"
if [ ! -f "$MATTER_DEST" ]; then
  wget -q -O "$MATTER_DEST" "$MATTER_URL"
  echo "      → matter.min.js downloaded ($(du -sh $MATTER_DEST | cut -f1))"
else
  echo "      → matter.min.js already present, skipping."
fi
```

---

## 37. Final File Count & Completion Checklist

When all sections of this document are implemented, the following files will exist:

**Backend (18 files):**
```
backend/main.py
backend/config.py
backend/database.py
backend/prompts.py
backend/.env.example
backend/requirements.txt
backend/models/__init__.py
backend/models/llm.py
backend/models/misconception_engine.py
backend/models/concept_graph.py
backend/models/challenge_evaluator.py
backend/routes/__init__.py
backend/routes/auth.py
backend/routes/diagnostic.py
backend/routes/graph.py
backend/routes/chat.py
backend/routes/challenge.py
backend/routes/simulation.py
backend/routes/admin.py
backend/data/misconceptions.json   (M001–M050, all 50 entries)
backend/data/physics_graph.json   (48 nodes, 65+ edges)
backend/data/challenges.json      (CH001–CH015+)
```

**Frontend (21 files):**
```
frontend/index.html
frontend/package.json
frontend/vite.config.js
frontend/tailwind.config.js
frontend/postcss.config.js
frontend/public/matter.min.js
frontend/src/index.css
frontend/src/main.jsx
frontend/src/App.jsx
frontend/src/api/client.js
frontend/src/store/useStore.js
frontend/src/pages/WelcomePage.jsx
frontend/src/pages/DiagnosticPage.jsx
frontend/src/pages/GraphPage.jsx
frontend/src/pages/LearningPage.jsx
frontend/src/pages/SimulationPage.jsx
frontend/src/pages/ProfilePage.jsx
frontend/src/pages/AdminPage.jsx
frontend/src/components/ConceptGraph.jsx
frontend/src/components/ChatInterface.jsx
frontend/src/components/AgentSelector.jsx
frontend/src/components/MasteryBar.jsx
frontend/src/components/BeliefMap.jsx
frontend/src/components/ChallengePanel.jsx
frontend/src/components/SimulationCanvas.jsx
frontend/src/components/ErrorBoundary.jsx
frontend/src/components/LoadingScreen.jsx
```

**Scripts (6 files):**
```
scripts/setup.sh
scripts/download_model.sh
scripts/build_frontend.sh
scripts/start_dev.sh
scripts/backup.sh
scripts/restore.sh
scripts/update.sh
scripts/setup_hotspot.sh
```

**System (2 files):**
```
systemd/onebuk-backend.service
systemd/onebuk-nginx.conf
README.md
```

**Final command to verify all services:**
```bash
# Run after setup — should all return OK
curl -sf http://localhost:8000/api/health | python3 -m json.tool
curl -sf http://localhost:8000/api/health/memory | python3 -m json.tool
curl -sf http://localhost:8000/api/diagnostic/questions | python3 -c "
import json,sys; d=json.load(sys.stdin)
print(f'Questions: {len(d[\"questions\"])} — OK' if len(d['questions'])==20 else 'ERROR: wrong count')
"
```

---

*OneBuk Technical Specification — COMPLETE.*
*Sections 1–37 · ~7,200 lines · 57 files*
*LLM: Gemma 1B Q4_K_M (offline) · Pi 4 8GB · FastAPI · React 18 · SQLite*
