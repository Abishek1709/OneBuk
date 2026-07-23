# OneBuk — MASTER BUILD INSTRUCTIONS
## Claude Code reads THIS FILE FIRST before any other document.

---

> This document is the authoritative build guide for OneBuk.
> It resolves all conflicts between earlier documents, fills every gap,
> and gives you the exact reading order and implementation sequence.
> Every file here takes priority over anything in the three spec documents.

---

## READING ORDER

Read and implement documents in this exact order:

```
1. THIS FILE (ONEBUK_MASTER.md) — read completely before touching anything
2. ONEBUK_TECHNICAL_SPEC.md    — main backend + frontend (implement as written,
                                  EXCEPT files marked OVERRIDDEN below)
3. ONEBUK_PDF_GRAPH_PIPELINE.md — PDF pipeline (implement as written,
                                   EXCEPT files marked OVERRIDDEN below)
4. ONEBUK_SMART_GRAPH.md        — smart graph system (implement as written,
                                   these override conflicting files from doc 3)
```

---

## CONFLICT RESOLUTION — Which File Wins

When docs define the same file, this table is authoritative:

| File | Use this doc | Ignore this doc |
|------|-------------|-----------------|
| `backend/pipeline/concept_extractor.py` | SMART_GRAPH §4 (`candidate_extractor.py`) | PDF_PIPELINE §6 |
| `backend/pipeline/ingest_orchestrator.py` | SMART_GRAPH §8 | PDF_PIPELINE §9 |
| `backend/routes/chat.py` | **THIS FILE §6** | TECHNICAL_SPEC |
| `backend/prompts.py` | **DELETED** — do not create | TECHNICAL_SPEC |
| `backend/models/llm.py` | **THIS FILE §3** | TECHNICAL_SPEC |
| `backend/database.py` | **THIS FILE §4** | TECHNICAL_SPEC |
| `scripts/download_model.sh` | **THIS FILE §2** | TECHNICAL_SPEC |
| `config.py` N_CTX value | **THIS FILE §2** | TECHNICAL_SPEC |

---

## 1. FILE GAPS — Create These (Not in Any Other Doc)

### backend/pipeline/__init__.py
```python
# Makes pipeline/ a Python package
```

### backend/engine/__init__.py
```python
# Makes engine/ a Python package
```

---

## 2. Gemma 3 1B — Model Upgrade

**Replace `scripts/download_model.sh` entirely:**

```bash
#!/bin/bash
set -e

MODEL_DIR="/home/pi/onebuk/backend/models_cache"
MODEL_FILE="$MODEL_DIR/gemma-3-1b-it-Q4_K_M.gguf"
MODEL_URL="https://huggingface.co/bartowski/gemma-3-1b-it-GGUF/resolve/main/gemma-3-1b-it-Q4_K_M.gguf"

mkdir -p "$MODEL_DIR"

if [ -f "$MODEL_FILE" ]; then
  echo "Model already exists. Skipping download."
  exit 0
fi

echo "Downloading Gemma 3 1B IT Q4_K_M (~750MB)..."
echo "This is a one-time download. The model runs fully offline after this."
wget -c -O "$MODEL_FILE" "$MODEL_URL" --show-progress

echo "Model downloaded: $MODEL_FILE ($(du -sh $MODEL_FILE | cut -f1))"
```

**In `backend/config.py`, change these values:**

```python
MODEL_PATH: str = str(BASE_DIR / "models_cache" / "gemma-3-1b-it-Q4_K_M.gguf")
N_CTX: int = 4096        # Gemma 3 1B supports 32K but we cap at 4096 for Pi RAM
N_THREADS: int = 4
N_GPU_LAYERS: int = 0
MAX_TOKENS: int = 512
```

**Memory budget update (Pi 4, 8GB):**

| Component | RAM |
|-----------|-----|
| OS | ~400MB |
| Gemma 3 1B Q4_K_M | ~950MB |
| MiniLM embedding model | ~180MB |
| FastAPI + Python | ~120MB |
| NetworkX graph | ~30MB |
| SQLite | ~15MB |
| **Total peak** | **~1.7GB** — comfortable on 8GB |

---

## 3. Updated LLM Engine — `backend/models/llm.py`

**Full replacement. Uses Gemma 3 1B. Context window 4096.**

```python
"""
Singleton LLM wrapper — Gemma 3 1B via llama-cpp-python.
Gemma 3 uses the same IT chat format as Gemma 2:
  <start_of_turn>user\n{message}<end_of_turn>\n<start_of_turn>model\n
Context window: 4096 tokens (2× Gemma 2's 2048).
"""

import asyncio
import logging
from pathlib import Path
from llama_cpp import Llama
from config import settings

logger = logging.getLogger("onebuk.llm")

_llm_instance: Llama | None = None


def get_llm() -> Llama:
    global _llm_instance
    if _llm_instance is None:
        model_path = Path(settings.MODEL_PATH)
        if not model_path.exists():
            raise FileNotFoundError(
                f"Model not found: {settings.MODEL_PATH}\n"
                "Run: bash scripts/download_model.sh"
            )
        logger.info(f"Loading Gemma 3 1B from {model_path}...")
        _llm_instance = Llama(
            model_path=str(model_path),
            n_ctx=settings.N_CTX,
            n_threads=settings.N_THREADS,
            n_gpu_layers=settings.N_GPU_LAYERS,
            verbose=False,
            chat_format="gemma",
        )
        logger.info("Gemma 3 1B loaded.")
    return _llm_instance


def unload_llm():
    """Free Gemma from RAM — call before loading large embedding batches."""
    global _llm_instance
    import gc
    _llm_instance = None
    gc.collect()
    logger.info("Gemma 3 1B unloaded from RAM.")


def build_gemma_prompt(system_prompt: str, history: list[dict], user_message: str) -> str:
    """
    Gemma 3 IT format (same as Gemma 2):
      <start_of_turn>user\n{message}<end_of_turn>\n<start_of_turn>model\n
    System prompt is prepended to the first user message.
    """
    parts = []
    if history:
        for i, msg in enumerate(history):
            role = "user" if msg["role"] == "user" else "model"
            content = (
                f"{system_prompt}\n\n{msg['content']}"
                if i == 0 and role == "user"
                else msg["content"]
            )
            parts.append(f"<start_of_turn>{role}\n{content}<end_of_turn>")
        parts.append(f"<start_of_turn>user\n{user_message}<end_of_turn>")
    else:
        parts.append(
            f"<start_of_turn>user\n{system_prompt}\n\n{user_message}<end_of_turn>"
        )
    parts.append("<start_of_turn>model\n")
    return "\n".join(parts)


async def generate_response(
    system_prompt: str,
    history: list[dict],
    user_message: str,
    max_tokens: int = None,
) -> str:
    def _run():
        llm = get_llm()
        prompt = build_gemma_prompt(system_prompt, history, user_message)
        out = llm(
            prompt,
            max_tokens=max_tokens or settings.MAX_TOKENS,
            temperature=settings.TEMPERATURE,
            top_p=settings.TOP_P,
            repeat_penalty=settings.REPEAT_PENALTY,
            stop=["<end_of_turn>", "<start_of_turn>"],
        )
        return out["choices"][0]["text"].strip()

    return await asyncio.to_thread(_run)


async def generate_streaming(
    system_prompt: str,
    history: list[dict],
    user_message: str,
):
    """Async generator yielding text chunks via SSE."""
    import asyncio
    queue: asyncio.Queue = asyncio.Queue()
    loop = asyncio.get_event_loop()

    def _stream():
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
            loop.call_soon_threadsafe(queue.put_nowait, None)

    loop.run_in_executor(None, _stream)
    while True:
        chunk = await queue.get()
        if chunk is None:
            break
        yield chunk


def check_memory_pressure() -> dict:
    try:
        with open("/proc/meminfo") as f:
            info = {}
            for line in f:
                parts = line.split()
                if len(parts) >= 2:
                    info[parts[0].rstrip(":")] = int(parts[1])
        total = info.get("MemTotal", 1)
        avail = info.get("MemAvailable", 1)
        used_pct = round((1 - avail / total) * 100, 1)
        return {
            "total_mb": total // 1024,
            "available_mb": avail // 1024,
            "used_pct": used_pct,
            "pressure": "high" if used_pct > 85 else "medium" if used_pct > 70 else "low",
        }
    except Exception:
        return {"pressure": "unknown"}
```

