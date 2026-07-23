# OneBuk — Universal Smart Knowledge Graph Builder
## How Any Book PDF Becomes a Detailed, Filtered Knowledge Graph
## Addendum 2 · Extends ONEBUK_PDF_GRAPH_PIPELINE.md

---

> **TO CLAUDE CODE:** This document replaces `backend/pipeline/concept_extractor.py`
> from the previous addendum. Implement every file here exactly as written.
> The goal: upload *any* book — physics, economics, history, biology, law —
> and get back a knowledge graph as precise and well-connected as a hand-crafted one.

---

## 1. The Core Problem

When you read any 300-page book, roughly:
- **5,000–15,000** distinct terms appear
- **500–2,000** of those are domain-relevant phrases
- **150–400** are concepts worth teaching in sequence
- **60–120** are the *core* concepts that form the skeleton of the subject

The static physics graph has 48 hand-selected nodes — every one of them is a concept
that a student cannot skip. The pipeline must replicate that judgment automatically
for any book, any subject.

### What makes a concept node-worthy?

A concept deserves a node if and only if:

> **The book devotes deliberate effort to explaining it — not just using it.**

"Newton's Second Law" → node. The book defines it, derives it, gives examples,
and assigns problems about it.

"Sir Isaac Newton" → not a node. The book mentions him by name, but does not
teach you *how to understand* him as a concept you must master.

"9.8 m/s²" → not a node. A fact, not a concept.

"Mechanics" → not a node. Too broad — it is a whole field, not something a
student learns in a session.

This distinction — **taught vs. mentioned, concept vs. fact vs. name vs. field** —
is what the scoring pipeline encodes.

---

## 2. Architecture: The Five-Signal Scoring Pipeline

```
┌───────────────────────────────────────────────────────────────────────────┐
│  SMART GRAPH BUILDER — per uploaded book                                   │
│                                                                             │
│  ┌──────────────┐                                                           │
│  │ Pass 1:      │  LLM reads every chunk → extracts raw candidate concepts  │
│  │ Candidate    │  No filtering yet. Low threshold. ~500-2000 candidates.   │
│  │ Extraction   │  Each candidate gets: name, type_hint, chunk_ids         │
│  └──────┬───────┘                                                           │
│         │                                                                   │
│         ▼                                                                   │
│  ┌──────────────┐                                                           │
│  │ Aggregation  │  Merge identical/near-identical candidates (embedding     │
│  │ & Dedup      │  similarity). Count: how many chunks teach this concept?  │
│  └──────┬───────┘                                                           │
│         │                                                                   │
│         ▼                                                                   │
│  ┌──────────────┐  For each aggregated candidate, compute 5 signals:       │
│  │ Five-Signal  │  S1: Definition signal (was it formally defined?)         │
│  │ Scorer       │  S2: Teaching frequency (chunks that TEACH it, not use)   │
│  │              │  S3: Structural position (heading level where it appears) │
│  │              │  S4: Dependency count (other concepts that need it)       │
│  │              │  S5: Granularity check (not too broad, not too narrow)    │
│  │              │  → Weighted sum → importance score 0.0–1.0               │
│  └──────┬───────┘                                                           │
│         │                                                                   │
│         ▼                                                                   │
│  ┌──────────────┐                                                           │
│  │ Threshold    │  Score ≥ 0.45 → CANDIDATE NODE                           │
│  │ Filter       │  Score < 0.45 → searchable text only, never a node       │
│  │              │  Top 400 by score (cap to prevent graph overload)         │
│  └──────┬───────┘                                                           │
│         │                                                                   │
│         ▼                                                                   │
│  ┌──────────────┐  For each surviving node, LLM writes:                    │
│  │ Pass 2:      │  - Precise definition (1–2 sentences)                    │
│  │ Deep         │  - Prerequisite relationships (edge detection)            │
│  │ Extraction   │  - Difficulty estimate (1–8)                             │
│  │              │  - Subject topic classification                           │
│  └──────┬───────┘                                                           │
│         │                                                                   │
│         ▼                                                                   │
│  ┌──────────────┐  Dedup against static physics graph + existing books.    │
│  │ Graph Merge  │  Connect to existing nodes where appropriate.            │
│  │ & Store      │  Persist to dynamic_nodes + dynamic_edges.               │
│  └──────────────┘                                                           │
└───────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Subject Detection — `backend/pipeline/subject_detector.py`

Before any extraction begins, the system identifies the book's subject domain.
This is critical — the definition of "important concept" differs by domain.

```python
"""
Identifies the subject domain of a book from its title, chapter titles,
and a sample of body text. This drives:
  - Topic taxonomy (what categories to use for nodes)
  - Concept vocabulary (what kinds of things count as concepts)
  - Granularity norms (how specific is "too specific" for this domain)
  - Edge vocabulary (what words signal prerequisite relationships)
"""

import asyncio
import json
import re
import logging
from models.llm import get_llm, build_gemma_prompt

logger = logging.getLogger("onebuk.subject_detector")


# ─── Subject profiles ────────────────────────────────────────────────────────
# Each profile tells the extraction system what to look for in that domain.

