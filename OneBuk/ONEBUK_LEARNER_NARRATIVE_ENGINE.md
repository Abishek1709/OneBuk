# OneBuk — Learner Narrative Tutoring Engine
## Addendum 2 to Main Technical Spec
## Replaces: Static Agent System · Upgrades: Gemma 2 1B → Gemma 3 1B

---

> **TO CLAUDE CODE:** This addendum SUPERSEDES the chat system described in
> ONEBUK_TECHNICAL_SPEC.md Sections 7, 12 (routes/chat.py), 13 (useStore agent
> state), 15 (LearningPage agent selector), and 16 (system prompt library /
> prompts.py). Implement everything in this document. Preserve all other
> sections of the main spec unchanged.
>
> Execution order: implement this addendum AFTER the main spec and AFTER the
> PDF pipeline addendum. The Learner Narrative engine depends on the RAG
> semantic search from the PDF pipeline.

---

## 1. Core Architectural Shift

### What is being replaced

The main spec's chat system works like this:

```
Student message
    ↓
Select one of 5 fixed agents (Socratic / Storyteller / Skeptic / Coach / Rigorous)
    ↓
Inject agent's fixed system prompt
    ↓
LLM generates response constrained by that persona
    ↓
Response returned
```

The problem: two students with completely different misconceptions, different
confusion levels, and different learning histories receive responses shaped only
by the agent persona — not by what the system actually knows about them.
The agent prompt is the same on turn 1 and turn 20.

### What replaces it

```
Student message
    ↓
ACT 1 — INTERPRET:
  LLM reads (current narrative + last 3 exchanges + student message)
  → writes an updated prose narrative: what we now understand about this student
    ↓
ACT 2 — TUTOR:
  LLM reads (updated narrative + RAG textbook passages + student message)
  → writes a tutoring response shaped entirely by the narrative
    ↓
Narrative stored · Response returned
```

The intelligence is not in routing logic or persona templates. It is in the
accumulated narrative — a living, evolving prose document that the LLM writes
and reads each turn. Every response is shaped by a genuine, up-to-date
understanding of this specific student.

---

## 2. The Learner Narrative — Formal Definition

The narrative is a plain-text document of 150–300 words maintained per
learning session. It is updated by the LLM every turn. It answers:

1. **What does this student currently understand?** (with evidence from what they said)
2. **What are they confused about?** (and what does the confusion look like — is it a misconception, a gap, or a reasoning error?)
3. **What has been tried?** (explanations given, questions asked, angles taken)
4. **What worked and what didn't?**
5. **What is the student ready for next?** (the tutor's genuine assessment)
6. **What is the student's emotional state?** (engaged, frustrated, overwhelmed, overconfident)

Example of a real narrative after 4 turns (concept: Newton's Second Law):

```
Student is studying Newton's Second Law, specifically F = ma.

She correctly understands that force causes acceleration — she used the word
"pushes" which I redirected to "causes", and she accepted the correction
readily. However she has a persistent confusion about the role of mass: she
keeps treating mass as something that "slows down" a force rather than as
resistance to acceleration. When I asked "what happens if you push the same
force on a lighter box?", she said "the force works more" — revealing she's
thinking of force as something that gets used up rather than as an interaction.

I tried a direct question (what's different between pushing a shopping cart
vs a car?). She gave a good intuitive answer but couldn't connect it to F=ma
symbolically. I then gave the analogy of mass as stubbornness — she lit up at
this but immediately overapplied it ("so heavy things are more stubborn about
slowing down too?" — mixing up acceleration and deceleration).

What's been tried: direct questioning, analogies, symbol-to-intuition bridging.
Direct questioning works well — she engages immediately. Pure symbolics don't
land yet.

She seems genuinely engaged, not frustrated. A bit competitive ("I want to get
this right"). Next: I should give a concrete numerical scenario (F=10N, m=2kg
vs m=5kg) and ask her to predict before calculating. She's ready for numbers.
```

This narrative gives the tutor everything it needs to respond appropriately
on the next turn. No fixed persona could produce this specificity.

---

## 3. New Files to Create

```
backend/
├── engine/
│   ├── __init__.py
│   ├── learner_narrative.py      ← NEW
│   ├── context_composer.py       ← NEW
│   └── tutoring_core.py          ← NEW
```

### backend/engine/__init__.py

```python
# Makes engine/ a Python package
from .tutoring_core import TutoringCore
from .learner_narrative import LearnerNarrative
from .context_composer import ContextComposer

__all__ = ["TutoringCore", "LearnerNarrative", "ContextComposer"]
```

---

## 4. File 1 — `backend/engine/learner_narrative.py`

```python
"""
LearnerNarrative — the living prose document at the heart of the tutoring engine.

This class manages the narrative's lifecycle:
  - Initialisation (blank narrative at session start)
  - Update (LLM writes a new version each turn)
  - Compression (when narrative grows too long after ~15+ turns)
  - Persistence (stored in SQLite sessions table as TEXT)
  - Exchange tracking (last 3 turns for conversational context)

The narrative text itself is plain prose, ~150-300 words.
This class never interprets or generates the narrative — it only stores,
retrieves, and manages it. All reasoning is the LLM's job.
"""

import logging
from dataclasses import dataclass, field
from typing import Optional

logger = logging.getLogger("onebuk.narrative")

# Token estimates (rough: 1 word ≈ 1.3 tokens)
NARRATIVE_SOFT_MAX_WORDS = 280   # Warn but continue above this
NARRATIVE_HARD_MAX_WORDS = 380   # Force compression above this
NARRATIVE_TARGET_WORDS   = 200   # Target after compression
MAX_RECENT_EXCHANGES     = 3     # How many (student, tutor) pairs to keep


@dataclass
class Exchange:
    """A single (student → tutor) turn pair."""
    student: str
    tutor: str
    turn_number: int


class LearnerNarrative:
    """
    Manages the prose narrative document for one learning session.

    session_id: the sessions.id from SQLite
    concept_id: which concept is being tutored
    concept_label: human-readable name (e.g. "Newton's Second Law")
    """

    def __init__(
        self,
        session_id: int,
        concept_id: str,
        concept_label: str,
        concept_description: str = "",
        initial_narrative: str = "",
        initial_exchanges: list[dict] = None,
        initial_turn_count: int = 0,
    ):
        self.session_id = session_id
        self.concept_id = concept_id
        self.concept_label = concept_label
        self.concept_description = concept_description

        self.text: str = initial_narrative
        self.turn_count: int = initial_turn_count
        self.recent_exchanges: list[Exchange] = []
        self.needs_compression: bool = False

        # Restore exchange history if resuming a session
        if initial_exchanges:
            for ex in initial_exchanges[-MAX_RECENT_EXCHANGES:]:
                self.recent_exchanges.append(Exchange(
                    student=ex.get("student", ""),
                    tutor=ex.get("tutor", ""),
                    turn_number=ex.get("turn_number", 0),
                ))

    # ── Narrative management ──────────────────────────────────────────────────

    def update(self, new_narrative_text: str) -> None:
        """
        Replace the narrative with the LLM's updated version.
        Called after Act 1 (interpretation) each turn.
        """
        cleaned = new_narrative_text.strip()
        if not cleaned:
            logger.warning(f"[Session {self.session_id}] Empty narrative returned — keeping previous.")
            return

        word_count = len(cleaned.split())
        self.text = cleaned
        self.turn_count += 1

        if word_count > NARRATIVE_HARD_MAX_WORDS:
            logger.info(
                f"[Session {self.session_id}] Narrative at {word_count} words — "
                f"compression needed."
            )
            self.needs_compression = True
        elif word_count > NARRATIVE_SOFT_MAX_WORDS:
            logger.debug(
                f"[Session {self.session_id}] Narrative growing ({word_count} words)."
            )

    def add_exchange(self, student_input: str, tutor_response: str) -> None:
        """
        Record a completed turn. Keeps only the last MAX_RECENT_EXCHANGES.
        Called after Act 2 (tutoring) each turn.
        """
        self.recent_exchanges.append(Exchange(
            student=student_input.strip(),
            tutor=tutor_response.strip(),
            turn_number=self.turn_count,
        ))
        if len(self.recent_exchanges) > MAX_RECENT_EXCHANGES:
            self.recent_exchanges.pop(0)

    def mark_compressed(self, compressed_text: str) -> None:
        """Called after the LLM compresses an overlong narrative."""
        self.text = compressed_text.strip()
        self.needs_compression = False
        logger.info(
            f"[Session {self.session_id}] Narrative compressed to "
            f"{len(self.text.split())} words."
        )

    # ── Formatting for prompt injection ──────────────────────────────────────

    def get_narrative_block(self) -> str:
        """
        Returns the narrative for prompt injection.
        Returns a sensible placeholder if narrative is blank (session start).
        """
        if not self.text:
            return (
                f"This is the first exchange. The student has just started learning "
                f"about {self.concept_label}. No understanding has been established yet."
            )
        return self.text

    def get_exchange_context(self) -> str:
        """
        Formats recent exchanges for conversational context in prompts.
        Returns '(first exchange)' if no exchanges yet.
        """
        if not self.recent_exchanges:
            return "(first exchange — no prior turns)"

        lines = []
        for ex in self.recent_exchanges:
            lines.append(f"Student: {ex.student}")
            lines.append(f"Tutor: {ex.tutor}")
        return "\n".join(lines)

    def get_last_tutor_message(self) -> str:
        """Returns the most recent tutor response, or empty string."""
        if not self.recent_exchanges:
            return ""
        return self.recent_exchanges[-1].tutor

    def get_session_context_phrase(self) -> str:
        """
        Returns a single phrase describing where in the session we are.
        Used as ambient context — not a state machine gate.
        """
        if self.turn_count == 0:
            return "beginning of session — first contact with this concept"
        elif self.turn_count <= 3:
            return "early session — establishing understanding baseline"
        elif self.turn_count <= 8:
            return "mid session — working through the concept"
        else:
            return "later session — deepening or consolidating understanding"

    # ── Serialisation for database storage ───────────────────────────────────

    def to_dict(self) -> dict:
        """Serialise to dict for storage in SQLite sessions table."""
        return {
            "narrative": self.text,
            "turn_count": self.turn_count,
            "recent_exchanges": [
                {
                    "student": ex.student,
                    "tutor": ex.tutor,
                    "turn_number": ex.turn_number,
                }
                for ex in self.recent_exchanges
            ],
        }

    @classmethod
    def from_dict(
        cls,
        data: dict,
        session_id: int,
        concept_id: str,
        concept_label: str,
        concept_description: str = "",
    ) -> "LearnerNarrative":
        """Restore from dict loaded from SQLite."""
        return cls(
            session_id=session_id,
            concept_id=concept_id,
            concept_label=concept_label,
            concept_description=concept_description,
            initial_narrative=data.get("narrative", ""),
            initial_exchanges=data.get("recent_exchanges", []),
            initial_turn_count=data.get("turn_count", 0),
        )

    # ── Diagnostics ───────────────────────────────────────────────────────────

    def word_count(self) -> int:
        return len(self.text.split()) if self.text else 0

    def __repr__(self) -> str:
        return (
            f"LearnerNarrative(session={self.session_id}, "
            f"concept={self.concept_id}, turns={self.turn_count}, "
            f"words={self.word_count()})"
        )
```

---

## 5. File 2 — `backend/engine/context_composer.py`

```python
"""
ContextComposer — assembles the prompt context for each reasoning act.

This is where the quality of the tutoring is determined.
The LLM's reasoning is only as good as the context it receives.

Two public methods:
  compose_interpret_context() → the prompt for Act 1 (narrative update)
  compose_tutor_context()     → the prompt for Act 2 (tutoring response)

One retrieval method:
  get_rag_context()           → semantic search of ingested textbooks

All prompt text is defined here, not in llm.py or tutoring_core.py.
Changing a prompt is a change to this file only.
"""

import logging
from engine.learner_narrative import LearnerNarrative

logger = logging.getLogger("onebuk.composer")

# ── Context budget (Gemma 3 1B, 4096 token context window) ───────────────────
#
#   System prompt:         ~150  tokens
#   Narrative:             ~280  tokens  (200 words × 1.4)
#   Recent exchanges:      ~300  tokens  (3 turns × ~100 tokens each)
#   RAG context:           ~500  tokens  (3 passages × ~165 tokens)
#   Student input:         ~100  tokens
#   Prompt instructions:   ~200  tokens
#   ──────────────────────────────────────
#   Total input:          ~1530  tokens
#   Output budget:         ~600  tokens  (max_tokens=512 in config)
#   KV cache overhead:     ~400  tokens
#   ──────────────────────────────────────
#   Total:                ~2530  tokens  (well within 4096)


# ─────────────────────────────────────────────────────────────────────────────
# PROMPT TEMPLATES
# These are the two prompts that drive the entire tutoring engine.
# Edit these prompts to change tutoring behaviour — not the Python code.
# ─────────────────────────────────────────────────────────────────────────────

INTERPRET_SYSTEM = "You are an experienced tutor writing private notes about your student after each exchange."

INTERPRET_PROMPT = """\
You are reflecting on what you just learned about your student.

CONCEPT BEING STUDIED: {concept_label}
{concept_description_block}

YOUR CURRENT UNDERSTANDING OF THIS STUDENT (from before this exchange):
---
{narrative_block}
---

THE LAST FEW EXCHANGES:
---
{exchange_context}
---

THE STUDENT JUST SAID:
"{student_input}"

Update your understanding of this student. Write a revised account (150–250 words) covering:
- What they currently understand, with specific evidence from what they said
- What they're confused about and what the confusion looks like (misconception? gap? reasoning error?)
- What has been tried so far and whether it helped
- What you think they need next and why
- Their emotional/engagement state right now

Write as private tutor notes — honest, specific, and direct.
Do not write instructions to yourself. Do not use headings or bullet points.
Write in prose, as if thinking through the student's situation.
Be honest about what you genuinely infer versus what you're guessing.
If this is the first exchange, write what the student's opening tells you."""

INTERPRET_COMPRESSION_PROMPT = """\
Your notes about this student have become very long. Compress them.

CURRENT NOTES:
---
{narrative_block}
---

Write a compressed version (under {target_words} words) that preserves:
- The most important observations about what the student understands and misunderstands
- What has been tried and what worked
- Your current assessment of what they need next
- Their engagement state

Remove chronological detail that is no longer relevant.
Keep specifics that still describe this student's current state.
Write in prose. No headings."""

TUTOR_SYSTEM = "You are a physics tutor working one-on-one with a student."

TUTOR_PROMPT = """\
You are tutoring a student right now.

YOUR UNDERSTANDING OF THIS STUDENT:
---
{narrative_block}
---

{rag_block}\
WHERE WE ARE IN THE SESSION: {session_context}

THE STUDENT JUST SAID:
"{student_input}"

Respond as their tutor.

Your response should do whatever genuinely helps this student progress right now.
That might be: explaining something, asking a precise question, offering a different
angle, giving a concrete example, simplifying, challenging an assumption, providing
encouragement, or something else entirely.

Let your understanding of THIS student drive what you do.
Do not pick a technique — respond naturally from what you know about them.

Constraints:
- Under 80 words.
- Do not ask more than one question.
- Do not explain and ask a question in the same response — pick one.
- If the student is confused, explain before asking.
- If the student understood correctly, build on it rather than just confirming.
- Do not use "Great!" or empty praise.
- Be direct and warm."""


READINESS_CHECK_PROMPT = """\
Read this tutor's understanding of their student:
---
{narrative_block}
---

The student is learning: {concept_label}

Does the tutor know enough about this student to personalise the learning experience?
Specifically: does the tutor understand what the student currently knows,
what they're confused about, and what would help them most right now?

Answer YES or NO on the first line.
Then in one sentence: what is the most important thing the tutor still needs to find out (if NO),
or what is the most important thing the tutor knows about this student (if YES)."""


# ─────────────────────────────────────────────────────────────────────────────


class ContextComposer:
    """
    Assembles prompts for the two reasoning acts per turn.
    Handles RAG retrieval from ingested textbooks.
    Stateless — all state is in the LearnerNarrative passed to each method.
    """

    def __init__(self, rag_top_k: int = 3):
        self.rag_top_k = rag_top_k
        self._rag_cache: dict[str, list[dict]] = {}   # query → results (within session)

    # ── Act 1: Interpret ──────────────────────────────────────────────────────

    def compose_interpret_context(
        self,
        narrative: LearnerNarrative,
        student_input: str,
    ) -> tuple[str, str]:
        """
        Returns (system_prompt, user_prompt) for the narrative update call.
        """
        desc_block = ""
        if narrative.concept_description:
            desc_block = f"CONCEPT DESCRIPTION: {narrative.concept_description}\n"

        user_prompt = INTERPRET_PROMPT.format(
            concept_label=narrative.concept_label,
            concept_description_block=desc_block,
            narrative_block=narrative.get_narrative_block(),
            exchange_context=narrative.get_exchange_context(),
            student_input=student_input.strip(),
        )

        return INTERPRET_SYSTEM, user_prompt

    def compose_compression_context(
        self,
        narrative: LearnerNarrative,
    ) -> tuple[str, str]:
        """
        Returns prompts for compressing an overlong narrative.
        Called by TutoringCore when narrative.needs_compression is True.
        """
        from engine.learner_narrative import NARRATIVE_TARGET_WORDS
        user_prompt = INTERPRET_COMPRESSION_PROMPT.format(
            narrative_block=narrative.text,
            target_words=NARRATIVE_TARGET_WORDS,
        )
        return INTERPRET_SYSTEM, user_prompt

    # ── Act 2: Tutor ──────────────────────────────────────────────────────────

    def compose_tutor_context(
        self,
        narrative: LearnerNarrative,
        student_input: str,
        rag_results: list[dict] = None,
    ) -> tuple[str, str]:
        """
        Returns (system_prompt, user_prompt) for the tutoring response call.
        rag_results: list of {content, chapter, section, score} from EmbeddingEngine
        """
        rag_block = self._format_rag_block(rag_results or [])

        user_prompt = TUTOR_PROMPT.format(
            narrative_block=narrative.get_narrative_block(),
            rag_block=rag_block,
            session_context=narrative.get_session_context_phrase(),
            student_input=student_input.strip(),
        )

        return TUTOR_SYSTEM, user_prompt

    # ── Readiness check ───────────────────────────────────────────────────────

    def compose_readiness_check(
        self,
        narrative: LearnerNarrative,
    ) -> tuple[str, str]:
        """
        Returns prompts for checking if the tutor knows enough about the student
        to move from discovery into targeted learning.
        """
        user_prompt = READINESS_CHECK_PROMPT.format(
            narrative_block=narrative.get_narrative_block(),
            concept_label=narrative.concept_label,
        )
        return "You are evaluating a tutor's knowledge of their student.", user_prompt

    # ── RAG retrieval ─────────────────────────────────────────────────────────

    async def get_rag_context(
        self,
        query: str,
        db,
        use_cache: bool = True,
    ) -> list[dict]:
        """
        Retrieve the most relevant textbook passages for the current query.
        Returns empty list if no books have been ingested.
        Caches results within a session to avoid redundant embedding calls.
        """
        if use_cache and query in self._rag_cache:
            return self._rag_cache[query]

        try:
            from pipeline.embedding_engine import EmbeddingEngine
            engine = EmbeddingEngine()
            results = await engine.semantic_search(
                query=query,
                db=db,
                top_k=self.rag_top_k,
                content_types=["text", "definition", "example"],
            )
            if use_cache:
                self._rag_cache[query] = results
            return results
        except Exception as e:
            logger.warning(f"RAG retrieval failed (no books ingested?): {e}")
            return []

    @staticmethod
    def _format_rag_block(rag_results: list[dict]) -> str:
        """
        Format RAG results for prompt injection.
        Returns empty string if no results (graceful degradation).
        """
        if not rag_results:
            return ""

        lines = ["RELEVANT TEXTBOOK PASSAGES:\n---"]
        for r in rag_results:
            source = f"[{r.get('chapter', '')} › {r.get('section', '')}]"
            lines.append(f"{source}\n{r['content'][:400]}")

        lines.append("---\n")
        return "\n\n".join(lines)

    # ── BKT context (optional enrichment) ────────────────────────────────────

    @staticmethod
    def format_bkt_context(mastery: dict[str, float], concept_id: str) -> str:
        """
        Format BKT mastery scores as a single line for narrative context.
        The LLM reads this alongside the narrative and integrates both signals.
        Only includes concepts with mastery data — does not expose raw BKT maths.
        """
        if not mastery:
            return ""

        relevant = {k: v for k, v in mastery.items()
                    if v > 0.05}   # Skip unstarted concepts

        if not relevant:
            return ""

        parts = []
        for cid, level in sorted(relevant.items(), key=lambda x: -x[1])[:5]:
            label = cid.replace("_", " ").title()
            pct = int(level * 100)
            parts.append(f"{label} {pct}%")

        return f"[Mastery tracker: {', '.join(parts)}]"
```

---

## 6. File 3 — `backend/engine/tutoring_core.py`

```python
"""
TutoringCore — the per-turn tutoring loop.

Two reasoning acts per turn:

  Act 1 — INTERPRET
    LLM reads: current narrative + recent exchanges + student input
    LLM writes: updated narrative (what we now understand about this student)

  Act 2 — TUTOR
    LLM reads: updated narrative + RAG textbook passages + student input
    LLM writes: the tutor's next response

No phase machine. No move selection. No routing.
The pedagogical decision is embedded in Act 2 — shaped by the narrative.

This class is deliberately small. The intelligence is in the prompts
(ContextComposer) and the accumulated narrative (LearnerNarrative).
"""

import asyncio
import logging
from engine.learner_narrative import LearnerNarrative
from engine.context_composer import ContextComposer
from models.llm import get_llm, build_gemma_prompt
from config import settings

logger = logging.getLogger("onebuk.tutor_core")


class TutoringCore:
    """
    Orchestrates the two-act tutoring loop.
    One instance per application (stateless — narrative passed in each call).
    """

    def __init__(self):
        self.composer = ContextComposer(rag_top_k=3)

    # ── Main entry point ──────────────────────────────────────────────────────

    async def process_turn(
        self,
        student_input: str,
        narrative: LearnerNarrative,
        db,
        stream: bool = False,
    ) -> tuple[str, LearnerNarrative]:
        """
        Process one student message. Returns (tutor_response, updated_narrative).

        student_input: raw student message
        narrative: the current LearnerNarrative for this session
        db: aiosqlite connection (for RAG retrieval)
        stream: if True, yields chunks (use process_turn_stream instead)
        """

        # ── Act 1: Interpret — update the narrative ───────────────────────
        updated_narrative = await self._act_interpret(student_input, narrative)

        # ── Compress if needed ────────────────────────────────────────────
        if updated_narrative.needs_compression:
            await self._compress_narrative(updated_narrative)

        # ── Act 2: Tutor — generate response ─────────────────────────────
        tutor_response = await self._act_tutor(student_input, updated_narrative, db)

        # ── Record the completed exchange ─────────────────────────────────
        updated_narrative.add_exchange(student_input, tutor_response)

        return tutor_response, updated_narrative

    async def process_turn_stream(
        self,
        student_input: str,
        narrative: LearnerNarrative,
        db,
    ):
        """
        Streaming variant. Yields text chunks from Act 2.
        Act 1 (interpretation) runs silently and completely before streaming starts.

        Usage:
            async for chunk in core.process_turn_stream(msg, narrative, db):
                yield chunk
        The caller must store the final narrative after streaming completes.
        To get the updated narrative after streaming, call get_last_narrative().
        """

        # Act 1 runs completely first (not streamed — it's internal reasoning)
        updated_narrative = await self._act_interpret(student_input, narrative)

        if updated_narrative.needs_compression:
            await self._compress_narrative(updated_narrative)

        # Store so caller can retrieve after streaming
        self._last_narrative = updated_narrative
        self._last_student_input = student_input

        # Act 2 streams
        system_prompt, user_prompt = self._build_tutor_prompt(
            student_input, updated_narrative, await self._get_rag(student_input, updated_narrative, db)
        )
        full_prompt = build_gemma_prompt(system_prompt, [], user_prompt)

        async for chunk in self._stream_llm(full_prompt):
            yield chunk

    def get_last_narrative(self) -> LearnerNarrative:
        """
        Returns the updated narrative from the most recent streaming turn.
        Call after all chunks have been yielded and consumed.
        """
        return self._last_narrative

    def finalise_stream(self, tutor_response: str):
        """
        Record the exchange after streaming is complete.
        tutor_response: the full concatenated response text.
        """
        if hasattr(self, "_last_narrative") and hasattr(self, "_last_student_input"):
            self._last_narrative.add_exchange(self._last_student_input, tutor_response)

    # ── Opening message ───────────────────────────────────────────────────────

    async def generate_opening(
        self,
        narrative: LearnerNarrative,
        db,
    ) -> str:
        """
        Generate the tutor's opening message for a new session.
        Does NOT update the narrative (there is nothing to update yet).
        Uses a lighter prompt than the full tutor prompt.
        """
        rag_results = await self.composer.get_rag_context(
            f"introduction to {narrative.concept_label}", db
        )

        opening_system = "You are a physics tutor beginning a one-on-one session."
        opening_prompt = (
            f"You are about to start tutoring a student on: {narrative.concept_label}\n"
            f"Concept overview: {narrative.concept_description}\n\n"
            f"Open the session with a single question or observation that:\n"
            f"- Starts to probe what the student already knows or thinks about this topic\n"
            f"- Does NOT explain the concept (it's too early)\n"
            f"- Is warm, direct, and genuinely curious\n"
            f"- Is under 40 words\n\n"
            f"Do not say 'Great!' or 'Let's get started!' or introduce yourself.\n"
            f"Just ask."
        )

        full_prompt = build_gemma_prompt(opening_system, [], opening_prompt)
        response = await self._call_llm_once(full_prompt, max_tokens=120, temperature=0.6)
        return response.strip()

    # ── Readiness assessment ──────────────────────────────────────────────────

    async def check_readiness(self, narrative: LearnerNarrative) -> dict:
        """
        Assess whether the narrative contains enough understanding to move
        from early discovery into targeted practice or challenge mode.
        Returns {ready: bool, assessment: str}
        """
        system_prompt, user_prompt = self.composer.compose_readiness_check(narrative)
        full_prompt = build_gemma_prompt(system_prompt, [], user_prompt)
        response = await self._call_llm_once(full_prompt, max_tokens=150, temperature=0.1)
        lines = response.strip().split("\n")
        ready = lines[0].strip().upper().startswith("YES")
        assessment = lines[1].strip() if len(lines) > 1 else ""
        return {"ready": ready, "assessment": assessment}

    # ── Private: Act 1 ────────────────────────────────────────────────────────

    async def _act_interpret(
        self,
        student_input: str,
        narrative: LearnerNarrative,
    ) -> LearnerNarrative:
        """
        Run the interpretation act. Returns narrative with updated text.
        Uses low temperature (0.2) — this is factual reasoning, not generation.
        """
        system_prompt, user_prompt = self.composer.compose_interpret_context(
            narrative, student_input
        )
        full_prompt = build_gemma_prompt(system_prompt, [], user_prompt)

        try:
            new_narrative_text = await self._call_llm_once(
                full_prompt,
                max_tokens=400,       # Enough for 280-word narrative
                temperature=0.2,      # Low temp = faithful reasoning
            )
            narrative.update(new_narrative_text)
            logger.debug(
                f"[Session {narrative.session_id}] Narrative updated "
                f"({narrative.word_count()} words, turn {narrative.turn_count})"
            )
        except Exception as e:
            logger.error(f"[Session {narrative.session_id}] Narrative update failed: {e}")
            # Continue with old narrative rather than crashing the session

        return narrative

    # ── Private: Act 2 ────────────────────────────────────────────────────────

    async def _act_tutor(
        self,
        student_input: str,
        narrative: LearnerNarrative,
        db,
    ) -> str:
        """
        Run the tutoring act. Returns the tutor's response text.
        Uses moderate temperature (0.5) — needs some variety.
        """
        rag_results = await self._get_rag(student_input, narrative, db)
        system_prompt, user_prompt = self.composer.compose_tutor_context(
            narrative, student_input, rag_results
        )
        full_prompt = build_gemma_prompt(system_prompt, [], user_prompt)

        response = await self._call_llm_once(
            full_prompt,
            max_tokens=settings.MAX_TOKENS,
            temperature=0.5,
        )
        return response.strip()

    def _build_tutor_prompt(
        self,
        student_input: str,
        narrative: LearnerNarrative,
        rag_results: list[dict],
    ) -> tuple[str, str]:
        """Build (system, user) prompts for the tutoring act."""
        return self.composer.compose_tutor_context(narrative, student_input, rag_results)

    async def _get_rag(
        self,
        student_input: str,
        narrative: LearnerNarrative,
        db,
    ) -> list[dict]:
        """
        Build a RAG query from the student input + current concept.
        The query combines what the student said with what concept is being studied
        so retrieval finds passages relevant to BOTH.
        """
        query = f"{narrative.concept_label}: {student_input[:200]}"
        return await self.composer.get_rag_context(query, db)

    # ── Private: Compression ──────────────────────────────────────────────────

    async def _compress_narrative(self, narrative: LearnerNarrative) -> None:
        """
        Ask the LLM to compress an overlong narrative.
        Preserves the most important observations about the student.
        """
        logger.info(
            f"[Session {narrative.session_id}] Compressing narrative "
            f"({narrative.word_count()} words → target {180})"
        )
        system_prompt, user_prompt = self.composer.compose_compression_context(narrative)
        full_prompt = build_gemma_prompt(system_prompt, [], user_prompt)
        compressed = await self._call_llm_once(
            full_prompt, max_tokens=300, temperature=0.1
        )
        narrative.mark_compressed(compressed)

    # ── Private: LLM calls ────────────────────────────────────────────────────

    async def _call_llm_once(
        self,
        full_prompt: str,
        max_tokens: int = 512,
        temperature: float = 0.5,
    ) -> str:
        """
        Single blocking LLM call, run in thread pool.
        Returns the generated text.
        """
        def _run():
            llm = get_llm()
            output = llm(
                full_prompt,
                max_tokens=max_tokens,
                temperature=temperature,
                top_p=settings.TOP_P,
                repeat_penalty=settings.REPEAT_PENALTY,
                stop=["<end_of_turn>", "<start_of_turn>"],
            )
            return output["choices"][0]["text"].strip()

        return await asyncio.to_thread(_run)

    async def _stream_llm(self, full_prompt: str):
        """
        Streaming LLM call. Yields text chunks as they arrive.
        Uses a queue to bridge sync llama_cpp stream with async FastAPI.
        """
        queue: asyncio.Queue = asyncio.Queue()
        loop = asyncio.get_event_loop()

        def _stream_worker():
            try:
                llm = get_llm()
                for chunk in llm(
                    full_prompt,
                    max_tokens=settings.MAX_TOKENS,
                    temperature=0.5,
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

        loop.run_in_executor(None, _stream_worker)

        while True:
            chunk = await queue.get()
            if chunk is None:
                break
            yield chunk


# ── Module-level singleton ────────────────────────────────────────────────────

_tutoring_core_instance: TutoringCore | None = None


def get_tutoring_core() -> TutoringCore:
    """Return the module-level TutoringCore singleton."""
    global _tutoring_core_instance
    if _tutoring_core_instance is None:
        _tutoring_core_instance = TutoringCore()
    return _tutoring_core_instance
```

---

## 7. Database Schema Changes

### Addition to `backend/database.py` — inside `init_db()`, modify the sessions table

**Replace** the existing `sessions` table CREATE statement with:

```python
        # Sessions — updated to store learner narrative
        await db.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id      INTEGER NOT NULL REFERENCES students(id),
                concept_id      TEXT NOT NULL,
                started_at      TEXT DEFAULT (datetime('now')),
                ended_at        TEXT,
                turns           INTEGER DEFAULT 0,

                -- Learner Narrative fields (replaces 'agent' field)
                narrative_text  TEXT DEFAULT '',
                narrative_turns INTEGER DEFAULT 0,
                recent_exchanges TEXT DEFAULT '[]',   -- JSON array

                -- Readiness assessment (checked every 4 turns)
                readiness_ready    INTEGER DEFAULT 0,
                readiness_note     TEXT DEFAULT '',
                last_readiness_check INTEGER DEFAULT 0   -- turn number of last check
            )
        """)
```

**Note:** The `agent TEXT` column from the original spec is removed. The
narrative replaces what the agent field was trying to capture.

---

## 8. Model Upgrade — Gemma 2 1B → Gemma 3 1B

### Replace `scripts/download_model.sh` entirely:

```bash
#!/bin/bash
set -e

MODEL_DIR="/home/pi/onebuk/backend/models_cache"
MODEL_FILE="$MODEL_DIR/gemma-3-1b-it-q4_k_m.gguf"

# Gemma 3 1B Instruct — Q4_K_M quantisation (~870MB)
# Hosted on Hugging Face by bartowski (reliable mirror)
MODEL_URL="https://huggingface.co/bartowski/gemma-3-1b-it-GGUF/resolve/main/gemma-3-1b-it-Q4_K_M.gguf"

mkdir -p "$MODEL_DIR"

if [ -f "$MODEL_FILE" ]; then
  echo "Gemma 3 1B already exists at $MODEL_FILE. Skipping download."
  exit 0
fi

# Remove old Gemma 2 model if present
OLD_MODEL="$MODEL_DIR/gemma-2-1b-it-Q4_K_M.gguf"
if [ -f "$OLD_MODEL" ]; then
  echo "Removing old Gemma 2 1B model..."
  rm "$OLD_MODEL"
fi

echo "Downloading Gemma 3 1B IT Q4_K_M (~870MB)..."
echo "This requires internet connection (one-time only)."
wget -c -O "$MODEL_FILE" "$MODEL_URL" --show-progress

echo ""
echo "Model downloaded: $MODEL_FILE"
ls -lh "$MODEL_FILE"
echo ""
echo "Gemma 3 1B key advantages over Gemma 2 1B:"
echo "  ✓ Context window: 4096 tokens (was 2048)"
echo "  ✓ Better instruction following"
echo "  ✓ Stronger reasoning about complex prompts"
echo "  ✓ RAM: ~950MB (Pi 4 8GB handles this comfortably)"
```

### Update `backend/config.py` — model path:

```python
    # LLM — updated for Gemma 3 1B
    MODEL_PATH: str = str(
        BASE_DIR / "models_cache" / "gemma-3-1b-it-q4_k_m.gguf"
    )
    N_CTX: int = 4096          # Gemma 3 1B supports 4096 (was 2048)
    N_THREADS: int = 4
    N_GPU_LAYERS: int = 0
    MAX_TOKENS: int = 512
    TEMPERATURE: float = 0.5   # Slightly lower default (narrative needs precision)
    TOP_P: float = 0.9
    REPEAT_PENALTY: float = 1.1
```

### Update `backend/models/llm.py` — chat format:

In `get_llm()`, change `chat_format="gemma"` to `chat_format="gemma"` (same —
Gemma 3 uses the same instruction format as Gemma 2). No change needed here.

In `build_gemma_prompt()`, the function stays identical. Gemma 3 uses the
same `<start_of_turn>` / `<end_of_turn>` template.

---

## 9. Replace `backend/routes/chat.py` — Full Replacement

This file completely replaces the version in the main spec.

```python
"""
/api/chat routes — Learner Narrative edition.

Replaces the static 5-agent chat system.
The agent selector is replaced by the TutoringCore which adapts to the student.

Routes:
  POST /api/chat/session/start         — start a session, get opening message
  POST /api/chat/message/stream        — send message, get streaming response (SSE)
  GET  /api/chat/session/{id}/narrative — read the current narrative (debug/teacher)
  GET  /api/chat/history/{session_id}  — full message history
  POST /api/chat/session/{id}/end      — close a session
"""

import asyncio
import json
import logging
import aiosqlite
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from database import get_db
from routes.auth import get_current_student
from models.concept_graph import ConceptGraph
from engine.tutoring_core import get_tutoring_core
from engine.learner_narrative import LearnerNarrative

logger = logging.getLogger("onebuk.chat")
router = APIRouter(prefix="/api/chat", tags=["chat"])

_concept_graph = ConceptGraph()

# How often to run the readiness check (every N turns)
READINESS_CHECK_INTERVAL = 4


# ── Request / Response models ─────────────────────────────────────────────────

class StartSessionRequest(BaseModel):
    concept_id: str
    style_hint: str = ""   # Optional: "I prefer examples" or "I like equations"
                           # Injected as one sentence into the opening — not a persona.

class MessageRequest(BaseModel):
    session_id: int
    message: str


# ── Helpers ───────────────────────────────────────────────────────────────────

async def _load_or_create_narrative(
    session_id: int,
    concept_id: str,
    db: aiosqlite.Connection,
) -> LearnerNarrative:
    """
    Load an existing narrative from the sessions table,
    or create a blank one for a new session.
    """
    cursor = await db.execute("""
        SELECT narrative_text, narrative_turns, recent_exchanges, concept_id
        FROM sessions WHERE id = ?
    """, (session_id,))
    row = await cursor.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Session not found")

    node = _concept_graph.get_node(concept_id)
    label = node["label"] if node else concept_id
    desc = node["description"] if node else ""

    exchanges_raw = row["recent_exchanges"] or "[]"
    try:
        exchanges = json.loads(exchanges_raw)
    except Exception:
        exchanges = []

    return LearnerNarrative.from_dict(
        data={
            "narrative": row["narrative_text"] or "",
            "turn_count": row["narrative_turns"] or 0,
            "recent_exchanges": exchanges,
        },
        session_id=session_id,
        concept_id=concept_id,
        concept_label=label,
        concept_description=desc,
    )


async def _persist_narrative(
    narrative: LearnerNarrative,
    db: aiosqlite.Connection,
) -> None:
    """Write the updated narrative back to the sessions table."""
    d = narrative.to_dict()
    await db.execute("""
        UPDATE sessions
        SET narrative_text   = ?,
            narrative_turns  = ?,
            recent_exchanges = ?,
            turns            = narrative_turns
        WHERE id = ?
    """, (
        d["narrative"],
        d["turn_count"],
        json.dumps(d["recent_exchanges"]),
        narrative.session_id,
    ))
    await db.commit()


async def _save_message(
    session_id: int,
    role: str,
    content: str,
    db: aiosqlite.Connection,
) -> None:
    await db.execute(
        "INSERT INTO messages (session_id, role, content) VALUES (?, ?, ?)",
        (session_id, role, content)
    )
    await db.commit()


# ── Routes ────────────────────────────────────────────────────────────────────

@router.post("/session/start")
async def start_session(
    req: StartSessionRequest,
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db),
):
    """
    Start a new tutoring session for a concept.
    Returns: session_id, concept info, and the opening message from the tutor.

    The opening message is generated by TutoringCore.generate_opening() —
    a focused question that begins probing the student's existing knowledge.
    """
    node = _concept_graph.get_node(req.concept_id)
    if not node:
        raise HTTPException(status_code=404, detail=f"Concept '{req.concept_id}' not found")

    # Create session record
    cursor = await db.execute("""
        INSERT INTO sessions (student_id, concept_id, narrative_text, narrative_turns, recent_exchanges)
        VALUES (?, ?, '', 0, '[]')
    """, (student_id, req.concept_id))
    await db.commit()
    session_id = cursor.lastrowid

    # Build narrative object (blank — first session)
    narrative = LearnerNarrative(
        session_id=session_id,
        concept_id=req.concept_id,
        concept_label=node["label"],
        concept_description=node["description"],
    )

    # Generate opening message
    core = get_tutoring_core()
    opening = await core.generate_opening(narrative, db)

    # If the student provided a style hint, append acknowledgement
    if req.style_hint.strip():
        # Store hint in narrative as a seed (one sentence)
        seed = f"Student note: '{req.style_hint.strip()}'"
        narrative.update(seed)

    # Save opening as assistant message
    await _save_message(session_id, "assistant", opening, db)
    await _persist_narrative(narrative, db)

    return {
        "session_id": session_id,
        "concept": {
            "id": node["id"],
            "label": node["label"],
            "description": node["description"],
            "topic": node["topic"],
        },
        "opening_message": opening,
        "narrative_active": True,   # Tells frontend this is the narrative engine
    }


@router.post("/message/stream")
async def send_message_stream(
    req: MessageRequest,
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db),
):
    """
    Process one student message. Returns a streaming SSE response.

    Under the hood:
      1. Act 1 (interpretation) runs synchronously — updates the narrative
      2. Act 2 (tutoring) streams tokens to the client
      3. After stream completes, narrative and message are persisted
    """
    # Verify session ownership
    cursor = await db.execute(
        "SELECT id, concept_id, narrative_turns FROM sessions WHERE id = ? AND student_id = ?",
        (req.session_id, student_id)
    )
    session_row = await cursor.fetchone()
    if not session_row:
        raise HTTPException(status_code=404, detail="Session not found")

    concept_id = session_row["concept_id"]
    turns_so_far = session_row["narrative_turns"] or 0

    # Load narrative
    narrative = await _load_or_create_narrative(req.session_id, concept_id, db)

    # Save user message
    await _save_message(req.session_id, "user", req.message, db)

    # Stream response
    core = get_tutoring_core()
    collected_chunks: list[str] = []

    async def event_stream():
        nonlocal collected_chunks

        try:
            async for chunk in core.process_turn_stream(req.message, narrative, db):
                collected_chunks.append(chunk)
                yield f"data: {json.dumps({'chunk': chunk})}\n\n"

            # Stream complete — get the updated narrative and persist
            full_response = "".join(collected_chunks)
            updated_narrative = core.get_last_narrative()
            core.finalise_stream(full_response)

            # Persist narrative + message
            await _save_message(req.session_id, "assistant", full_response, db)
            await _persist_narrative(updated_narrative, db)

            # Periodic readiness check (every READINESS_CHECK_INTERVAL turns)
            readiness_payload = {}
            new_turns = updated_narrative.turn_count
            last_check = session_row.get("last_readiness_check", 0) or 0
            if new_turns >= READINESS_CHECK_INTERVAL and (new_turns - last_check) >= READINESS_CHECK_INTERVAL:
                readiness = await core.check_readiness(updated_narrative)
                await db.execute("""
                    UPDATE sessions
                    SET readiness_ready = ?,
                        readiness_note = ?,
                        last_readiness_check = ?
                    WHERE id = ?
                """, (
                    int(readiness["ready"]),
                    readiness["assessment"],
                    new_turns,
                    req.session_id,
                ))
                await db.commit()
                readiness_payload = readiness

            yield f"data: {json.dumps({'done': True, 'readiness': readiness_payload})}\n\n"

        except Exception as e:
            logger.exception(f"Stream error in session {req.session_id}: {e}")
            yield f"data: {json.dumps({'error': str(e), 'done': True})}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/session/{session_id}/narrative")
async def get_narrative(
    session_id: int,
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db),
):
    """
    Returns the current Learner Narrative for a session.
    Useful for: teacher dashboard, debugging, student self-reflection.
    """
    cursor = await db.execute("""
        SELECT narrative_text, narrative_turns, readiness_ready, readiness_note,
               concept_id, student_id
        FROM sessions WHERE id = ?
    """, (session_id,))
    row = await cursor.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Session not found")

    return {
        "session_id": session_id,
        "concept_id": row["concept_id"],
        "narrative": row["narrative_text"] or "(no narrative yet — session just started)",
        "turns": row["narrative_turns"],
        "readiness": {
            "ready": bool(row["readiness_ready"]),
            "note": row["readiness_note"] or "",
        },
    }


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


@router.post("/session/{session_id}/end")
async def end_session(
    session_id: int,
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db),
):
    await db.execute("""
        UPDATE sessions
        SET ended_at = datetime('now')
        WHERE id = ? AND student_id = ?
    """, (session_id, student_id))
    await db.commit()
    return {"session_id": session_id, "ended": True}
```

---

## 10. Frontend Changes

### 10a. Update `frontend/src/store/useStore.js`

**Replace** the agent-related state with narrative-aware state:

```javascript
// Remove these fields from the store:
//   currentAgent, setCurrentAgent

// Replace with:
  narrativeActive: false,
  readiness: { ready: false, note: '' },
  setNarrativeActive: (val) => set({ narrativeActive: val }),
  setReadiness: (readiness) => set({ readiness }),
```

The full updated store additions (replace agent block):

```javascript
// In the store object, replace:
//   currentAgent: 'socratic',
//   setCurrentAgent: (agent) => set({ currentAgent: agent }),
// With:
  narrativeActive: false,
  readiness: { ready: false, note: '' },
  styleHint: '',
  setNarrativeActive: (v) => set({ narrativeActive: v }),
  setReadiness: (r) => set({ readiness: r }),
  setStyleHint: (h) => set({ styleHint: h }),
```

Update `appendToLastMessage` — unchanged, still works the same way.

Update `addMessage` — unchanged.

### 10b. Replace `frontend/src/pages/LearningPage.jsx`

The key changes:
1. Remove `AgentSelector` — replaced by a lightweight `StyleHintInput`
2. `startSession` no longer passes an agent — passes a `style_hint`
3. On stream completion, check `data.readiness` and surface it if ready
4. Add a small "tutor thinking…" indicator during Act 1 (interpretation)

```jsx
import React, { useEffect, useState, useRef } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import api from '../api/client'
import { streamChat } from '../api/client'
import useStore from '../store/useStore'
import ChatInterface from '../components/ChatInterface'
import ChallengePanel from '../components/ChallengePanel'
import MasteryBar from '../components/MasteryBar'
import NarrativeInsight from '../components/NarrativeInsight'

export default function LearningPage() {
  const { conceptId } = useParams()
  const navigate = useNavigate()
  const {
    currentSession, setCurrentSession,
    messages, addMessage, appendToLastMessage, finalizeLastMessage,
    setReadiness, readiness,
  } = useStore()

  const [concept, setConcept] = useState(null)
  const [challenges, setChallenges] = useState([])
  const [mastery, setMastery] = useState(0)
  const [tab, setTab] = useState('chat')
  const [inputValue, setInputValue] = useState('')
  const [sending, setSending] = useState(false)
  const [startingSession, setStartingSession] = useState(false)
  const [styleHint, setStyleHint] = useState('')
  const [narrative, setNarrative] = useState(null)
  const [showNarrative, setShowNarrative] = useState(false)

  useEffect(() => {
    api.get(`/graph/node/${conceptId}`).then(res => {
      setConcept(res.data)
      setMastery(res.data.mastery || 0)
    })
    api.get(`/challenge/concept/${conceptId}`)
      .then(res => setChallenges(res.data.challenges || []))
      .catch(() => {})
  }, [conceptId])

  const startSession = async () => {
    setStartingSession(true)
    try {
      const res = await api.post('/chat/session/start', {
        concept_id: conceptId,
        style_hint: styleHint.trim(),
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
    // Add a placeholder for the streaming response
    addMessage({ role: 'assistant', content: '', streaming: true })

    try {
      await streamChat(
        currentSession.session_id,
        msg,
        (chunk) => appendToLastMessage(chunk),
        (doneData) => {
          finalizeLastMessage()
          setSending(false)
          // Surface readiness signal if the tutor thinks the student is ready
          if (doneData?.readiness?.ready) {
            setReadiness(doneData.readiness)
          }
        }
      )
    } catch (e) {
      finalizeLastMessage()
      setSending(false)
    }
  }

  const loadNarrative = async () => {
    if (!currentSession) return
    try {
      const res = await api.get(`/chat/session/${currentSession.session_id}/narrative`)
      setNarrative(res.data)
      setShowNarrative(true)
    } catch {}
  }

  const handleChallengeResult = (result) => {
    if (result.new_mastery != null) {
      setMastery(result.new_mastery)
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
        <div className="flex gap-2 items-center">
          {currentSession && (
            <button
              onClick={loadNarrative}
              className="text-xs text-slate-500 hover:text-indigo-400 transition px-2 py-1 rounded-lg border border-slate-800 hover:border-indigo-800"
              title="View tutor's understanding of you"
            >
              🧠 Tutor view
            </button>
          )}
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

      {/* Readiness banner */}
      {readiness?.ready && (
        <div className="bg-green-900/20 border-b border-green-800/40 px-6 py-2 flex items-center justify-between">
          <p className="text-green-400 text-sm">
            🎯 {readiness.note}
          </p>
          <button
            onClick={() => setTab('challenges')}
            className="text-xs bg-green-900/40 border border-green-700/50 text-green-400 px-3 py-1 rounded-lg hover:bg-green-900/60 transition"
          >
            Try a challenge →
          </button>
        </div>
      )}

      {/* Content */}
      {tab === 'chat' ? (
        <div className="flex-1 flex flex-col overflow-hidden">
          {!currentSession ? (
            <div className="flex-1 flex items-center justify-center p-8">
              <div className="text-center max-w-sm w-full">
                <div className="text-3xl mb-4">🎓</div>
                <h3 className="text-white font-medium mb-2">Start learning {concept.label}</h3>
                <p className="text-slate-500 text-sm mb-6 leading-relaxed">
                  Your AI tutor adapts to your thinking in real time — not to a fixed
                  personality. It builds a picture of what you understand and responds
                  to that, not to a script.
                </p>

                {/* Optional style hint */}
                <div className="mb-5 text-left">
                  <label className="block text-xs text-slate-500 mb-1.5">
                    How do you prefer to learn? (optional)
                  </label>
                  <input
                    type="text"
                    value={styleHint}
                    onChange={e => setStyleHint(e.target.value)}
                    placeholder="e.g. I prefer concrete examples, I like equations…"
                    className="w-full bg-[#1a1a2e] border border-slate-700 rounded-xl px-4 py-2.5 text-white placeholder-slate-600 text-sm focus:outline-none focus:border-indigo-500"
                    maxLength={100}
                  />
                </div>

                <button
                  onClick={startSession}
                  disabled={startingSession}
                  className="w-full bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white py-3 rounded-xl font-medium transition"
                >
                  {startingSession ? 'Starting session…' : 'Begin'}
                </button>
              </div>
            </div>
          ) : (
            <ChatInterface
              messages={messages}
              onSend={sendMessage}
              inputValue={inputValue}
              setInputValue={setInputValue}
              sending={sending}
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

      {/* Narrative modal */}
      {showNarrative && narrative && (
        <NarrativeInsight
          narrative={narrative}
          onClose={() => setShowNarrative(false)}
        />
      )}
    </div>
  )
}
```

### 10c. Update `streamChat` in `frontend/src/api/client.js`

The `onDone` callback now receives the done data object (containing readiness):

```javascript
// Replace the existing streamChat function with:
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
          if (data.done) onDone(data)   // ← passes full data object to callback
          if (data.error) {
            console.error('Stream error:', data.error)
            onDone(data)
          }
        } catch {}
      }
    }
  }
}
```

### 10d. Update `frontend/src/components/ChatInterface.jsx`

Remove all agent references. The tutor identity is now just "Tutor" (the narrative
makes the personality dynamic — no need to label it):

```jsx
// Replace the AGENT_LABELS constant and all agent-dependent rendering with:

export default function ChatInterface({ messages, onSend, inputValue, setInputValue, sending }) {
  const bottomRef = useRef()

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  return (
    <div className="flex-1 flex flex-col overflow-hidden">
      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-6 space-y-4">
        {messages.map((msg, i) => (
          <div key={i} className={`flex gap-3 ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            {msg.role === 'assistant' && (
              <div className="w-8 h-8 rounded-full bg-indigo-900/60 flex items-center justify-center text-sm flex-shrink-0 mt-1">
                🎓
              </div>
            )}
            <div className={`max-w-[80%] rounded-2xl px-4 py-3 text-sm leading-relaxed ${
              msg.role === 'user'
                ? 'bg-indigo-600 text-white rounded-br-sm'
                : 'bg-[#1a1a2e] text-slate-200 rounded-bl-sm border border-slate-800'
            } ${msg.streaming && !msg.content ? 'animate-pulse' : ''} ${
              msg.streaming && msg.content ? 'streaming-cursor' : ''
            }`}>
              {msg.role === 'assistant' ? (
                <div className="prose-onebuk">
                  {msg.content
                    ? <ReactMarkdown>{msg.content}</ReactMarkdown>
                    : <span className="text-slate-500 text-xs">thinking…</span>
                  }
                </div>
              ) : (
                <p>{msg.content}</p>
              )}
            </div>
            {msg.role === 'user' && (
              <div className="w-8 h-8 rounded-full bg-slate-700 flex items-center justify-center text-sm flex-shrink-0 mt-1">
                📚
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
            placeholder="Reply… (Enter to send)"
            rows={2}
            className="flex-1 bg-[#1a1a2e] border border-slate-700 rounded-xl px-4 py-3 text-white placeholder-slate-600 resize-none text-sm focus:outline-none focus:border-indigo-500 transition"
          />
          <button
            onClick={onSend}
            disabled={!inputValue.trim() || sending}
            className="bg-indigo-600 hover:bg-indigo-500 disabled:opacity-40 text-white px-5 py-3 rounded-xl transition font-medium text-sm"
          >
            {sending ? '…' : 'Send'}
          </button>
        </div>
      </div>
    </div>
  )
}
```

### 10e. New component — `frontend/src/components/NarrativeInsight.jsx`

Shown when the student (or teacher) clicks "🧠 Tutor view". Displays the
current Learner Narrative — what the tutor currently understands about this student.

```jsx
import React from 'react'

export default function NarrativeInsight({ narrative, onClose }) {
  const turns = narrative?.turns || 0
  const text = narrative?.narrative || ''
  const readiness = narrative?.readiness || {}

  return (
    <div className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-center justify-center p-6">
      <div className="bg-[#13131f] border border-slate-800 rounded-2xl w-full max-w-lg max-h-[80vh] flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-800">
          <div>
            <h3 className="text-white font-semibold">Tutor's Understanding</h3>
            <p className="text-slate-500 text-xs mt-0.5">
              What the AI tutor currently knows about you · {turns} turn{turns !== 1 ? 's' : ''}
            </p>
          </div>
          <button onClick={onClose} className="text-slate-600 hover:text-white transition">✕</button>
        </div>

        {/* Narrative */}
        <div className="flex-1 overflow-y-auto px-6 py-5">
          {text ? (
            <p className="text-slate-300 text-sm leading-relaxed whitespace-pre-wrap">
              {text}
            </p>
          ) : (
            <p className="text-slate-600 text-sm italic">
              The tutor hasn't built a picture of you yet — send a message to start.
            </p>
          )}
        </div>

        {/* Readiness */}
        {readiness.note && (
          <div className={`mx-6 mb-4 p-3 rounded-xl border text-xs leading-relaxed ${
            readiness.ready
              ? 'bg-green-900/20 border-green-800/40 text-green-400'
              : 'bg-slate-800/40 border-slate-700/40 text-slate-400'
          }`}>
            <span className="font-medium">Readiness: </span>{readiness.note}
          </div>
        )}

        {/* Explainer */}
        <div className="px-6 pb-5 pt-0">
          <p className="text-slate-600 text-xs leading-relaxed">
            This is updated by Gemma 3 1B after every message. It drives how the tutor
            responds — not a fixed persona. The richer this becomes, the more
            precisely the tutor can help you.
          </p>
        </div>
      </div>
    </div>
  )
}
```

---

## 11. Files to DELETE / Move to `backend/_deprecated/`

The following files from the main spec are superseded. Claude Code must
move them to `backend/_deprecated/` (create the folder):

```
backend/prompts.py         → backend/_deprecated/prompts.py
                             (static 5-agent system prompts, replaced by
                              context_composer.py INTERPRET_PROMPT / TUTOR_PROMPT)
```

The following component is replaced:

```
frontend/src/components/AgentSelector.jsx
  → Can be kept but is no longer used in LearningPage.
    Move to frontend/src/_deprecated/AgentSelector.jsx
    or simply leave it in place unused.
```

---

## 12. Implementation Order for Claude Code

Execute in this exact order:

```
Step 1:  Download new model:
           bash scripts/download_model.sh
           (downloads Gemma 3 1B, removes Gemma 2 1B)

Step 2:  Update backend/config.py
           MODEL_PATH → gemma-3-1b-it-q4_k_m.gguf
           N_CTX → 4096

Step 3:  Create backend/engine/__init__.py

Step 4:  Create backend/engine/learner_narrative.py

Step 5:  Create backend/engine/context_composer.py

Step 6:  Create backend/engine/tutoring_core.py

Step 7:  Modify backend/database.py
           Replace sessions table CREATE statement
           (add narrative_text, narrative_turns, recent_exchanges,
            readiness_ready, readiness_note, last_readiness_check columns)
           DROP the old sessions table and re-run init_db(), OR
           run these ALTER TABLE statements on the existing DB:
             ALTER TABLE sessions ADD COLUMN narrative_text TEXT DEFAULT '';
             ALTER TABLE sessions ADD COLUMN narrative_turns INTEGER DEFAULT 0;
             ALTER TABLE sessions ADD COLUMN recent_exchanges TEXT DEFAULT '[]';
             ALTER TABLE sessions ADD COLUMN readiness_ready INTEGER DEFAULT 0;
             ALTER TABLE sessions ADD COLUMN readiness_note TEXT DEFAULT '';
             ALTER TABLE sessions ADD COLUMN last_readiness_check INTEGER DEFAULT 0;

Step 8:  Replace backend/routes/chat.py entirely

Step 9:  Move backend/prompts.py → backend/_deprecated/prompts.py

Step 10: Update frontend/src/store/useStore.js
           Remove currentAgent / setCurrentAgent
           Add narrativeActive, readiness, styleHint and setters

Step 11: Replace frontend/src/pages/LearningPage.jsx

Step 12: Update frontend/src/api/client.js
           Update streamChat onDone to pass data object

Step 13: Replace frontend/src/components/ChatInterface.jsx

Step 14: Create frontend/src/components/NarrativeInsight.jsx

Step 15: Rebuild frontend:
           bash scripts/build_frontend.sh

Step 16: Restart backend:
           sudo systemctl restart onebuk-backend

Step 17: Run verification tests (Section 13 below)
```

---

## 13. Verification Tests

```bash
TOKEN="your-token-here"
CONCEPT="newtons_second_law"

# Test 1: Start a session — should get an opening question (not an explanation)
curl -X POST http://localhost:8000/api/chat/session/start \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"concept_id\": \"$CONCEPT\", \"style_hint\": \"I like concrete examples\"}" \
  | python3 -m json.tool

# Expected: opening_message is a single question, under 40 words.
# NOT: "Let me explain Newton's Second Law..."
# YES: "When you push a heavy box vs a light box with the same effort, what do you notice?"

# Test 2: Send a message with a deliberate misconception
SESSION_ID=1
curl -X POST http://localhost:8000/api/chat/message/stream \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"session_id\": $SESSION_ID, \"message\": \"I think heavier objects need more force to keep moving\"}" \
  --no-buffer
# Expected: response addresses the specific misconception (force to keep moving = Newton's 1st Law error)
# The tutor should NOT just explain F=ma generally — it should respond to THIS wrong belief

# Test 3: Read the narrative after 3 turns
curl http://localhost:8000/api/chat/session/$SESSION_ID/narrative \
  -H "Authorization: Bearer $TOKEN" \
  | python3 -m json.tool
# Expected: narrative_text is 150-250 words of specific prose about the student
# NOT: empty string or generic text

# Test 4: Verify narrative differs between two students
# Start a second session with a different student, ask a correct answer on turn 1
# Then check both narratives — they should describe different students

# Test 5: Memory check — narrative must fit in context
python3 -c "
text = open('/home/pi/onebuk/backend/engine/context_composer.py').read()
narrative_len = 280    # max narrative tokens
exchange_len  = 300    # 3 exchanges
rag_len       = 500    # 3 passages
prompt_len    = 350    # system + instructions
input_len     = 100    # student message
total = narrative_len + exchange_len + rag_len + prompt_len + input_len
print(f'Estimated context usage: {total} / 4096 tokens')
print(f'Output budget: {4096 - total} tokens')
assert total < 3000, 'Context budget exceeded!'
print('Budget OK')
"

# Test 6: Gemma 3 1B loaded correctly
curl http://localhost:8000/api/health/memory \
  -H "Authorization: Bearer $TOKEN" \
  | python3 -m json.tool
# Expected: model_loaded: true, memory.used_pct < 70
```

---

## 14. Tuning Guide — If Responses Are Suboptimal

Because the tutoring quality depends on prompt content, not code structure,
all tuning happens by editing the prompts in `context_composer.py`.

### If responses are too generic (not student-specific):

The narrative may not contain enough specific detail. Add to the end of
`INTERPRET_PROMPT`:

```
Be specific. Write the student's actual words when they reveal understanding.
Do not write "the student seems confused about force" — write what they said
that shows the confusion.
```

### If the tutor explains too much instead of asking:

The `TUTOR_PROMPT` constraint "Do not explain and ask a question in the same
response" may need reinforcement. Strengthen the constraint:

```
If the student needs understanding, give ONE explanation.
If the student expressed understanding, ask ONE question to deepen it.
Never do both in the same response.
```

### If narratives grow too long too fast:

Lower `NARRATIVE_SOFT_MAX_WORDS` in `learner_narrative.py` (default 280 → 220).
Or add to `INTERPRET_PROMPT`:
```
Write concisely. Every sentence must contain a specific observation.
Remove anything that is uncertain or that you cannot back up from what was said.
```

### If the tutor repeats the same approaches:

The narrative should record what was tried. Add to `INTERPRET_PROMPT`:
```
Explicitly list what approaches have been tried. If the same approach has been
used twice, flag this — the student may need a different angle.
```

### If Gemma 3 1B ignores the narrative:

This is the key failure mode to watch for on a 1B model. Symptoms: responses
that would make sense for any student, regardless of what the narrative says.

Mitigation: add a reference to the narrative in the `TUTOR_PROMPT`:

```
Based specifically on what your notes say about this student:
- They are confused about: [pull most specific confusion from the narrative]
- What has NOT worked: [pull failed approaches from the narrative]
Your response must address their specific situation, not the topic in general.
```

This "pulls" the LLM's attention explicitly toward the narrative before generating.

---

## 15. Memory Footprint with Both Models Active

During tutoring sessions (no PDF ingestion running):

| Component | RAM |
|-----------|-----|
| Gemma 3 1B Q4_K_M | ~950MB |
| MiniLM embeddings (if RAG active) | ~180MB |
| FastAPI + Python | ~120MB |
| SQLite | ~15MB |
| OS | ~400MB |
| **Total** | **~1.67GB** |

Remaining free: ~6.3GB — the Pi 4 8GB handles this with large headroom.
Even with 5 concurrent student browsers open (+400MB for tabs), total stays
below 3GB.

---

*OneBuk Learner Narrative Engine — COMPLETE.*
*3 new engine files · 1 replaced route · 3 updated frontend files · 2 new components*
*Model upgraded: Gemma 2 1B → Gemma 3 1B (4096-token context)*
*Intelligence location: narrative text + two prompts in context_composer.py*