---

## 4. Updated Database Schema — `backend/database.py`

**Add `narrative TEXT` to the sessions table.** Replace the sessions table definition
inside `init_db()` with this:

```python
        # Chat sessions — narrative column added for Learner Narrative engine
        await db.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id      INTEGER NOT NULL REFERENCES students(id),
                concept_id      TEXT NOT NULL,
                agent_hint      TEXT DEFAULT 'socratic',
                narrative       TEXT DEFAULT '',
                started_at      TEXT DEFAULT (datetime('now')),
                ended_at        TEXT,
                turns           INTEGER DEFAULT 0
            )
        """)
```

Also add this migration helper at the bottom of `init_db()` to handle existing DBs:

```python
        # Migration: add narrative column if it doesn't exist yet
        try:
            await db.execute("ALTER TABLE sessions ADD COLUMN narrative TEXT DEFAULT ''")
            await db.commit()
        except Exception:
            pass  # Column already exists — safe to ignore
```

---

## 5. Learner Narrative Engine — THREE NEW FILES

These three files implement the tutoring redesign from the architecture document.
They replace the old 5-agent fixed-prompt system entirely.

### `backend/engine/learner_narrative.py`

```python
"""
The Learner Narrative — a natural-language document representing the tutor's
evolving understanding of the student. Updated by the LLM each turn.

This replaces the old 5-agent fixed-prompt system.
Instead of picking a persona, the AI reads a prose account of THIS specific
student and responds from genuine understanding.
"""

from dataclasses import dataclass, field


@dataclass
class LearnerNarrative:
    """
    A natural-language document the LLM reads and rewrites every turn.
    Not a struct. Not a scoreboard. A description of a human learner.
    """
    session_id: int
    concept_id: str
    concept_label: str
    agent_hint: str = "socratic"    # style preference — influences but does not control

    # The narrative itself — plain prose, 150–300 words
    text: str = ""

    # Recent conversation turns (last 4, for immediate context)
    recent_exchanges: list = field(default_factory=list)

    # Session state
    turn_count: int = 0
    is_first_turn: bool = True

    def update(self, new_text: str):
        """Replace the narrative with the LLM's updated version."""
        self.text = new_text.strip()
        self.turn_count += 1
        self.is_first_turn = False

    def add_exchange(self, student_input: str, tutor_response: str):
        """Track recent exchanges. Keep last 4."""
        self.recent_exchanges.append({
            "student": student_input,
            "tutor": tutor_response,
        })
        if len(self.recent_exchanges) > 4:
            self.recent_exchanges.pop(0)

    def get_exchange_context(self) -> str:
        """Format recent exchanges for prompt injection."""
        if not self.recent_exchanges:
            return "(This is the first message in the session.)"
        lines = []
        for ex in self.recent_exchanges:
            lines.append(f"Student: {ex['student']}")
            lines.append(f"Tutor: {ex['tutor']}")
        return "\n".join(lines)

    def get_initial_text(self) -> str:
        """
        Starting narrative before any turns.
        Tells the LLM what we know at session start.
        """
        hint_descriptions = {
            "socratic":    "prefers to be guided with questions rather than given answers",
            "storyteller": "engages well with real-world stories and analogies",
            "skeptic":     "responds well to intellectual challenge and pushback",
            "coach":       "benefits from encouragement and clear step-by-step guidance",
            "rigorous":    "wants precise definitions and formal derivations",
        }
        style_note = hint_descriptions.get(
            self.agent_hint,
            "no specific style preference indicated"
        )
        return (
            f"Session just started. The student is about to learn: {self.concept_label}. "
            f"I know almost nothing about this student yet. "
            f"Their stated style preference: {style_note}. "
            f"I should begin by understanding what they already know and where they are confused "
            f"before deciding how to teach."
        )

    def to_db_string(self) -> str:
        """Serialise for storage in sessions.narrative column."""
        return self.text

    @classmethod
    def from_db_string(
        cls,
        session_id: int,
        concept_id: str,
        concept_label: str,
        agent_hint: str,
        narrative_text: str,
        recent_exchanges: list,
        turn_count: int,
    ) -> "LearnerNarrative":
        """Reconstruct from DB row."""
        obj = cls(
            session_id=session_id,
            concept_id=concept_id,
            concept_label=concept_label,
            agent_hint=agent_hint,
        )
        obj.text = narrative_text or obj.get_initial_text()
        obj.recent_exchanges = recent_exchanges or []
        obj.turn_count = turn_count or 0
        obj.is_first_turn = (turn_count == 0)
        return obj
```

### `backend/engine/context_composer.py`

```python
"""
Builds the two prompts used per tutoring turn:
  - INTERPRET prompt: LLM updates its understanding of the student
  - TUTOR prompt: LLM responds as a tutor from that understanding

Also assembles RAG context from the book chunks (if any books are ingested).
The quality of tutoring depends almost entirely on context quality.
"""

import logging
from engine.learner_narrative import LearnerNarrative

logger = logging.getLogger("onebuk.context")


# ─── Interpret prompt ─────────────────────────────────────────────────────────

INTERPRET_PROMPT_TEMPLATE = """You are an experienced tutor reflecting on what you just learned about your student.

CONCEPT BEING TAUGHT: {concept_label}

YOUR CURRENT UNDERSTANDING OF THIS STUDENT:
---
{narrative_text}
---

RECENT CONVERSATION:
{exchange_context}

THE STUDENT JUST SAID:
"{student_input}"

Update your understanding of this student. Write a revised account of 150–250 words covering:
- What they currently understand and how you know this
- What they are confused about and what that confusion looks like specifically
- What has been tried so far and whether it helped
- What you think they need next and why

Rules:
- Write as a tutor's internal notes, not a report
- Be honest about what you genuinely infer versus what you are guessing
- Do not pad with generic observations — only write what this specific student's responses reveal
- If this is the first turn and you know very little, say so honestly"""


# ─── Tutor prompt ─────────────────────────────────────────────────────────────

TUTOR_PROMPT_TEMPLATE = """You are a tutor working one-on-one with a student on: {concept_label}

YOUR UNDERSTANDING OF THIS STUDENT RIGHT NOW:
---
{narrative_text}
---

{rag_block}RECENT CONVERSATION:
{exchange_context}

THE STUDENT JUST SAID:
"{student_input}"

Respond as their tutor. Do whatever most helps THIS student progress right now.
That might be: explaining something, asking a question, offering a different angle,
giving a concrete example, simplifying, gently correcting, challenging a wrong assumption,
or expressing support.

Style hint: {style_hint}

Rules:
- Under 80 words
- Do not ask a question unless you genuinely want a specific answer
- If they need explanation, explain — do not default to asking questions
- If they are wrong, help them discover why rather than just telling them
- Be direct and warm
- Never mention that you have "notes" or an "understanding" of the student"""


# ─── RAG block ───────────────────────────────────────────────────────────────

RAG_BLOCK_TEMPLATE = """RELEVANT TEXTBOOK PASSAGES:
---
{rag_text}
---

"""

STYLE_HINTS = {
    "socratic":    "guide with questions; never give direct answers unless the student is stuck for 3+ turns",
    "storyteller": "ground explanations in vivid real-world stories and analogies",
    "skeptic":     "challenge their reasoning; push them to defend and deepen every statement",
    "coach":       "acknowledge effort before redirecting; celebrate specifics of what was correct",
    "rigorous":    "use precise mathematical/technical language; insist on correct units and notation",
}


class ContextComposer:

    def build_interpret_prompt(
        self,
        narrative: LearnerNarrative,
        student_input: str,
    ) -> str:
        """Build the interpretation prompt for Act 1."""
        current_text = (
            narrative.text
            if narrative.text and not narrative.is_first_turn
            else narrative.get_initial_text()
        )
        return INTERPRET_PROMPT_TEMPLATE.format(
            concept_label=narrative.concept_label,
            narrative_text=current_text,
            exchange_context=narrative.get_exchange_context(),
            student_input=student_input,
        )

    def build_tutor_prompt(
        self,
        narrative: LearnerNarrative,
        student_input: str,
        rag_context: str = "",
    ) -> str:
        """Build the tutoring prompt for Act 2."""
        rag_block = (
            RAG_BLOCK_TEMPLATE.format(rag_text=rag_context)
            if rag_context.strip()
            else ""
        )
        style_hint = STYLE_HINTS.get(narrative.agent_hint, STYLE_HINTS["socratic"])

        return TUTOR_PROMPT_TEMPLATE.format(
            concept_label=narrative.concept_label,
            narrative_text=narrative.text or narrative.get_initial_text(),
            rag_block=rag_block,
            exchange_context=narrative.get_exchange_context(),
            student_input=student_input,
            style_hint=style_hint,
        )

    async def get_rag_context(
        self,
        focus_text: str,
        db,
        top_k: int = 2,
    ) -> str:
        """
        Retrieve relevant textbook passages for the current tutoring focus.
        Returns empty string if no books are ingested (graceful fallback).
        """
        try:
            # Check if any books exist
            cursor = await db.execute(
                "SELECT COUNT(*) as n FROM book_sources WHERE status='complete'"
            )
            row = await cursor.fetchone()
            if not row or row["n"] == 0:
                return ""

            from pipeline.embedding_engine import EmbeddingEngine
            engine = EmbeddingEngine()
            results = await engine.semantic_search(
                query=focus_text,
                db=db,
                top_k=top_k,
                content_types=["text", "definition", "example"],
            )
            if not results:
                return ""

            parts = []
            for r in results:
                if r["score"] < 0.55:   # Only include genuinely relevant passages
                    continue
                source = f"[{r['chapter']} › {r['section']}]"
                parts.append(f"{source}\n{r['content'][:300]}")

            return "\n\n".join(parts)
        except Exception as e:
            logger.debug(f"RAG retrieval skipped: {e}")
            return ""
```