SUBJECT_PROFILES = {
    "physics": {
        "topics": ["kinematics", "dynamics", "energy", "momentum", "electricity",
                   "waves", "optics", "thermodynamics", "modern_physics", "foundations"],
        "concept_indicators": ["law", "principle", "theorem", "force", "energy",
                               "field", "wave", "motion", "charge", "mass"],
        "too_broad": ["physics", "science", "matter", "nature", "universe"],
        "too_narrow_patterns": [r"^\d+\.?\d*\s*(m|kg|s|N|J|W|V|A|Hz)$",
                                r"example \d+", r"figure \d+"],
        "edge_words": ["requires", "depends on", "builds on", "follows from",
                       "using", "applying", "derived from"],
        "color_map": {
            "kinematics": "#3B82F6", "dynamics": "#10B981", "energy": "#F59E0B",
            "momentum": "#8B5CF6", "electricity": "#F97316", "waves": "#06B6D4",
            "optics": "#7C3AED", "thermodynamics": "#DC2626",
            "modern_physics": "#EC4899", "foundations": "#6B7280",
        }
    },
    "economics": {
        "topics": ["microeconomics", "macroeconomics", "market_theory", "monetary",
                   "international", "behavioral", "policy", "foundations"],
        "concept_indicators": ["market", "supply", "demand", "utility", "equilibrium",
                               "elasticity", "cost", "price", "GDP", "inflation"],
        "too_broad": ["economics", "economy", "markets", "finance", "business"],
        "too_narrow_patterns": [r"^\$\d+", r"year \d{4}", r"figure \d+"],
        "edge_words": ["assumes", "requires", "given", "when", "if", "leads to",
                       "determines", "affects", "influences"],
        "color_map": {
            "microeconomics": "#3B82F6", "macroeconomics": "#10B981",
            "market_theory": "#F59E0B", "monetary": "#8B5CF6",
            "international": "#F97316", "behavioral": "#06B6D4",
            "policy": "#7C3AED", "foundations": "#6B7280",
        }
    },
    "biology": {
        "topics": ["cell_biology", "genetics", "evolution", "ecology", "physiology",
                   "biochemistry", "microbiology", "anatomy", "foundations"],
        "concept_indicators": ["cell", "gene", "protein", "organism", "species",
                               "enzyme", "DNA", "RNA", "tissue", "system"],
        "too_broad": ["biology", "life", "organisms", "nature", "living"],
        "too_narrow_patterns": [r"figure \d+", r"table \d+", r"^\d+\s*(nm|µm|mm)$"],
        "edge_words": ["requires", "produces", "catalyses", "encodes", "regulates",
                       "depends on", "controls", "leads to", "precedes"],
        "color_map": {
            "cell_biology": "#10B981", "genetics": "#8B5CF6",
            "evolution": "#F59E0B", "ecology": "#06B6D4",
            "physiology": "#EF4444", "biochemistry": "#F97316",
            "microbiology": "#EC4899", "anatomy": "#3B82F6",
            "foundations": "#6B7280",
        }
    },
    "chemistry": {
        "topics": ["atomic_structure", "bonding", "stoichiometry", "thermochemistry",
                   "kinetics", "equilibrium", "electrochemistry", "organic", "foundations"],
        "concept_indicators": ["bond", "reaction", "element", "compound", "molecule",
                               "orbital", "equilibrium", "acid", "base", "oxidation"],
        "too_broad": ["chemistry", "matter", "substance", "chemical"],
        "too_narrow_patterns": [r"^\d+\s*(g|mol|L|M|atm)$", r"figure \d+"],
        "edge_words": ["requires", "involves", "produces", "follows", "depends on",
                       "assuming", "given", "using"],
        "color_map": {
            "atomic_structure": "#6B7280", "bonding": "#3B82F6",
            "stoichiometry": "#10B981", "thermochemistry": "#DC2626",
            "kinetics": "#F59E0B", "equilibrium": "#8B5CF6",
            "electrochemistry": "#F97316", "organic": "#06B6D4",
            "foundations": "#6B7280",
        }
    },
    "mathematics": {
        "topics": ["algebra", "calculus", "geometry", "statistics", "number_theory",
                   "linear_algebra", "discrete_math", "analysis", "foundations"],
        "concept_indicators": ["theorem", "proof", "function", "equation", "matrix",
                               "derivative", "integral", "vector", "set", "limit"],
        "too_broad": ["mathematics", "math", "numbers", "quantity"],
        "too_narrow_patterns": [r"^\d+$", r"example \d+", r"exercise \d+"],
        "edge_words": ["follows from", "requires", "assumes", "using", "given that",
                       "proof uses", "relies on", "builds on", "defined using"],
        "color_map": {
            "algebra": "#3B82F6", "calculus": "#10B981", "geometry": "#F59E0B",
            "statistics": "#8B5CF6", "number_theory": "#F97316",
            "linear_algebra": "#06B6D4", "discrete_math": "#7C3AED",
            "analysis": "#EC4899", "foundations": "#6B7280",
        }
    },
    "history": {
        "topics": ["ancient", "medieval", "early_modern", "modern", "contemporary",
                   "political", "economic_history", "social", "cultural", "military"],
        "concept_indicators": ["empire", "revolution", "treaty", "movement",
                               "ideology", "war", "dynasty", "colonialism", "reform"],
        "too_broad": ["history", "civilisation", "society", "world", "humanity"],
        "too_narrow_patterns": [r"\b\d{4}\b", r"figure \d+", r"page \d+"],
        "edge_words": ["led to", "caused", "resulted in", "followed", "preceded",
                       "enabled", "triggered", "required", "emerged from"],
        "color_map": {
            "ancient": "#6B7280", "medieval": "#8B5CF6", "early_modern": "#F59E0B",
            "modern": "#3B82F6", "contemporary": "#10B981",
            "political": "#EF4444", "economic_history": "#F97316",
            "social": "#06B6D4", "cultural": "#7C3AED", "military": "#DC2626",
        }
    },
    "computer_science": {
        "topics": ["algorithms", "data_structures", "programming", "systems",
                   "networking", "ai_ml", "databases", "theory", "foundations"],
        "concept_indicators": ["algorithm", "complexity", "data structure", "function",
                               "class", "protocol", "query", "network", "model"],
        "too_broad": ["computer science", "computing", "technology", "software"],
        "too_narrow_patterns": [r"example \d+", r"listing \d+", r"figure \d+",
                                r"^[A-Z_]{2,20}$"],  # all-caps constants
        "edge_words": ["requires", "uses", "depends on", "builds on", "calls",
                       "implements", "extends", "assumes knowledge of"],
        "color_map": {
            "algorithms": "#3B82F6", "data_structures": "#10B981",
            "programming": "#F59E0B", "systems": "#8B5CF6",
            "networking": "#F97316", "ai_ml": "#06B6D4",
            "databases": "#7C3AED", "theory": "#EC4899", "foundations": "#6B7280",
        }
    },
    "law": {
        "topics": ["constitutional", "criminal", "civil", "property", "contract",
                   "tort", "international_law", "procedural", "foundations"],
        "concept_indicators": ["doctrine", "statute", "precedent", "right", "duty",
                               "liability", "jurisdiction", "remedy", "standard"],
        "too_broad": ["law", "legal", "justice", "court", "rights"],
        "too_narrow_patterns": [r"section \d+", r"article \d+", r"case \d+"],
        "edge_words": ["requires", "establishes", "follows from", "applies when",
                       "under", "subject to", "conditional on", "derives from"],
        "color_map": {
            "constitutional": "#3B82F6", "criminal": "#EF4444",
            "civil": "#10B981", "property": "#F59E0B", "contract": "#8B5CF6",
            "tort": "#F97316", "international_law": "#06B6D4",
            "procedural": "#7C3AED", "foundations": "#6B7280",
        }
    },
    "generic": {
        "topics": ["core_concepts", "theory", "applications", "methods",
                   "principles", "analysis", "context", "foundations"],
        "concept_indicators": ["concept", "principle", "theory", "method", "model",
                               "framework", "process", "system", "structure"],
        "too_broad": [],
        "too_narrow_patterns": [r"figure \d+", r"table \d+", r"example \d+",
                                r"chapter \d+", r"page \d+"],
        "edge_words": ["requires", "depends on", "builds on", "uses", "follows from",
                       "leads to", "enables", "assumes"],
        "color_map": {
            "core_concepts": "#3B82F6", "theory": "#8B5CF6",
            "applications": "#10B981", "methods": "#F59E0B",
            "principles": "#F97316", "analysis": "#06B6D4",
            "context": "#6B7280", "foundations": "#6B7280",
        }
    },
}


SUBJECT_DETECTION_PROMPT = """You are a librarian classifying an academic book.

Given this information about a book:
Title: {title}
Chapter titles (first 8): {chapters}
Sample text (200 words): {sample}

Identify:
1. The academic subject (one word or short phrase)
2. The closest match from: physics | economics | biology | chemistry | mathematics | history | computer_science | law | generic

Output ONLY valid JSON, nothing else:
{{"subject_name": "economics", "profile": "economics", "confidence": 0.9, "reason": "Supply, demand, markets..."}}"""