### `backend/engine/tutoring_core.py`

```python
"""
The per-turn tutoring loop.

Two reasoning acts per turn:
  Act 1 — Interpret: LLM updates the Learner Narrative
  Act 2 — Tutor: LLM responds from that updated understanding

No phase machine. No move selection. No routing.
The intelligence is entirely in the prompts and the accumulated narrative.
"""

import json
import logging
import aiosqlite
from engine.learner_narrative import LearnerNarrative
from engine.context_composer import ContextComposer
from models.llm import generate_response, generate_streaming

logger = logging.getLogger("onebuk.tutoring")

composer = ContextComposer()


async def start_session(
    session_id: int,
    student_id: int,
    concept_id: str,
    concept_label: str,
    concept_description: str,
    agent_hint: str,
    active_misconceptions: list[str],
    db: aiosqlite.Connection,
) -> tuple[str, LearnerNarrative]:
    """
    Creates a new narrative and generates the opening tutor message.
    Returns (opening_message, narrative).
    """
    narrative = LearnerNarrative(
        session_id=session_id,
        concept_id=concept_id,
        concept_label=concept_label,
        agent_hint=agent_hint,
    )

    # Seed the narrative with any known misconceptions
    if active_misconceptions:
        misc_note = "Known misconceptions this student holds: " + "; ".join(active_misconceptions[:3])
        narrative.text = (
            f"{narrative.get_initial_text()} "
            f"Additionally: {misc_note}. "
            f"I should probe these early without revealing I already know about them."
        )
    else:
        narrative.text = narrative.get_initial_text()

    # Get RAG context for the concept
    rag = await composer.get_rag_context(
        f"{concept_label}: {concept_description}", db
    )

    # Generate opening message (Act 2 only — no student input yet to interpret)
    opening_prompt = composer.build_tutor_prompt(
        narrative,
        student_input=f"I want to learn about: {concept_label}. {concept_description}",
        rag_context=rag,
    )
    opening = await generate_response(
        "You are a tutor. Give a warm, direct opening that starts teaching immediately.",
        [],
        opening_prompt,
        max_tokens=150,
    )

    # Save initial narrative to DB
    await _save_narrative(session_id, narrative.text, db)

    logger.info(f"Session {session_id} started for concept '{concept_label}'")
    return opening, narrative


async def process_turn(
    student_input: str,
    narrative: LearnerNarrative,
    db: aiosqlite.Connection,
) -> tuple[str, LearnerNarrative]:
    """
    Full two-act per-turn loop (non-streaming).
    Returns (tutor_response, updated_narrative).
    """
    # ── Act 1: Interpret ─────────────────────────────────────────────────────
    interpret_prompt = composer.build_interpret_prompt(narrative, student_input)
    updated_narrative_text = await generate_response(
        "You are an experienced tutor writing internal notes about your student. "
        "Write 150–250 words of honest, specific observations.",
        [],
        interpret_prompt,
        max_tokens=320,
    )
    narrative.update(updated_narrative_text)

    # ── Act 2: Tutor ──────────────────────────────────────────────────────────
    rag = await composer.get_rag_context(
        f"{narrative.concept_label} {student_input}", db
    )
    tutor_prompt = composer.build_tutor_prompt(narrative, student_input, rag)
    tutor_response = await generate_response(
        "You are a tutor. Respond directly and helpfully in under 80 words.",
        [],
        tutor_prompt,
        max_tokens=180,
    )

    # ── Record ────────────────────────────────────────────────────────────────
    narrative.add_exchange(student_input, tutor_response)
    await _save_narrative(narrative.session_id, narrative.text, db)

    return tutor_response, narrative


async def process_turn_streaming(
    student_input: str,
    narrative: LearnerNarrative,
    db: aiosqlite.Connection,
):
    """
    Streaming version of process_turn.
    Act 1 (interpret) runs to completion first — must finish before Act 2 streams.
    Act 2 (tutor) streams via async generator.
    Yields text chunks. Saves narrative and exchange when done.
    """
    # ── Act 1: Interpret (blocking — must complete before streaming) ──────────
    interpret_prompt = composer.build_interpret_prompt(narrative, student_input)
    updated_narrative_text = await generate_response(
        "You are an experienced tutor writing internal notes about your student. "
        "Write 150–250 words of honest, specific observations.",
        [],
        interpret_prompt,
        max_tokens=320,
    )
    narrative.update(updated_narrative_text)

    # ── Act 2: Tutor — stream ─────────────────────────────────────────────────
    rag = await composer.get_rag_context(
        f"{narrative.concept_label} {student_input}", db
    )
    tutor_prompt = composer.build_tutor_prompt(narrative, student_input, rag)

    collected = []
    async for chunk in generate_streaming(
        "You are a tutor. Respond directly and helpfully in under 80 words.",
        [],
        tutor_prompt,
    ):
        collected.append(chunk)
        yield chunk

    # ── Record ────────────────────────────────────────────────────────────────
    full_response = "".join(collected)
    narrative.add_exchange(student_input, full_response)
    await _save_narrative(narrative.session_id, narrative.text, db)


async def load_narrative(
    session_id: int,
    db: aiosqlite.Connection,
) -> LearnerNarrative | None:
    """Load an existing narrative from the database."""
    cursor = await db.execute(
        """SELECT s.id, s.concept_id, s.agent_hint, s.narrative, s.turns,
                  n.label as concept_label
           FROM sessions s
           LEFT JOIN (
             SELECT id as graph_id, label FROM (
               SELECT id, label FROM dynamic_nodes
               UNION ALL
               SELECT id, label FROM (SELECT 'static' as id, 'Unknown' as label)
             )
           ) n ON s.concept_id = n.graph_id
           WHERE s.id = ?""",
        (session_id,)
    )
    # Simpler version without the complex join:
    cursor = await db.execute(
        "SELECT id, concept_id, agent_hint, narrative, turns FROM sessions WHERE id = ?",
        (session_id,)
    )
    row = await cursor.fetchone()
    if not row:
        return None

    # Load recent exchanges from messages table
    cursor = await db.execute(
        """SELECT role, content FROM messages
           WHERE session_id = ? ORDER BY id DESC LIMIT 8""",
        (session_id,)
    )
    msg_rows = list(reversed(await cursor.fetchall()))
    exchanges = []
    i = 0
    while i < len(msg_rows) - 1:
        if msg_rows[i]["role"] == "user" and msg_rows[i + 1]["role"] == "assistant":
            exchanges.append({
                "student": msg_rows[i]["content"],
                "tutor": msg_rows[i + 1]["content"],
            })
            i += 2
        else:
            i += 1

    return LearnerNarrative.from_db_string(
        session_id=row["id"],
        concept_id=row["concept_id"],
        concept_label=row["concept_id"].replace("_", " ").title(),
        agent_hint=row["agent_hint"] or "socratic",
        narrative_text=row["narrative"] or "",
        recent_exchanges=exchanges,
        turn_count=row["turns"] or 0,
    )


async def _save_narrative(session_id: int, narrative_text: str, db: aiosqlite.Connection):
    """Persist the updated narrative text to the sessions table."""
    await db.execute(
        "UPDATE sessions SET narrative = ? WHERE id = ?",
        (narrative_text, session_id)
    )
    await db.commit()
```

---

## 6. Updated Chat Route — `backend/routes/chat.py`

**Full replacement. Uses TutoringCore instead of the old 5-agent system.**

```python
"""
Chat API routes — powered by the Learner Narrative tutoring engine.
Replaces the old 5-agent fixed-prompt system from TECHNICAL_SPEC.

The agent_hint parameter (socratic, storyteller, etc.) is preserved as a
style preference — it influences but no longer controls the AI's behaviour.
"""

import json
import asyncio
import aiosqlite
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from database import get_db
from routes.auth import get_current_student
from models.concept_graph import ConceptGraph
from models.misconception_engine import MisconceptionEngine
from engine.tutoring_core import start_session, process_turn_streaming, load_narrative
from engine.learner_narrative import LearnerNarrative

router = APIRouter(prefix="/api/chat", tags=["chat"])

graph = ConceptGraph()
m_engine = MisconceptionEngine()

VALID_AGENT_HINTS = ["socratic", "storyteller", "skeptic", "coach", "rigorous"]


class StartSessionRequest(BaseModel):
    concept_id: str
    agent: str = "socratic"


class MessageRequest(BaseModel):
    session_id: int
    message: str


@router.post("/session/start")
async def start_session_route(
    req: StartSessionRequest,
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db),
):
    agent_hint = req.agent if req.agent in VALID_AGENT_HINTS else "socratic"

    node = graph.get_node(req.concept_id)
    if not node:
        raise HTTPException(status_code=404, detail="Concept not found")

    # Get active misconceptions for this concept
    cursor = await db.execute(
        "SELECT misconception_id, belief_strength FROM belief_map "
        "WHERE student_id = ? AND belief_strength >= 0.5",
        (student_id,)
    )
    belief_rows = await cursor.fetchall()
    active_misconceptions = [
        m_engine.by_id[r["misconception_id"]]["statement"]
        for r in belief_rows
        if r["misconception_id"] in m_engine.by_id
        and req.concept_id in m_engine.by_id[r["misconception_id"]].get(
            "prerequisite_concepts", []
        )
    ]

    # Create session record
    cursor = await db.execute(
        "INSERT INTO sessions (student_id, concept_id, agent_hint) VALUES (?, ?, ?)",
        (student_id, req.concept_id, agent_hint)
    )
    session_id = cursor.lastrowid
    await db.commit()

    # Start the narrative-driven session
    opening_message, narrative = await start_session(
        session_id=session_id,
        student_id=student_id,
        concept_id=req.concept_id,
        concept_label=node["label"],
        concept_description=node.get("description", ""),
        agent_hint=agent_hint,
        active_misconceptions=active_misconceptions,
        db=db,
    )

    # Save opening message
    await db.execute(
        "INSERT INTO messages (session_id, role, content) VALUES (?, 'assistant', ?)",
        (session_id, opening_message)
    )
    await db.commit()

    return {
        "session_id": session_id,
        "concept": node,
        "agent": agent_hint,
        "opening_message": opening_message,
        "active_misconceptions": active_misconceptions,
    }


@router.post("/message/stream")
async def send_message_stream(
    req: MessageRequest,
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db),
):
    """Stream tutor response via Server-Sent Events."""

    # Verify session ownership
    cursor = await db.execute(
        "SELECT id FROM sessions WHERE id = ? AND student_id = ?",
        (req.session_id, student_id)
    )
    if not await cursor.fetchone():
        raise HTTPException(status_code=404, detail="Session not found")

    # Load narrative from DB
    narrative = await load_narrative(req.session_id, db)
    if not narrative:
        raise HTTPException(status_code=404, detail="Session narrative not found")

    # Save user message
    await db.execute(
        "INSERT INTO messages (session_id, role, content) VALUES (?, 'user', ?)",
        (req.session_id, req.message)
    )
    await db.execute(
        "UPDATE sessions SET turns = turns + 1 WHERE id = ?",
        (req.session_id,)
    )
    await db.commit()

    # Stream response
    assistant_chunks = []

    async def event_stream():
        # Note: Act 1 (interpret) runs BEFORE streaming starts
        # The user sees a ~3-5 second pause then streaming begins
        # This is intentional — narrative must update before tutoring
        async for chunk in process_turn_streaming(req.message, narrative, db):
            assistant_chunks.append(chunk)
            yield f"data: {json.dumps({'chunk': chunk})}\n\n"

        # Save complete assistant message
        full = "".join(assistant_chunks)
        await db.execute(
            "INSERT INTO messages (session_id, role, content) VALUES (?, 'assistant', ?)",
            (req.session_id, full)
        )
        await db.commit()
        yield f"data: {json.dumps({'done': True})}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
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

---

## 7. File to DELETE

Do **not** create `backend/prompts.py`. It was in TECHNICAL_SPEC but is now
replaced by `backend/engine/context_composer.py`.

If it already exists from a previous run, delete it:
```bash
rm -f /home/pi/onebuk/backend/prompts.py
```

Also remove the import from `main.py` if it appears:
```python
# Remove this line from main.py if present:
# from prompts import get_system_prompt
```

---

## 8. Updated `main.py` — Add engine import

Add to `backend/main.py` in the lifespan startup block:

```python
# After loading the LLM, pre-load embedding model if books exist
async with aiosqlite.connect(settings.DATABASE_PATH) as db:
    db.row_factory = aiosqlite.Row
    cursor = await db.execute(
        "SELECT COUNT(*) as n FROM book_sources WHERE status='complete'"
    )
    row = await cursor.fetchone()
    if row and row["n"] > 0:
        logger.info("Books detected — pre-loading MiniLM embedding model...")
        from pipeline.embedding_engine import get_embedding_model
        get_embedding_model()
        logger.info("MiniLM loaded.")
```

---

## 9. Complete Implementation Order for Claude Code

Implement in this exact sequence:

```
PHASE A — Foundation (do first, nothing else depends on these being wrong)
  A1.  Read ALL 4 documents completely before writing a single file
  A2.  Create directory structure:
         mkdir -p /home/pi/onebuk/backend/{models,routes,engine,pipeline,data,models_cache,uploads,static}
         mkdir -p /home/pi/onebuk/frontend/src/{pages,components,api,store}
         mkdir -p /home/pi/onebuk/frontend/public/fonts
         mkdir -p /home/pi/onebuk/{scripts,systemd}