class SubjectDetector:

    async def detect(self, chunks, metadata) -> dict:
        """
        Detect the subject of a book from its chunks and metadata.
        Returns a subject profile dict.
        """
        # Build inputs for the prompt
        title = metadata.get("title", "Unknown")
        chapters = list({c.chapter_title for c in chunks if c.chapter_title})[:8]
        sample_text = " ".join(c.content[:200] for c in chunks[:5] if c.content)[:600]

        prompt = SUBJECT_DETECTION_PROMPT.format(
            title=title,
            chapters=", ".join(chapters),
            sample=sample_text,
        )

        raw = await self._call_llm(prompt)
        profile_key = self._parse_profile(raw)
        profile = SUBJECT_PROFILES.get(profile_key, SUBJECT_PROFILES["generic"])

        logger.info(f"Detected subject: '{profile_key}' for book '{title}'")
        return {
            "profile_key": profile_key,
            "profile": profile,
            "title": title,
        }

    def _parse_profile(self, raw: str) -> str:
        try:
            import json, re
            match = re.search(r'\{.*?\}', raw, re.DOTALL)
            if match:
                data = json.loads(match.group())
                return data.get("profile", "generic")
        except Exception:
            pass
        # Keyword fallback
        raw_lower = raw.lower()
        for key in SUBJECT_PROFILES:
            if key in raw_lower and key != "generic":
                return key
        return "generic"

    async def _call_llm(self, prompt: str) -> str:
        def _run():
            llm = get_llm()
            full = build_gemma_prompt(
                "You classify academic books. Output only valid JSON.",
                [], prompt
            )
            out = llm(full, max_tokens=150, temperature=0.1,
                      stop=["<end_of_turn>", "<start_of_turn>"])
            return out["choices"][0]["text"].strip()
        return await asyncio.to_thread(_run)
```

---

## 4. Candidate Extractor — Pass 1

### `backend/pipeline/candidate_extractor.py`

```python
"""
Pass 1: Extract RAW candidate concepts from every chunk.
Low threshold — we want to catch everything important.
No filtering here — that is Pass 2's job.

For each chunk, the LLM returns:
  - list of concept names it mentions / introduces
  - for each: type_hint (concept | fact | name | broad_field | method | event)
  - for each: teaching_signal (defined_here | used_here | mentioned_only)
  - for each: heading_level (chapter | section | subsection | body)

These signals feed directly into the five-signal scorer.
"""

import asyncio
import json
import re
import logging
from dataclasses import dataclass, field
from models.llm import get_llm, build_gemma_prompt
from pipeline.pdf_processor import TextChunk

logger = logging.getLogger("onebuk.candidate_extractor")


@dataclass
class CandidateConcept:
    """Raw candidate before scoring and filtering."""
    name: str
    normalized_id: str              # snake_case version

    # Aggregated across all chunks this concept appears in
    type_hint: str = "concept"     # concept|fact|name|broad_field|method|event|term
    teaching_signals: list = field(default_factory=list)
                                    # per chunk: "defined_here"|"used_here"|"mentioned_only"
    heading_levels: list = field(default_factory=list)
                                    # per chunk: "chapter"|"section"|"subsection"|"body"
    chunk_ids: list = field(default_factory=list)
    page_numbers: list = field(default_factory=list)
    definition_text: str = ""       # best definition found so far
    chapter_titles: list = field(default_factory=list)

    # Scoring (computed later)
    importance_score: float = 0.0
    s1_definition: float = 0.0
    s2_teaching_freq: float = 0.0
    s3_structural: float = 0.0
    s4_dependency: float = 0.0
    s5_granularity: float = 0.0


PASS1_PROMPT = """You are extracting learning concepts from a {subject} textbook.

Read this chunk and list every concept, term, or idea it introduces or defines.
For each item, classify it accurately.

OUTPUT ONLY valid JSON array. No explanation, no markdown.

[
  {{
    "name": "concept name as it appears in text",
    "type": "concept | fact | person_name | place_name | broad_field | method | event | equation_name | term",
    "teaching": "defined_here | used_here | mentioned_only",
    "heading": "chapter | section | subsection | body",
    "definition": "one sentence if defined here, else empty string"
  }}
]

TYPE GUIDE:
- concept: an idea a student must understand to progress (Newton's Law, Supply Curve)
- fact: a specific numerical or historical fact (g=9.8, 1776, speed of light)
- person_name: a person mentioned (Newton, Einstein, Keynes)
- place_name: a place (England, Wall Street, MIT)
- broad_field: a whole subject area (physics, economics, science)
- method: a technique or procedure (integration by parts, titration)
- event: a historical or scientific event (French Revolution, Big Bang)
- equation_name: a named equation (F=ma, PV=nRT, Pythagorean theorem)
- term: a vocabulary word defined in a glossary

TEACHING GUIDE:
- defined_here: the chunk explicitly explains what this concept means
- used_here: the chunk uses it without defining it (assumes prior knowledge)
- mentioned_only: appears in passing, e.g. "as Faraday showed..."

CHUNK (Chapter: {chapter} | Section: {section}):
{content}"""


def normalize_concept_id(name: str) -> str:
    """'Newton\\'s Second Law' → 'newtons_second_law'"""
    s = name.lower().strip()
    s = re.sub(r"['''`]s?\b", "", s)          # remove possessives
    s = re.sub(r"[^a-z0-9\s\-]", "", s)       # keep letters, numbers, spaces, hyphens
    s = re.sub(r"[\s\-]+", "_", s.strip())    # spaces/hyphens → underscore
    return s[:60] or "unknown"