PHASE B — Core files (from TECHNICAL_SPEC, with overrides noted)
  B1.  backend/requirements.txt         (TECHNICAL_SPEC, then add PDF pipeline deps from PDF_PIPELINE §3)
  B2.  backend/config.py               (TECHNICAL_SPEC, then apply THIS FILE §2 changes)
  B3.  backend/database.py             (TECHNICAL_SPEC, then apply THIS FILE §4 changes)
  B4.  backend/models/llm.py           (THIS FILE §3 — replaces TECHNICAL_SPEC version)
  B5.  backend/models/__init__.py      (TECHNICAL_SPEC)
  B6.  backend/models/misconception_engine.py (TECHNICAL_SPEC)
  B7.  backend/models/concept_graph.py (TECHNICAL_SPEC)
  B8.  backend/models/challenge_evaluator.py (TECHNICAL_SPEC)
  B9.  backend/data/misconceptions.json (TECHNICAL_SPEC §9 + §23, all M001–M050)
  B10. backend/data/physics_graph.json  (TECHNICAL_SPEC §10)
  B11. backend/data/challenges.json     (TECHNICAL_SPEC §11 + §24, all CH001–CH015)

PHASE C — Learner Narrative Engine (NEW — this document only)
  C1.  backend/engine/__init__.py       (THIS FILE §1)
  C2.  backend/engine/learner_narrative.py (THIS FILE §5)
  C3.  backend/engine/context_composer.py  (THIS FILE §5)
  C4.  backend/engine/tutoring_core.py     (THIS FILE §5)

PHASE D — API Routes
  D1.  backend/routes/__init__.py       (TECHNICAL_SPEC)
  D2.  backend/routes/auth.py           (TECHNICAL_SPEC)
  D3.  backend/routes/diagnostic.py     (TECHNICAL_SPEC)
  D4.  backend/routes/graph.py          (TECHNICAL_SPEC, then apply PDF_PIPELINE §11 update)
  D5.  backend/routes/chat.py           (THIS FILE §6 — replaces TECHNICAL_SPEC version)
  D6.  backend/routes/challenge.py      (TECHNICAL_SPEC)
  D7.  backend/routes/simulation.py     (TECHNICAL_SPEC)
  D8.  backend/routes/admin.py          (TECHNICAL_SPEC §32)
  D9.  backend/main.py                  (TECHNICAL_SPEC, then apply THIS FILE §8 addition)

PHASE E — PDF Pipeline (from PDF_PIPELINE + SMART_GRAPH)
  E1.  backend/pipeline/__init__.py         (THIS FILE §1)
  E2.  backend/pipeline/pdf_processor.py    (PDF_PIPELINE §5 — unchanged)
  E3.  backend/pipeline/embedding_engine.py (PDF_PIPELINE §7 — unchanged)
  E4.  backend/pipeline/graph_builder.py    (PDF_PIPELINE §8 — unchanged)
  E5.  backend/pipeline/subject_detector.py     (SMART_GRAPH §3 — NEW)
  E6.  backend/pipeline/candidate_extractor.py  (SMART_GRAPH §4 — replaces concept_extractor)
  E7.  backend/pipeline/concept_scorer.py       (SMART_GRAPH §5 — NEW)
  E8.  backend/pipeline/deep_extractor.py       (SMART_GRAPH §6 — NEW)
  E9.  backend/pipeline/difficulty_calibrator.py (SMART_GRAPH §7 — NEW)
  E10. backend/pipeline/ingest_orchestrator.py  (SMART_GRAPH §8 — replaces PDF_PIPELINE version)
  E11. backend/routes/ingest.py                 (PDF_PIPELINE §10 — unchanged)

PHASE F — Frontend (TECHNICAL_SPEC + PDF_PIPELINE)
  F1.  frontend/index.html             (TECHNICAL_SPEC §22)
  F2.  frontend/package.json           (TECHNICAL_SPEC §13)
  F3.  frontend/vite.config.js         (TECHNICAL_SPEC §13)
  F4.  frontend/tailwind.config.js     (TECHNICAL_SPEC §13)
  F5.  frontend/postcss.config.js      (TECHNICAL_SPEC §22)
  F6.  frontend/src/index.css          (TECHNICAL_SPEC §13)
  F7.  frontend/src/main.jsx           (TECHNICAL_SPEC §13)
  F8.  frontend/src/App.jsx            (TECHNICAL_SPEC §13 + add IngestPage + AdminPage routes)
  F9.  frontend/src/api/client.js      (TECHNICAL_SPEC §13)
  F10. frontend/src/store/useStore.js  (TECHNICAL_SPEC §13)
  F11. All pages:   WelcomePage, DiagnosticPage, GraphPage, LearningPage,
                    SimulationPage, ProfilePage, AdminPage (TECHNICAL_SPEC §15,28,32)
  F12. IngestPage                      (PDF_PIPELINE §13)
  F13. All components: ConceptGraph, ChatInterface, AgentSelector, MasteryBar,
                       BeliefMap, ChallengePanel, ErrorBoundary, LoadingScreen
                       (TECHNICAL_SPEC §16,29,35)
  F14. SimulationCanvas               (TECHNICAL_SPEC §27 — full replacement)

PHASE G — Scripts + Config
  G1.  scripts/download_model.sh      (THIS FILE §2 — replaces TECHNICAL_SPEC version)
  G2.  scripts/setup.sh               (TECHNICAL_SPEC §5 + PDF_PIPELINE §3 additions)
  G3.  scripts/build_frontend.sh      (TECHNICAL_SPEC §5)
  G4.  scripts/start_dev.sh           (TECHNICAL_SPEC §5)
  G5.  scripts/backup.sh              (TECHNICAL_SPEC §30)
  G6.  scripts/restore.sh             (TECHNICAL_SPEC §30)
  G7.  scripts/update.sh              (TECHNICAL_SPEC §30)
  G8.  systemd/onebuk-backend.service (TECHNICAL_SPEC §17)
  G9.  systemd/onebuk-nginx.conf      (TECHNICAL_SPEC §17)
  G10. backend/.env.example           (TECHNICAL_SPEC §34)
  G11. README.md                      (TECHNICAL_SPEC §21)

PHASE H — Build + Verify
  H1.  bash scripts/setup.sh          (runs once — installs all Python + Node deps,
                                        downloads Gemma 3 1B + MiniLM, builds frontend)
  H2.  python3 -c "import asyncio; from database import init_db; asyncio.run(init_db())"
  H3.  Run all health checks from TECHNICAL_SPEC §19
  H4.  Test Learner Narrative:
         TOKEN=$(curl -s -X POST http://localhost:8000/api/auth/register \
           -H "Content-Type: application/json" \
           -d '{"name":"TestStudent","pin":"1234"}' | python3 -c "import sys,json; print(json.load(sys.stdin)['token'])")
         curl -s -X POST http://localhost:8000/api/chat/session/start \
           -H "Authorization: Bearer $TOKEN" \
           -H "Content-Type: application/json" \
           -d '{"concept_id":"newtons_first_law","agent":"socratic"}'
         # Expected: opening_message contains a genuine tutor question, NOT a canned template
  H5.  chmod +x scripts/*.sh
```

---

## 10. What Is Different From the Old System

| | Old (TECHNICAL_SPEC) | New (this doc) |
|---|---|---|
| **How AI tutors** | Picks one of 5 fixed personas (Socratic, Coach, etc.) | Reads a prose understanding of THIS student and responds |
| **What drives the response** | System prompt persona template | Evolving Learner Narrative (150–300 words, updated every turn) |
| **Two students, same confusion** | Get identical responses | Get different responses based on their individual history |
| **Gemma version** | Gemma 2 1B (2048 ctx) | Gemma 3 1B (4096 ctx — 2× context window) |
| **Agent selector UI** | Picks a fixed persona | Sets a style hint that nudges but does not control |
| **prompts.py** | 5 rigid templates | Deleted — replaced by context_composer.py |
| **PDF graph builder** | Simple concept extraction | 2-pass pipeline: candidate → score → filter → enrich |
| **Graph works for** | Physics only | Any academic subject (8 domain profiles) |

---

## 11. Final File Count

```
backend/       22 Python files
backend/data/   3 JSON files
backend/engine/ 4 files (new — Learner Narrative)
backend/pipeline/ 10 files (new — PDF pipeline)
frontend/src/  27 React files
scripts/        7 shell scripts
systemd/        2 config files
─────────────────────────────
Total:         75 files
```

---

*OneBuk Master Build Instructions — COMPLETE AND AUTHORITATIVE.*
*This file resolves all conflicts. Read it first. Follow its implementation order.*
*Gemma 3 1B · Learner Narrative Engine · Universal PDF Graph Builder · Offline · Pi 4 8GB*

---

## 12. Complete Merged `scripts/setup.sh`

This is the single authoritative setup script. It merges TECHNICAL_SPEC §5 with all PDF pipeline additions from PDF_PIPELINE §3. Claude Code uses THIS version only.

```bash
#!/bin/bash
set -e

ONEBUK_DIR="/home/pi/onebuk"
BACKEND_DIR="$ONEBUK_DIR/backend"
FRONTEND_DIR="$ONEBUK_DIR/frontend"

echo "=========================================="
echo "  OneBuk Setup — Raspberry Pi 4 (8GB)"
echo "  Gemma 3 1B + MiniLM + PDF Pipeline"
echo "=========================================="
echo "This will take 15-30 minutes on first run."
echo ""

# --- System dependencies ---
echo "[0/9] Installing system dependencies..."
sudo apt update -qq
sudo apt install -y \
  python3.11 python3.11-venv python3.11-dev python3-pip \
  build-essential cmake git curl wget \
  sqlite3 libsqlite3-dev \
  nginx \
  nodejs npm \
  libopenblas-dev liblapack-dev \
  pkg-config \
  2>/dev/null

# --- Swap space (needed for compile steps) ---
sudo dphys-swapfile swapoff 2>/dev/null || true
sudo sed -i 's/CONF_SWAPSIZE=.*/CONF_SWAPSIZE=4096/' /etc/dphys-swapfile
sudo dphys-swapfile setup && sudo dphys-swapfile swapon

# --- Python virtual environment ---
echo "[1/9] Creating Python virtual environment..."
cd "$BACKEND_DIR"
python3.11 -m venv venv
source venv/bin/activate

# --- PyTorch CPU-only (ARM64) ---
echo "[2/9] Installing PyTorch CPU (ARM64)..."
pip install --quiet torch==2.2.2 torchvision==0.17.2 \
  --index-url https://download.pytorch.org/whl/cpu

# --- llama-cpp-python with OpenBLAS ---
echo "[3/9] Installing llama-cpp-python (this takes ~10 min on Pi)..."
CMAKE_ARGS="-DLLAMA_BLAS=ON -DLLAMA_BLAS_VENDOR=OpenBLAS" \
  pip install llama-cpp-python==0.3.2 --no-cache-dir --quiet

# --- All other Python dependencies ---
echo "[4/9] Installing remaining Python dependencies..."
pip install -r requirements.txt --quiet

deactivate

# --- Download Gemma 3 1B ---
echo "[5/9] Downloading Gemma 3 1B GGUF model (~750MB)..."
bash "$ONEBUK_DIR/scripts/download_model.sh"

# --- Download MiniLM embedding model ---
echo "[6/9] Downloading MiniLM embedding model (~90MB)..."
mkdir -p "$BACKEND_DIR/models_cache"
source "$BACKEND_DIR/venv/bin/activate"
python3 -c "
from sentence_transformers import SentenceTransformer
import os
minilm_path = '$BACKEND_DIR/models_cache/minilm'
if not os.path.exists(minilm_path):
    print('  Downloading all-MiniLM-L6-v2...')
    model = SentenceTransformer('all-MiniLM-L6-v2')
    model.save(minilm_path)
    print('  MiniLM saved.')
else:
    print('  MiniLM already present, skipping.')
"
deactivate

# --- Download Matter.js (physics simulation engine) ---
echo "[7/9] Downloading Matter.js..."
MATTER_URL="https://cdnjs.cloudflare.com/ajax/libs/matter-js/0.19.0/matter.min.js"
MATTER_DEST="$FRONTEND_DIR/public/matter.min.js"
mkdir -p "$FRONTEND_DIR/public"
if [ ! -f "$MATTER_DEST" ]; then
  wget -q -O "$MATTER_DEST" "$MATTER_URL"
  echo "  Matter.js downloaded ($(du -sh $MATTER_DEST | cut -f1))"
else
  echo "  Matter.js already present, skipping."
fi

# --- Download Inter font (for fully offline operation) ---
echo "  Downloading Inter font..."
mkdir -p "$FRONTEND_DIR/public/fonts"
for weight in 400 500 600 700; do
  FONT_FILE="$FRONTEND_DIR/public/fonts/inter-${weight}.woff2"
  if [ ! -f "$FONT_FILE" ]; then
    wget -q -O "$FONT_FILE" \
      "https://fonts.gstatic.com/s/inter/v18/UcCO3FwrK3iLTeHuS_fvQtMwCp50KnMw2boKoduKmMEVuLyfAZ9hiA.woff2" \
      2>/dev/null || echo "  Warning: Font weight $weight not downloaded (optional)"
  fi
done

# --- Frontend ---
echo "[8/9] Installing frontend dependencies and building..."
cd "$FRONTEND_DIR"
npm install --silent
npm run build