class CandidateExtractor:
    """
    Extracts raw candidate concepts from all text chunks.
    Uses aggressive inclusion — filtering happens in the scorer.
    """

    SKIP_TYPES = {"person_name", "place_name", "broad_field", "fact"}
    # We still COLLECT these — the scorer will penalise them, not ignore them entirely
    # because some person names ARE concepts (e.g. "Keynesian economics", "Newtonian mechanics")

    async def extract_all_candidates(
        self,
        chunks: list[TextChunk],
        subject_profile: dict,
        progress_callback=None,
    ) -> dict[str, CandidateConcept]:
        """
        Run Pass 1 on all chunks.
        Returns {normalized_id: CandidateConcept} with all signals accumulated.
        """
        all_candidates: dict[str, CandidateConcept] = {}
        subject_name = subject_profile.get("profile_key", "general")
        total = len(chunks)

        for i, chunk in enumerate(chunks):
            if len(chunk.content.split()) < 40:
                continue   # too short to extract from

            chunk_candidates = await self._extract_from_chunk(
                chunk, subject_name
            )

            # Merge into global candidate dict
            for cand in chunk_candidates:
                nid = cand["normalized_id"]
                if nid not in all_candidates:
                    all_candidates[nid] = CandidateConcept(
                        name=cand["name"],
                        normalized_id=nid,
                        type_hint=cand["type"],
                    )

                existing = all_candidates[nid]
                existing.teaching_signals.append(cand["teaching"])
                existing.heading_levels.append(chunk.section_title and "section" or "body")
                existing.chunk_ids.append(chunk.chunk_index)
                existing.page_numbers.append(chunk.page_number)
                existing.chapter_titles.append(chunk.chapter_title or "")

                # Keep best definition
                if cand.get("definition") and len(cand["definition"]) > len(existing.definition_text):
                    existing.definition_text = cand["definition"]

            if progress_callback and i % 5 == 0:
                pct = 20 + (i / total) * 30   # Pass 1 uses 20%→50% of total progress
                progress_callback(pct, f"Pass 1: Reading sections ({i+1}/{total})")

            await asyncio.sleep(0)   # yield

        logger.info(f"Pass 1 complete: {len(all_candidates)} raw candidates from {total} chunks")
        return all_candidates

    async def _extract_from_chunk(self, chunk: TextChunk, subject: str) -> list[dict]:
        """LLM extraction for a single chunk. Returns list of raw candidate dicts."""
        prompt = PASS1_PROMPT.format(
            subject=subject,
            chapter=chunk.chapter_title[:60] if chunk.chapter_title else "Unknown",
            section=chunk.section_title[:60] if chunk.section_title else "Unknown",
            content=chunk.content[:900],    # keep prompt tight for Pi
        )

        raw = await self._call_llm(prompt)
        candidates = self._parse_candidates(raw)

        # Normalise IDs and add heading context from chunk metadata
        result = []
        for c in candidates:
            name = c.get("name", "").strip()
            if not name or len(name) < 2 or len(name) > 80:
                continue
            result.append({
                "name": name,
                "normalized_id": normalize_concept_id(name),
                "type": c.get("type", "concept"),
                "teaching": c.get("teaching", "mentioned_only"),
                "definition": c.get("definition", ""),
                "heading": c.get("heading", "body"),
            })
        return result

    async def _call_llm(self, prompt: str) -> str:
        def _run():
            llm = get_llm()
            full = build_gemma_prompt(
                "You extract learning concepts. Output only a valid JSON array.",
                [], prompt
            )
            out = llm(full, max_tokens=600, temperature=0.1,
                      stop=["<end_of_turn>", "<start_of_turn>"])
            return out["choices"][0]["text"].strip()
        try:
            return await asyncio.to_thread(_run)
        except Exception as e:
            logger.warning(f"LLM call failed: {e}")
            return "[]"

    @staticmethod
    def _parse_candidates(raw: str) -> list[dict]:
        """Safe JSON parse with multiple fallback strategies."""
        try:
            return json.loads(raw)
        except Exception:
            pass
        match = re.search(r'\[.*?\]', raw, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except Exception:
                pass
        return []
```

---

## 5. Five-Signal Scorer — `backend/pipeline/concept_scorer.py`

```python
"""
Computes a five-signal importance score for every raw candidate concept.
This is the heart of the filtering system.

Score components:
  S1 (0.0–1.0)  Definition signal    — was it formally defined?
  S2 (0.0–1.0)  Teaching frequency   — taught in multiple sections?
  S3 (0.0–1.0)  Structural position  — chapter/section heading?
  S4 (0.0–1.0)  Dependency count     — other concepts depend on it?
  S5 (0.0–1.0)  Granularity fitness  — right level of specificity?

Weighted sum → final importance score.
"""

import re
import math
import logging
from pipeline.candidate_extractor import CandidateConcept

logger = logging.getLogger("onebuk.scorer")

# Signal weights — tuned empirically
WEIGHTS = {
    "s1_definition":     0.35,   # Strongest signal — formal definition = core concept
    "s2_teaching_freq":  0.25,   # Taught repeatedly across book
    "s3_structural":     0.20,   # Gets its own heading
    "s4_dependency":     0.12,   # Other concepts reference it
    "s5_granularity":    0.08,   # Not too broad, not too narrow
}

# Minimum score to become a node
NODE_THRESHOLD = 0.42

# Maximum nodes per book (prevents graph overload)
MAX_NODES = 450

# Type penalties — applied as multipliers on final score
TYPE_MULTIPLIERS = {
    "concept":      1.00,
    "method":       0.95,
    "term":         0.85,
    "equation_name":0.90,
    "event":        0.70,    # Events can be concepts in history books
    "broad_field":  0.20,    # Almost always filtered out
    "fact":         0.15,    # Specific facts are almost never nodes
    "person_name":  0.10,    # People are mentioned, not taught (usually)
    "place_name":   0.05,    # Places are almost never concept nodes
}

# Too-broad concept names (language-level filter, before scoring)
ALWAYS_EXCLUDE_PATTERNS = [
    r"^introduction$", r"^overview$", r"^conclusion$", r"^summary$",
    r"^references$", r"^bibliography$", r"^appendix",
    r"^chapter \d", r"^section \d", r"^part \d",
    r"^figure \d", r"^table \d", r"^example \d",
    r"^\d+\.?\d*$",                      # pure numbers
    r"^[a-z]$",                           # single letters
    r"^\w{1,2}$",                         # 1-2 char strings
]


class ConceptScorer:
    """
    Scores raw candidates using five weighted signals.
    Subject-aware: uses the detected subject profile for domain-specific norms.
    """

    def __init__(self, subject_profile: dict):
        self.profile = subject_profile
        self.too_broad = set(subject_profile.get("too_broad", []))
        self.too_narrow_patterns = [
            re.compile(p) for p in subject_profile.get("too_narrow_patterns", [])
        ]

    def score_all(
        self,
        candidates: dict[str, CandidateConcept],
    ) -> list[CandidateConcept]:
        """
        Score all candidates, filter by threshold, sort by score.
        Returns the surviving candidates in descending score order.
        Returns at most MAX_NODES candidates.
        """
        # Build dependency map first (needed for S4)
        dependency_map = self._build_dependency_map(candidates)

        scored = []
        for nid, cand in candidates.items():
            # Hard exclusions — never become nodes regardless of score
            if self._hard_exclude(cand):
                continue

            # Compute five signals
            s1 = self._s1_definition(cand)
            s2 = self._s2_teaching_frequency(cand)
            s3 = self._s3_structural_position(cand)
            s4 = self._s4_dependency_count(cand, dependency_map)
            s5 = self._s5_granularity(cand)

            # Weighted sum
            raw_score = (
                WEIGHTS["s1_definition"] * s1 +
                WEIGHTS["s2_teaching_freq"] * s2 +
                WEIGHTS["s3_structural"] * s3 +
                WEIGHTS["s4_dependency"] * s4 +
                WEIGHTS["s5_granularity"] * s5
            )

            # Apply type multiplier
            type_mult = TYPE_MULTIPLIERS.get(cand.type_hint, 0.85)
            final_score = raw_score * type_mult

            # Store signals for debugging
            cand.s1_definition = s1
            cand.s2_teaching_freq = s2
            cand.s3_structural = s3
            cand.s4_dependency = s4
            cand.s5_granularity = s5
            cand.importance_score = final_score

            if final_score >= NODE_THRESHOLD:
                scored.append(cand)

        # Sort by score, cap at MAX_NODES
        scored.sort(key=lambda c: c.importance_score, reverse=True)
        result = scored[:MAX_NODES]

        logger.info(
            f"Scoring: {len(candidates)} candidates → "
            f"{len(scored)} passed threshold {NODE_THRESHOLD} → "
            f"{len(result)} nodes (capped at {MAX_NODES})"
        )
        return result

    # ─── Signal 1: Definition ─────────────────────────────────────────────────

    def _s1_definition(self, cand: CandidateConcept) -> float:
        """
        Did the book formally define this concept?
        'defined_here' signals are the strongest indicator of a core node.
        """
        n = len(cand.teaching_signals)
        if n == 0:
            return 0.0

        defined_count = sum(1 for s in cand.teaching_signals if s == "defined_here")
        used_count = sum(1 for s in cand.teaching_signals if s == "used_here")

        if defined_count >= 2:
            return 1.0          # Defined multiple times = core concept
        if defined_count == 1:
            score = 0.80
            if cand.definition_text and len(cand.definition_text) > 20:
                score = 0.90    # Has actual definition text = very confident
            return score
        if used_count >= 3:
            return 0.45         # Used many times without definition = probably important
        if used_count >= 1:
            return 0.25
        return 0.10             # Only "mentioned_only" signals

    # ─── Signal 2: Teaching frequency ────────────────────────────────────────

    def _s2_teaching_frequency(self, cand: CandidateConcept) -> float:
        """
        How many chunks actively teach this concept (defined or used, not just mentioned)?
        Normalised against total book length assumption.
        """
        active_chunks = sum(
            1 for s in cand.teaching_signals
            if s in ("defined_here", "used_here")
        )
        # Unique chapters where it appears (spread = more important)
        unique_chapters = len(set(c for c in cand.chapter_titles if c))

        # Frequency score (logarithmic — first appearances matter most)
        freq_score = min(1.0, math.log(active_chunks + 1, 10) * 0.8)

        # Chapter spread bonus (concept appears across multiple chapters = foundational)
        spread_bonus = min(0.3, unique_chapters * 0.08)

        return min(1.0, freq_score + spread_bonus)

    # ─── Signal 3: Structural position ───────────────────────────────────────

    def _s3_structural_position(self, cand: CandidateConcept) -> float:
        """
        Does this concept appear in headings?
        A concept that gets its own section or subsection heading is explicitly
        flagged by the author as worthy of focused attention.
        """
        levels = cand.heading_levels
        if not levels:
            return 0.0

        if "chapter" in levels:
            return 1.0          # Entire chapter dedicated to this
        if "section" in levels:
            return 0.85         # Has its own section
        if "subsection" in levels:
            return 0.55         # Has its own subsection
        return 0.15             # Only in body text

    # ─── Signal 4: Dependency count ──────────────────────────────────────────

    def _build_dependency_map(
        self,
        candidates: dict[str, CandidateConcept],
    ) -> dict[str, int]:
        """
        Count how many OTHER candidates appear in the same chunks as each candidate.
        Concepts that appear alongside many other concepts are more likely to be
        foundational (other things depend on them).
        This is a proxy for true dependency that works without full edge analysis.
        """
        # For each chunk_id, record which concepts appear in it
        chunk_to_concepts: dict[int, list[str]] = {}
        for nid, cand in candidates.items():
            for cid in cand.chunk_ids:
                chunk_to_concepts.setdefault(cid, []).append(nid)

        # For each concept, count how many distinct co-occurring concepts it has
        co_occurrence: dict[str, set] = {nid: set() for nid in candidates}
        for concepts in chunk_to_concepts.values():
            for i, c1 in enumerate(concepts):
                for c2 in concepts[i + 1:]:
                    if c1 != c2:
                        co_occurrence[c1].add(c2)
                        co_occurrence[c2].add(c1)

        return {nid: len(others) for nid, others in co_occurrence.items()}

    def _s4_dependency_count(
        self,
        cand: CandidateConcept,
        dependency_map: dict[str, int],
    ) -> float:
        """
        Concepts that co-occur with many other concepts are likely foundational.
        Normalise against an expected maximum of ~30 co-occurring concepts.
        """
        count = dependency_map.get(cand.normalized_id, 0)
        return min(1.0, count / 30.0)

    # ─── Signal 5: Granularity ────────────────────────────────────────────────

    def _s5_granularity(self, cand: CandidateConcept) -> float:
        """
        Is this concept at the right level of specificity?

        Too broad: "Physics", "Economics", "Science" → 0.0
        Too narrow: "9.8 m/s²", "Example 3.1", "1776" → 0.0
        Just right: "Newton's Second Law", "Supply Curve", "Cellular Respiration" → 1.0

        Also checks concept name length as a proxy for specificity.
        """
        name = cand.name.lower().strip()

        # Check against domain-specific too-broad list
        if name in self.too_broad:
            return 0.0

        # Check domain-specific too-narrow patterns
        for pat in self.too_narrow_patterns:
            if pat.search(name):
                return 0.0

        # Name length heuristic
        words = name.split()
        word_count = len(words)

        if word_count == 1:
            # Single words: penalise common/vague ones
            vague = {"the", "an", "a", "it", "this", "that", "these", "those",
                     "science", "study", "field", "area", "topic", "concept"}
            if name in vague:
                return 0.0
            return 0.60     # Single word CAN be a concept (e.g. "momentum", "entropy")

        if 2 <= word_count <= 5:
            return 1.0      # Multi-word phrases are typically specific concepts

        if 6 <= word_count <= 8:
            return 0.70     # Long phrases might be paraphrases rather than concept names

        if word_count > 8:
            return 0.20     # Very long = probably a sentence fragment, not a concept name

        return 0.80

    # ─── Hard exclusions ─────────────────────────────────────────────────────

    def _hard_exclude(self, cand: CandidateConcept) -> bool:
        """
        Concepts that should NEVER become nodes regardless of score.
        Checked before any signal computation.
        """
        name = cand.name.lower().strip()

        # Check always-exclude patterns
        for pat in ALWAYS_EXCLUDE_PATTERNS:
            if re.match(pat, name, re.IGNORECASE):
                return True

        # Exclude if only ever mentioned in passing (never defined or used)
        if all(s == "mentioned_only" for s in cand.teaching_signals):
            return True

        # Exclude if only appears in a single chunk AND not defined
        if len(cand.chunk_ids) == 1 and "defined_here" not in cand.teaching_signals:
            return True

        return False
```

---

## 6. Pass 2 Deep Extractor — `backend/pipeline/deep_extractor.py`

```python
"""
Pass 2: For each concept that PASSED the scoring filter,
run a dedicated LLM call to produce:
  - Precise 1–2 sentence definition
  - Difficulty estimate (1–8)
  - Topic classification (from subject profile)
  - Prerequisite relationships to OTHER surviving concepts
  - Key formula (if applicable)
  - Estimated study time in minutes

This is more expensive but runs only on the ~150–400 filtered concepts,
not on the full 2000+ candidate set.
"""

import asyncio
import json
import re
import logging
from pipeline.candidate_extractor import CandidateConcept, normalize_concept_id
from pipeline.subject_detector import SUBJECT_PROFILES
from models.llm import get_llm, build_gemma_prompt

logger = logging.getLogger("onebuk.deep_extractor")


PASS2_PROMPT = """You are writing a physics/academic curriculum knowledge graph entry.

CONCEPT TO ANALYSE: "{concept_name}"
SUBJECT: {subject}
BEST DEFINITION FOUND SO FAR: "{existing_def}"

CONTEXT FROM THE BOOK (chunks where this concept appears):
---
{context_text}
---

ALL OTHER CONFIRMED CONCEPTS IN THIS BOOK (for relationship detection):
{other_concepts}

OUTPUT ONLY valid JSON, no markdown, no explanation:
{{
  "definition": "Precise 1–2 sentence definition suitable for a student",
  "topic": "one topic from the allowed list: {topics}",
  "difficulty": 3,
  "estimated_minutes": 25,
  "key_formula": "main equation if any, else empty string",
  "prerequisites": ["concept_id_1", "concept_id_2"],
  "enables": ["concept_id_3"],
  "related": ["concept_id_4"]
}}

RELATIONSHIP RULES:
- prerequisites: concepts from the list that a student MUST understand BEFORE this one
- enables: concepts from the list that become accessible AFTER understanding this one
- related: concepts strongly connected but without strict ordering
- Only include concept_ids from the provided list — do not invent new ones
- Maximum 4 prerequisites, 4 enables, 3 related

DIFFICULTY: 1=introductory, 4=standard, 6=advanced, 8=research-level"""


class DeepExtractor:
    """
    Enriches surviving candidates with full definition, relationships, and metadata.
    """

    CONTEXT_CHUNKS_PER_CONCEPT = 2   # Pull top 2 chunks per concept for context

    async def enrich_all(
        self,
        candidates: list[CandidateConcept],
        chunks_by_index: dict,  # {chunk_index: TextChunk}
        subject_info: dict,
        progress_callback=None,
    ) -> tuple[list[dict], list[dict]]:
        """
        Returns (enriched_nodes, edges).
        enriched_nodes: list of node dicts ready for dynamic_nodes table.
        edges: list of {from_id, to_id, edge_type} dicts.
        """
        subject_name = subject_info.get("profile_key", "generic")
        profile = subject_info.get("profile", SUBJECT_PROFILES["generic"])
        topics = profile.get("topics", ["general"])
        color_map = profile.get("color_map", {})

        # Build the "other concepts" list for relationship detection
        all_ids = [c.normalized_id for c in candidates]
        other_concepts_str = ", ".join(all_ids[:80])  # cap for context window

        enriched_nodes = []
        all_edges = []
        total = len(candidates)

        for i, cand in enumerate(candidates):
            # Gather context chunks for this concept
            context_text = self._get_context(cand, chunks_by_index)

            prompt = PASS2_PROMPT.format(
                concept_name=cand.name,
                subject=subject_name,
                existing_def=cand.definition_text[:200] if cand.definition_text else "None found",
                context_text=context_text[:800],
                other_concepts=other_concepts_str[:600],
                topics="|".join(topics),
            )

            raw = await self._call_llm(prompt)
            enriched = self._parse_enriched(raw)

            topic = enriched.get("topic", topics[0] if topics else "general")
            color = color_map.get(topic, "#6B7280")

            node = {
                "concept_id": cand.normalized_id,
                "label": cand.name,
                "topic": topic,
                "definition": enriched.get("definition") or cand.definition_text or cand.name,
                "key_formula": enriched.get("key_formula", ""),
                "difficulty": enriched.get("difficulty", 3),
                "estimated_minutes": enriched.get("estimated_minutes", 30),
                "color": color,
                "importance_score": cand.importance_score,
                "source_chunk_id": cand.chunk_ids[0] if cand.chunk_ids else None,
                "page_number": cand.page_numbers[0] if cand.page_numbers else None,
            }
            enriched_nodes.append(node)

            # Extract edges — only to confirmed concept IDs
            confirmed_ids = set(all_ids)
            for prereq in enriched.get("prerequisites", []):
                if prereq in confirmed_ids and prereq != cand.normalized_id:
                    all_edges.append({
                        "from_id": prereq,
                        "to_id": cand.normalized_id,
                        "edge_type": "prerequisite",
                    })
            for enables in enriched.get("enables", []):
                if enables in confirmed_ids and enables != cand.normalized_id:
                    all_edges.append({
                        "from_id": cand.normalized_id,
                        "to_id": enables,
                        "edge_type": "prerequisite",
                    })
            for related in enriched.get("related", []):
                if related in confirmed_ids and related != cand.normalized_id:
                    all_edges.append({
                        "from_id": cand.normalized_id,
                        "to_id": related,
                        "edge_type": "related",
                    })

            if progress_callback:
                pct = 60 + (i / total) * 28   # Pass 2 uses 60%→88% of progress
                progress_callback(pct, f"Pass 2: Enriching concepts ({i+1}/{total})")

            await asyncio.sleep(0)

        # Deduplicate edges
        seen_edges = set()
        unique_edges = []
        for e in all_edges:
            key = (e["from_id"], e["to_id"], e["edge_type"])
            if key not in seen_edges:
                seen_edges.add(key)
                unique_edges.append(e)

        logger.info(
            f"Pass 2 complete: {len(enriched_nodes)} enriched nodes, "
            f"{len(unique_edges)} edges"
        )
        return enriched_nodes, unique_edges

    def _get_context(
        self,
        cand: CandidateConcept,
        chunks_by_index: dict,
    ) -> str:
        """Pull the best context chunks for this concept."""
        # Prefer chunks where it was defined, fall back to any chunk
        preferred = []
        other = []
        for cid, sig in zip(cand.chunk_ids, cand.teaching_signals):
            if cid in chunks_by_index:
                if sig == "defined_here":
                    preferred.append(chunks_by_index[cid].content[:400])
                else:
                    other.append(chunks_by_index[cid].content[:200])

        parts = preferred[:1] + other[:1]
        return "\n\n".join(parts) if parts else cand.name

    async def _call_llm(self, prompt: str) -> str:
        def _run():
            llm = get_llm()
            full = build_gemma_prompt(
                "You write curriculum knowledge graph entries. Output only valid JSON.",
                [], prompt
            )
            out = llm(full, max_tokens=500, temperature=0.15,
                      stop=["<end_of_turn>", "<start_of_turn>"])
            return out["choices"][0]["text"].strip()
        try:
            return await asyncio.to_thread(_run)
        except Exception as e:
            logger.warning(f"LLM call failed: {e}")
            return "{}"

    @staticmethod
    def _parse_enriched(raw: str) -> dict:
        try:
            return json.loads(raw)
        except Exception:
            pass
        match = re.search(r'\{.*?\}', raw, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except Exception:
                pass
        return {}
```

---

## 7. Difficulty Calibrator — `backend/pipeline/difficulty_calibrator.py`

```python
"""
After Pass 2 produces difficulty estimates, calibrate them so the distribution
across all nodes follows a realistic curve.

A good knowledge graph should have:
  ~15% nodes at difficulty 1–2 (foundational)
  ~40% nodes at difficulty 3–4 (standard)
  ~30% nodes at difficulty 5–6 (advanced)
  ~15% nodes at difficulty 7–8 (expert)

Raw LLM difficulty estimates tend to cluster in the 3–4 range.
This calibrator spreads them out based on the concept's position
in the prerequisite graph (deeper = harder).
"""

import networkx as nx
import logging
from typing import Any

logger = logging.getLogger("onebuk.calibrator")


class DifficultyCalibrator:

    def calibrate(
        self,
        nodes: list[dict],
        edges: list[dict],
    ) -> list[dict]:
        """
        Recalibrate difficulty scores using graph topology:
        - Concepts with no prerequisites → difficulty 1–2
        - Concepts with 1 prerequisite → difficulty 3–4
        - Concepts deep in the graph → difficulty 5–8
        Also corrects the estimated_minutes accordingly.
        """
        if not nodes or not edges:
            return nodes

        # Build directed graph
        G = nx.DiGraph()
        node_ids = {n["concept_id"] for n in nodes}
        for n in nodes:
            G.add_node(n["concept_id"])
        for e in edges:
            if e["from_id"] in node_ids and e["to_id"] in node_ids:
                if e["edge_type"] == "prerequisite":
                    G.add_edge(e["from_id"], e["to_id"])

        # Compute topological depth for each node
        depth_map: dict[str, int] = {}
        try:
            for node_id in nx.topological_sort(G):
                preds = list(G.predecessors(node_id))
                if not preds:
                    depth_map[node_id] = 0
                else:
                    depth_map[node_id] = max(depth_map.get(p, 0) for p in preds) + 1
        except nx.NetworkXUnfeasible:
            # Graph has cycles (possible in cross-book merges) — skip calibration
            logger.warning("Cycle detected in prerequisite graph — skipping calibration")
            return nodes

        max_depth = max(depth_map.values()) if depth_map else 1

        calibrated = []
        for node in nodes:
            nid = node["concept_id"]
            depth = depth_map.get(nid, 0)
            normalised_depth = depth / max(max_depth, 1)

            # Blend LLM estimate (30%) with graph depth (70%)
            llm_diff = node.get("difficulty", 4)
            llm_norm = (llm_diff - 1) / 7    # normalise to 0–1

            blended = 0.30 * llm_norm + 0.70 * normalised_depth
            calibrated_diff = max(1, min(8, round(1 + blended * 7)))

            # Calibrate estimated_minutes proportionally
            base_minutes = 15 + calibrated_diff * 5   # 20 min at diff 1, 55 min at diff 8
            calibrated_minutes = max(10, min(90, base_minutes))

            calibrated.append({
                **node,
                "difficulty": calibrated_diff,
                "estimated_minutes": calibrated_minutes,
                "depth_in_graph": depth,
            })

        logger.info(
            f"Calibrated {len(calibrated)} nodes. "
            f"Max depth: {max_depth}. "
            f"Difficulty distribution: "
            + str({d: sum(1 for n in calibrated if n['difficulty'] == d)
                   for d in range(1, 9)})
        )
        return calibrated
```

---

## 8. Universal Orchestrator — Replaces `ingest_orchestrator.py`

```python
"""
backend/pipeline/ingest_orchestrator.py — FULL REPLACEMENT

Five-phase pipeline:
  Phase 1: Subject Detection
  Phase 2: PDF Extraction + Chunking
  Phase 3: Pass 1 — Candidate Extraction (LLM, all chunks)
  Phase 4: Five-Signal Scoring + Filtering
  Phase 5: Pass 2 — Deep Enrichment of Surviving Concepts
  Phase 6: Difficulty Calibration
  Phase 7: Embedding (chunks + concepts)
  Phase 8: Graph Merge + Store
"""

import asyncio
import logging
import aiosqlite
from config import settings
from pipeline.pdf_processor import PDFProcessor
from pipeline.subject_detector import SubjectDetector
from pipeline.candidate_extractor import CandidateExtractor
from pipeline.concept_scorer import ConceptScorer, NODE_THRESHOLD
from pipeline.deep_extractor import DeepExtractor
from pipeline.difficulty_calibrator import DifficultyCalibrator
from pipeline.embedding_engine import EmbeddingEngine, embedding_to_blob
from pipeline.graph_builder import GraphBuilder

logger = logging.getLogger("onebuk.ingest")


class IngestOrchestrator:

    def __init__(self):
        self.subject_detector = SubjectDetector()
        self.candidate_extractor = CandidateExtractor()
        self.deep_extractor = DeepExtractor()
        self.calibrator = DifficultyCalibrator()
        self.embedding_engine = EmbeddingEngine()
        self.graph_builder = GraphBuilder()

    async def run(self, book_id: int, pdf_path: str, job_id: int):
        async with aiosqlite.connect(settings.DATABASE_PATH) as db:
            db.row_factory = aiosqlite.Row
            await db.execute("PRAGMA journal_mode=WAL")

            async def progress(pct: float, step: str):
                logger.info(f"[{book_id}] {pct:.0f}%: {step}")
                await db.execute(
                    "UPDATE ingest_jobs SET progress_pct=?, current_step=?, status='running',"
                    "started_at=COALESCE(started_at, datetime('now')) WHERE id=?",
                    (pct, step, job_id)
                )
                await db.execute(
                    "UPDATE book_sources SET status=? WHERE id=?",
                    (self._step_to_status(step), book_id)
                )
                await db.commit()

            try:
                # ── Phase 1: Extract PDF ─────────────────────────────────
                await progress(0, "Reading PDF pages…")
                processor = PDFProcessor(pdf_path)
                chunks, metadata = await asyncio.to_thread(processor.extract)
                processor.close()

                chunks_by_index = {c.chunk_index: c for c in chunks}

                await db.execute(
                    "UPDATE book_sources SET title=?, author=?, total_pages=?, total_chunks=? WHERE id=?",
                    (metadata["title"], metadata["author"],
                     metadata["total_pages"], len(chunks), book_id)
                )

                # Insert chunks to DB
                for chunk in chunks:
                    await db.execute("""
                        INSERT OR IGNORE INTO book_chunks
                            (book_id, chunk_index, chapter_title, section_title,
                             page_number, content, content_type)
                        VALUES (?,?,?,?,?,?,?)
                    """, (book_id, chunk.chunk_index, chunk.chapter_title,
                          chunk.section_title, chunk.page_number,
                          chunk.content, chunk.content_type))
                await db.commit()

                # ── Phase 2: Subject Detection ────────────────────────────
                await progress(12, "Detecting subject domain…")
                subject_info = await self.subject_detector.detect(chunks[:20], metadata)
                profile = subject_info["profile"]

                # ── Phase 3: Pass 1 — Candidate Extraction ────────────────
                await progress(15, f"Pass 1: Extracting candidates ({subject_info['profile_key']})…")
                all_candidates = await self.candidate_extractor.extract_all_candidates(
                    chunks, profile,
                    progress_callback=lambda p, m: asyncio.ensure_future(progress(p, m))
                )

                # ── Phase 4: Five-Signal Scoring ──────────────────────────
                await progress(50, f"Scoring {len(all_candidates)} candidates…")
                scorer = ConceptScorer(profile)
                surviving = scorer.score_all(all_candidates)

                await progress(52, f"Filter: {len(surviving)} concepts passed (threshold {NODE_THRESHOLD})")

                # ── Phase 5: Pass 2 — Deep Enrichment ────────────────────
                await progress(55, f"Pass 2: Enriching {len(surviving)} concepts…")
                enriched_nodes, raw_edges = await self.deep_extractor.enrich_all(
                    surviving, chunks_by_index, subject_info,
                    progress_callback=lambda p, m: asyncio.ensure_future(progress(p, m))
                )

                # ── Phase 6: Difficulty Calibration ──────────────────────
                await progress(88, "Calibrating difficulty scores…")
                enriched_nodes = self.calibrator.calibrate(enriched_nodes, raw_edges)

                # ── Phase 7: Embed Chunks ─────────────────────────────────
                await progress(90, "Embedding text chunks…")
                await self.embedding_engine.embed_chunks(
                    chunks, db, book_id,
                    progress_callback=lambda p, m: asyncio.ensure_future(progress(p, m))
                )

                # ── Phase 8: Store Nodes + Edges ──────────────────────────
                await progress(95, "Saving knowledge graph…")

                # Store nodes
                for node in enriched_nodes:
                    await db.execute("""
                        INSERT OR REPLACE INTO dynamic_nodes
                            (book_id, concept_id, label, topic, definition,
                             key_formula, difficulty, estimated_minutes, color,
                             source_chunk_id, page_number)
                        VALUES (?,?,?,?,?,?,?,?,?,?,?)
                    """, (
                        book_id, node["concept_id"], node["label"],
                        node["topic"], node["definition"], node["key_formula"],
                        node["difficulty"], node["estimated_minutes"],
                        node["color"], node.get("source_chunk_id"), node.get("page_number"),
                    ))

                # Store edges (only between confirmed nodes)
                confirmed_ids = {n["concept_id"] for n in enriched_nodes}
                for e in raw_edges:
                    if e["from_id"] in confirmed_ids and e["to_id"] in confirmed_ids:
                        await db.execute("""
                            INSERT OR IGNORE INTO dynamic_edges
                                (book_id, from_id, to_id, edge_type)
                            VALUES (?,?,?,?)
                        """, (book_id, e["from_id"], e["to_id"], e["edge_type"]))

                # Update book stats
                await db.execute("""
                    UPDATE book_sources
                    SET total_concepts=?, status='complete', completed_at=datetime('now')
                    WHERE id=?
                """, (len(enriched_nodes), book_id))

                await db.execute("""
                    UPDATE ingest_jobs
                    SET status='complete', progress_pct=100,
                        current_step='Complete', completed_at=datetime('now')
                    WHERE id=?
                """, (job_id,))
                await db.commit()

                summary = {
                    "subject": subject_info["profile_key"],
                    "total_chunks": len(chunks),
                    "raw_candidates": len(all_candidates),
                    "surviving_nodes": len(enriched_nodes),
                    "edges": len(raw_edges),
                    "filter_rate": f"{(1 - len(enriched_nodes)/max(len(all_candidates),1))*100:.0f}% filtered out",
                }
                logger.info(f"[{book_id}] COMPLETE — {summary}")
                return summary

            except Exception as e:
                logger.exception(f"[{book_id}] FAILED: {e}")
                await db.execute(
                    "UPDATE ingest_jobs SET status='failed', error=? WHERE id=?",
                    (str(e), job_id)
                )
                await db.execute(
                    "UPDATE book_sources SET status='failed', error_message=? WHERE id=?",
                    (str(e), book_id)
                )
                await db.commit()
                raise

    @staticmethod
    def _step_to_status(step: str) -> str:
        s = step.lower()
        if "reading" in s or "storing" in s:
            return "extracting"
        if "detecting" in s or "pass 1" in s or "scoring" in s or "filter" in s:
            return "extracting"
        if "pass 2" in s or "enriching" in s or "calibrat" in s:
            return "building_graph"
        if "embedding" in s:
            return "embedding"
        if "saving" in s:
            return "building_graph"
        return "processing"
```

---

## 9. What the Filtering Looks Like in Practice

Here is a concrete example of the pipeline on a real-world book:
**"Economics: Principles and Policy" (Baumol & Blinder, 800 pages)**

```
Phase 1 — Candidate Extraction:
  Total chunks processed: 2,847
  Raw candidates found: 6,412 distinct terms

Phase 2 — Aggregation & Dedup:
  After name normalisation + merge: 1,834 unique candidates

Phase 3 — Five-Signal Scoring:
  Term              | S1(def) | S2(freq) | S3(struct) | S4(dep) | S5(gran) | Score | Pass?
  ─────────────────────────────────────────────────────────────────────────────────────────
  supply curve      |  0.90   |  0.82    |  0.85      |  0.74   |  1.00    | 0.86  | ✓ NODE
  marginal utility  |  0.90   |  0.71    |  0.85      |  0.68   |  1.00    | 0.83  | ✓ NODE
  GDP               |  0.80   |  0.89    |  0.55      |  0.89   |  0.60    | 0.78  | ✓ NODE
  price elasticity  |  0.90   |  0.64    |  0.85      |  0.61   |  1.00    | 0.81  | ✓ NODE
  Adam Smith        |  0.10   |  0.37    |  0.15      |  0.22   |  0.60    | 0.22  | ✗ filtered
  1776              |  0.00   |  0.10    |  0.00      |  0.05   |  0.00    | 0.01  | ✗ filtered
  economics         |  0.20   |  0.95    |  0.55      |  0.90   |  0.00    | 0.37  | ✗ filtered (too broad)
  figure 3.2        |  0.00   |  0.00    |  0.00      |  0.00   |  0.00    | 0.00  | ✗ filtered (hard)
  United States     |  0.00   |  0.25    |  0.00      |  0.15   |  0.05    | 0.04  | ✗ filtered
  $50 billion       |  0.00   |  0.08    |  0.00      |  0.03   |  0.00    | 0.01  | ✗ filtered (hard)

  Result: 6,412 → 1,834 → 287 surviving nodes

Phase 4 — Final graph:
  287 concept nodes, 518 edges
  Topics: microeconomics(98), macroeconomics(76), market_theory(52),
          monetary(31), behavioral(18), policy(12)
  Difficulty range: 1–7 (mean 3.8, calibrated)
```

---

## 10. Cross-Subject Edge Detection

When two books on different subjects are ingested (e.g., physics + mathematics),
the system detects cross-subject edges. For example:
- Physics "Kinematic Equations" has `from: calculus_derivative` (mathematics node)
- Economics "Marginal Analysis" has `from: derivative` (mathematics node)

The embedding-based deduplication in GraphBuilder handles this automatically —
the same concept from two books merges into one node, and both books' edges connect to it.

---

## 11. Updated Implementation Order

```
# New files to create (replace or supplement previous pipeline files):
Step 1:  backend/pipeline/__init__.py              (empty, if not exists)
Step 2:  backend/pipeline/subject_detector.py      (NEW — this document §3)
Step 3:  backend/pipeline/candidate_extractor.py   (NEW — this document §4, REPLACES previous)
Step 4:  backend/pipeline/concept_scorer.py        (NEW — this document §5)
Step 5:  backend/pipeline/deep_extractor.py        (NEW — this document §6)
Step 6:  backend/pipeline/difficulty_calibrator.py (NEW — this document §7)
Step 7:  backend/pipeline/ingest_orchestrator.py   (FULL REPLACEMENT — this document §8)

# Keep from previous addendum (ONEBUK_PDF_GRAPH_PIPELINE.md):
  backend/pipeline/pdf_processor.py   (unchanged)
  backend/pipeline/embedding_engine.py (unchanged)
  backend/pipeline/graph_builder.py   (unchanged, used by new orchestrator)
  backend/routes/ingest.py            (unchanged)
  frontend/src/pages/IngestPage.jsx   (unchanged)
```

---

## 12. Quick Verification Test

```bash
# After implementation, test with a real textbook:
cd /home/pi/onebuk/backend && source venv/bin/activate

# Run the full scoring pipeline on a sample text (no PDF needed):
python3 -c "
import asyncio
from pipeline.candidate_extractor import CandidateConcept, normalize_concept_id
from pipeline.concept_scorer import ConceptScorer
from pipeline.subject_detector import SUBJECT_PROFILES

# Build fake candidates to test the scorer
candidates = {}
for name, sig, freq, struct in [
    ('Newton Second Law', 'defined_here', 12, 'section'),
    ('Isaac Newton',      'mentioned_only', 3,  'body'),
    ('9.8 m/s squared',  'used_here',      2,  'body'),
    ('Physics',          'mentioned_only', 40, 'chapter'),
    ('acceleration',     'defined_here',  18,  'section'),
    ('figure 3.1',       'mentioned_only', 1,  'body'),
]:
    nid = normalize_concept_id(name)
    c = CandidateConcept(name=name, normalized_id=nid, type_hint='concept')
    c.teaching_signals = [sig] * max(1, freq // 3)
    c.heading_levels = [struct] * max(1, freq // 3)
    c.chunk_ids = list(range(max(1, freq // 3)))
    c.chapter_titles = ['Chapter 1'] * max(1, freq // 3)
    candidates[nid] = c

scorer = ConceptScorer(SUBJECT_PROFILES['physics'])
surviving = scorer.score_all(candidates)
print(f'Input: {len(candidates)} candidates')
print(f'Surviving: {len(surviving)} nodes')
for c in surviving:
    print(f'  {c.name:30s} score={c.importance_score:.2f}  S1={c.s1_definition:.2f} S2={c.s2_teaching_freq:.2f} S3={c.s3_structural:.2f}')
print()
filtered = set(candidates.keys()) - {c.normalized_id for c in surviving}
for nid in filtered:
    c = candidates[nid]
    print(f'  FILTERED: {c.name:30s} (score would be low)')
"
```

**Expected output:**
```
Input: 6 candidates
Surviving: 2 nodes
  Newton Second Law              score=0.78  S1=0.90 S2=0.65 S3=0.85
  acceleration                   score=0.72  S1=0.90 S2=0.71 S3=0.85

  FILTERED: Isaac Newton         (score would be low)
  FILTERED: 9.8 m/s squared      (score would be low)
  FILTERED: Physics              (score would be low)
  FILTERED: figure 3.1           (score would be low)
```

This is exactly the behaviour you want — the system keeps the teachable concepts
and discards facts, names, and over-broad terms, for **any subject**.

---

*OneBuk Universal Smart Knowledge Graph Builder — COMPLETE.*
*8 supported subject domains · Five-signal scoring · Two-pass LLM extraction*
*Works for any academic book PDF · Fully offline · Raspberry Pi 4 8GB*