# Copy built files to backend static dir
mkdir -p "$BACKEND_DIR/static"
cp -r dist/* "$BACKEND_DIR/static/"
echo "  Frontend built and copied to backend/static/"

# --- Database initialisation ---
echo "[9/9] Initialising database..."
cd "$BACKEND_DIR"
source venv/bin/activate
python3 -c "
import asyncio
from database import init_db
asyncio.run(init_db())
print('  Database schema created.')
"
deactivate

# --- Upload directory ---
mkdir -p "$BACKEND_DIR/uploads"

# --- Systemd services ---
echo ""
echo "Installing system services..."
sudo cp "$ONEBUK_DIR/systemd/onebuk-backend.service" /etc/systemd/system/
sudo cp "$ONEBUK_DIR/systemd/onebuk-nginx.conf" /etc/nginx/sites-available/onebuk
sudo ln -sf /etc/nginx/sites-available/onebuk /etc/nginx/sites-enabled/onebuk
sudo rm -f /etc/nginx/sites-enabled/default

sudo systemctl daemon-reload
sudo systemctl enable onebuk-backend nginx
sudo systemctl start onebuk-backend nginx

sleep 5
PI_IP=$(hostname -I | awk '{print $1}')

echo ""
echo "=========================================="
echo "  OneBuk is running!"
echo ""
echo "  Open on any device on this WiFi:"
echo "  http://$PI_IP"
echo ""
echo "  Teacher dashboard:"
echo "  http://$PI_IP/admin"
echo "=========================================="
```

---

## 13. Complete Merged `backend/requirements.txt`

This merges TECHNICAL_SPEC requirements with PDF pipeline dependencies. One file, no conflicts.

```
# OneBuk — Complete Python Dependencies
# Install order matters: torch first (via setup.sh), then llama-cpp-python, then this file.

# --- Web framework ---
fastapi==0.115.0
uvicorn[standard]==0.31.0
python-multipart==0.0.12
sse-starlette==2.1.3

# --- Database ---
aiosqlite==0.20.0

# --- Data / graph ---
networkx==3.3
numpy==1.26.4

# --- Auth ---
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4

# --- Pydantic ---
pydantic==2.9.0
pydantic-settings==2.5.0

# --- HTTP client ---
httpx==0.27.0

# --- PDF processing ---
pymupdf==1.24.10

# --- Embeddings (torch installed separately in setup.sh) ---
sentence-transformers==3.1.1

# NOTE: llama-cpp-python installed separately in setup.sh
# with cmake flags: CMAKE_ARGS="-DLLAMA_BLAS=ON -DLLAMA_BLAS_VENDOR=OpenBLAS"
# Do NOT add it here — pip install without cmake flags will fail on Pi.
```

---

## 14. Complete `frontend/src/App.jsx` — All Routes

This is the definitive App.jsx with every route from all documents included.

```jsx
import React from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import useStore from './store/useStore'

// Pages
import WelcomePage    from './pages/WelcomePage'
import DiagnosticPage from './pages/DiagnosticPage'
import GraphPage      from './pages/GraphPage'
import LearningPage   from './pages/LearningPage'
import SimulationPage from './pages/SimulationPage'
import ProfilePage    from './pages/ProfilePage'
import IngestPage     from './pages/IngestPage'
import AdminPage      from './pages/AdminPage'

function PrivateRoute({ children }) {
  const token = useStore(s => s.token)
  return token ? children : <Navigate to="/" replace />
}

export default function App() {
  return (
    <Routes>
      {/* Public */}
      <Route path="/"       element={<WelcomePage />} />
      <Route path="/admin"  element={<AdminPage />} />

      {/* Authenticated */}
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
      <Route path="/profile" element={
        <PrivateRoute><ProfilePage /></PrivateRoute>
      } />
      <Route path="/ingest" element={
        <PrivateRoute><IngestPage /></PrivateRoute>
      } />

      {/* Fallback */}
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
```

---

## 15. Complete `frontend/src/pages/GraphPage.jsx` — With Upload Button

The GraphPage header needs the "Upload Book" link added. This is the complete file.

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
  const [bookCount, setBookCount] = useState(0)
  const navigate = useNavigate()

  useEffect(() => {
    api.get('/diagnostic/belief-map').then(res => setHasDiagnostic(res.data.has_diagnostic))
    api.get('/graph/').then(res => { setGraphData(res.data); setLoading(false) })
    api.get('/ingest/books').then(res => {
      const complete = (res.data.books || []).filter(b => b.status === 'complete')
      setBookCount(complete.length)
    }).catch(() => {})
  }, [])

  const handleNodeClick = useCallback((node) => {
    if (!node.unlocked) return
    setSelectedNode(node)
  }, [])

  const totalNodes   = graphData?.nodes?.length || 0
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
        <div className="flex items-center gap-3">
          <span className="text-sm text-slate-400">{masteredNodes}/{totalNodes} mastered</span>
          {bookCount > 0 && (
            <span className="text-xs bg-indigo-900/40 border border-indigo-700/50 text-indigo-400 px-2 py-1 rounded-lg">
              {bookCount} book{bookCount !== 1 ? 's' : ''} loaded
            </span>
          )}
          <button
            onClick={() => navigate('/ingest')}
            className="text-xs bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-300 px-3 py-1.5 rounded-lg transition"
          >
            + Upload Book
          </button>
          {!hasDiagnostic && (
            <button
              onClick={() => navigate('/diagnostic')}
              className="text-xs bg-amber-900/40 border border-amber-700/50 text-amber-400 px-3 py-1.5 rounded-lg hover:bg-amber-900/60 transition"
            >
              Take Diagnostic →
            </button>
          )}
          <button onClick={() => navigate('/profile')} className="text-sm text-slate-500 hover:text-white transition">
            Profile
          </button>
        </div>
      </div>

      {/* Main */}
      <div className="flex-1 flex overflow-hidden">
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

        {/* Node detail sidebar */}
        {selectedNode && (
          <div className="w-72 bg-[#13131f] border-l border-slate-800 p-6 flex flex-col">
            <div className="flex items-start justify-between mb-4">
              <h3 className="text-white font-semibold text-lg leading-tight">{selectedNode.label}</h3>
              <button onClick={() => setSelectedNode(null)} className="text-slate-600 hover:text-slate-400 ml-2">✕</button>
            </div>

            <div className="flex items-center gap-2 mb-3">
              <span className="text-xs uppercase tracking-wider text-indigo-400">{selectedNode.topic}</span>
              {selectedNode.source === 'dynamic' && (
                <span className="text-xs bg-emerald-900/30 text-emerald-400 px-2 py-0.5 rounded-full border border-emerald-800/40">
                  from book
                </span>
              )}
            </div>

            <p className="text-slate-400 text-sm leading-relaxed mb-4">{selectedNode.description}</p>

            {selectedNode.key_formula && (
              <div className="bg-slate-800/50 rounded-xl px-3 py-2 mb-4 font-mono text-sm text-indigo-300">
                {selectedNode.key_formula}
              </div>
            )}

            <MasteryBar level={selectedNode.mastery} />

            <div className="mt-4 space-y-1 text-xs text-slate-500">
              <div>Difficulty: {'⬤'.repeat(selectedNode.difficulty)}{'○'.repeat(Math.max(0, 8 - selectedNode.difficulty))}</div>
              <div>~{selectedNode.estimated_minutes} minutes</div>
              {selectedNode.book_title && <div>📗 {selectedNode.book_title}</div>}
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
                  onClick={() => navigate(`/simulate/${selectedNode.simulation}?concept=${selectedNode.id}`)}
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

---

## 16. Complete `backend/main.py` — Authoritative Version

Registers all routers including ingest and admin. Applies Learner Narrative engine preload.

```python
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager
from pathlib import Path
import logging
import aiosqlite

from config import settings
from database import init_db
from models.llm import get_llm

# All routers
from routes.auth       import router as auth_router
from routes.diagnostic import router as diagnostic_router
from routes.graph      import router as graph_router
from routes.chat       import router as chat_router
from routes.challenge  import router as challenge_router
from routes.simulation import router as simulation_router
from routes.admin      import router as admin_router
from routes.ingest     import router as ingest_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
logger = logging.getLogger("onebuk")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── Startup ──────────────────────────────────────────────────────────────
    logger.info("Starting OneBuk...")
    await init_db()

    logger.info("Loading Gemma 3 1B (takes ~45s on first run)...")
    try:
        get_llm()
        logger.info("Gemma 3 1B ready.")
    except FileNotFoundError as e:
        logger.error(str(e))
        logger.error("Run: bash scripts/download_model.sh")

    # Pre-load MiniLM if books exist
    try:
        async with aiosqlite.connect(settings.DATABASE_PATH) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT COUNT(*) as n FROM book_sources WHERE status='complete'"
            )
            row = await cursor.fetchone()
            if row and row["n"] > 0:
                logger.info(f"Found {row['n']} ingested book(s) — loading MiniLM...")
                from pipeline.embedding_engine import get_embedding_model
                get_embedding_model()
                logger.info("MiniLM ready.")
    except Exception as e:
        logger.debug(f"MiniLM preload skipped: {e}")

    logger.info("OneBuk is ready.")
    yield

    # ── Shutdown ─────────────────────────────────────────────────────────────
    logger.info("Shutting down OneBuk.")


app = FastAPI(
    title="OneBuk API",
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register all routes
app.include_router(auth_router)
app.include_router(diagnostic_router)
app.include_router(graph_router)
app.include_router(chat_router)
app.include_router(challenge_router)
app.include_router(simulation_router)
app.include_router(admin_router)
app.include_router(ingest_router)


@app.get("/api/health")
async def health():
    return {"status": "ok", "app": settings.APP_NAME, "version": settings.APP_VERSION}


@app.get("/api/health/memory")
async def memory_health():
    from models.llm import check_memory_pressure
    mem = check_memory_pressure()
    from models.llm import _llm_instance
    return {
        "model_loaded": _llm_instance is not None,
        "memory": mem,
        "warning": mem.get("pressure") == "high",
    }


# Serve React frontend (production build)
static_dir = Path(settings.STATIC_DIR)
if static_dir.exists():
    assets_dir = static_dir / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    async def serve_frontend(full_path: str):
        return FileResponse(str(static_dir / "index.html"))
```

---

## 17. Complete `backend/routes/graph.py` — With Dynamic Graph Merge

Merges static physics graph with any dynamically ingested book graphs.

```python
from fastapi import APIRouter, Depends
from database import get_db
from routes.auth import get_current_student
from models.concept_graph import ConceptGraph
import aiosqlite

router = APIRouter(prefix="/api/graph", tags=["graph"])
_static_graph = ConceptGraph()
_graph_builder = None   # lazy-loaded to avoid import errors before pipeline is ready


def _get_graph_builder():
    global _graph_builder
    if _graph_builder is None:
        from pipeline.graph_builder import GraphBuilder
        _graph_builder = GraphBuilder()
    return _graph_builder


async def get_student_mastery(student_id: int, db: aiosqlite.Connection) -> dict:
    cursor = await db.execute(
        "SELECT concept_id, level FROM mastery WHERE student_id = ?", (student_id,)
    )
    return {r["concept_id"]: r["level"] for r in await cursor.fetchall()}


@router.get("/")
async def get_graph(
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db),
):
    mastery = await get_student_mastery(student_id, db)

    # Check for completed dynamic books
    cursor = await db.execute(
        "SELECT COUNT(*) as n FROM book_sources WHERE status = 'complete'"
    )
    row = await cursor.fetchone()
    has_dynamic = row["n"] > 0 if row else False

    if has_dynamic:
        try:
            builder = _get_graph_builder()
            graph_data = await builder.get_unified_graph(db, mastery)
        except Exception:
            # Fallback to static if builder fails
            graph_data = _static_graph.get_graph_for_student(mastery)
    else:
        graph_data = _static_graph.get_graph_for_student(mastery)

    recommended = _static_graph.get_recommended_next(mastery)
    return {**graph_data, "recommended": recommended}


@router.get("/node/{concept_id}")
async def get_node(
    concept_id: str,
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db),
):
    from fastapi import HTTPException

    mastery = await get_student_mastery(student_id, db)

    # Check static graph first
    node = _static_graph.get_node(concept_id)

    # Check dynamic nodes if not found in static
    if not node:
        cursor = await db.execute(
            """SELECT concept_id as id, label, topic, definition as description,
                      difficulty, estimated_minutes, color, key_formula
               FROM dynamic_nodes WHERE concept_id = ?""",
            (concept_id,)
        )
        row = await cursor.fetchone()
        if row:
            node = dict(row)
        else:
            raise HTTPException(status_code=404, detail="Concept not found")

    prereqs = _static_graph.get_prerequisites(concept_id)
    # Also check dynamic edges
    cursor = await db.execute(
        "SELECT from_id FROM dynamic_edges WHERE to_id = ? AND edge_type = 'prerequisite'",
        (concept_id,)
    )
    dynamic_prereqs = [r["from_id"] for r in await cursor.fetchall()]
    all_prereqs = list(set(prereqs + dynamic_prereqs))

    return {
        **node,
        "mastery": mastery.get(concept_id, 0.0),
        "unlocked": not all_prereqs or all(mastery.get(p, 0.0) >= 0.6 for p in all_prereqs),
        "prerequisites": all_prereqs,
    }
```

---

## 18. Health Check Verification Script

Save as `scripts/verify.sh`. Run after setup to confirm everything is working.

```bash
#!/bin/bash
set -e
BASE="http://localhost:8000"
PASS=0
FAIL=0

check() {
  local name="$1"
  local result="$2"
  local expected="$3"
  if echo "$result" | grep -q "$expected"; then
    echo "  ✓ $name"
    PASS=$((PASS + 1))
  else
    echo "  ✗ $name — got: ${result:0:80}"
    FAIL=$((FAIL + 1))
  fi
}

echo "=== OneBuk System Verification ==="
echo ""

# 1. Backend health
R=$(curl -sf "$BASE/api/health" 2>/dev/null || echo "FAILED")
check "Backend health endpoint" "$R" '"status":"ok"'

# 2. Memory check
R=$(curl -sf "$BASE/api/health/memory" 2>/dev/null || echo "FAILED")
check "Memory health endpoint" "$R" '"model_loaded"'

# 3. Diagnostic questions
R=$(curl -sf "$BASE/api/diagnostic/questions" 2>/dev/null || echo "FAILED")
check "Diagnostic questions (need 20)" "$R" '"questions"'

# 4. Auth: register test user
R=$(curl -sf -X POST "$BASE/api/auth/register" \
  -H "Content-Type: application/json" \
  -d '{"name":"VerifyBot_'$$'","pin":"9999"}' 2>/dev/null || echo "FAILED")
check "Auth: register student" "$R" '"token"'
TOKEN=$(echo "$R" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('token',''))" 2>/dev/null || echo "")

if [ -n "$TOKEN" ]; then
  # 5. Graph loads
  R=$(curl -sf "$BASE/api/graph/" -H "Authorization: Bearer $TOKEN" 2>/dev/null || echo "FAILED")
  check "Concept graph loads" "$R" '"nodes"'

  # 6. Node detail
  R=$(curl -sf "$BASE/api/graph/node/newtons_first_law" \
    -H "Authorization: Bearer $TOKEN" 2>/dev/null || echo "FAILED")
  check "Static node detail" "$R" '"label"'

  # 7. Challenges
  R=$(curl -sf "$BASE/api/challenge/concept/newtons_second_law" \
    -H "Authorization: Bearer $TOKEN" 2>/dev/null || echo "FAILED")
  check "Challenges endpoint" "$R" '"challenges"'

  # 8. Books list (empty is fine)
  R=$(curl -sf "$BASE/api/ingest/books" \
    -H "Authorization: Bearer $TOKEN" 2>/dev/null || echo "FAILED")
  check "Ingest books endpoint" "$R" '"books"'

  # 9. Chat session (calls Gemma — takes 10-30s)
  echo ""
  echo "  Testing Gemma 3 1B chat (may take 30s)..."
  R=$(curl -sf -X POST "$BASE/api/chat/session/start" \
    -H "Authorization: Bearer $TOKEN" \
    -H "Content-Type: application/json" \
    -d "{\"concept_id\":\"newtons_first_law\",\"agent\":\"socratic\"}" \
    --max-time 90 2>/dev/null || echo "FAILED")
  check "Gemma: session start + opening message" "$R" '"opening_message"'

  # 10. Check opening message is non-empty and non-generic
  if echo "$R" | grep -q '"opening_message"'; then
    MSG=$(echo "$R" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('opening_message',''))" 2>/dev/null || echo "")
    WORDS=$(echo "$MSG" | wc -w)
    if [ "$WORDS" -gt 5 ]; then
      echo "  ✓ Opening message has content ($WORDS words)"
      PASS=$((PASS + 1))
      echo "    → \"${MSG:0:120}...\""
    else
      echo "  ✗ Opening message too short: '$MSG'"
      FAIL=$((FAIL + 1))
    fi
  fi
fi

echo ""
echo "==================================="
echo "  Results: $PASS passed, $FAIL failed"
if [ "$FAIL" -eq 0 ]; then
  echo "  All checks passed! OneBuk is working."
else
  echo "  Fix failures before using OneBuk."
  echo "  Check logs: sudo journalctl -u onebuk-backend -n 50"
fi
echo "==================================="
```

---

## 19. Summary — Four Documents, One System

Give Claude Code all four documents. Read them in this order:

| # | Document | What it contains |
|---|----------|-----------------|
| 1 | **ONEBUK_MASTER.md** (this file) | Conflict resolution, model upgrade, Learner Narrative engine, merged scripts, authoritative build order |
| 2 | **ONEBUK_TECHNICAL_SPEC.md** | Full backend + frontend base system (48 concept nodes, 5 simulations, auth, challenges) |
| 3 | **ONEBUK_PDF_GRAPH_PIPELINE.md** | PDF upload infrastructure (routes, DB schema, embedding engine, graph builder) |
| 4 | **ONEBUK_SMART_GRAPH.md** | Universal smart graph extraction (subject detection, 5-signal scoring, 2-pass LLM filtering) |

**When a file appears in multiple documents, always use the version from the highest-numbered document in this table, unless ONEBUK_MASTER.md explicitly names a different winner.**

**Total: 75 files · ~11,500 lines of specification · Fully offline · Raspberry Pi 4 8GB**

*ONEBUK_MASTER.md — Complete and authoritative. No further continuation needed.*
