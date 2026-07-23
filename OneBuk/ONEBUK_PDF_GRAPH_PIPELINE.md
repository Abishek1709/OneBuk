# OneBuk — PDF-to-Knowledge-Graph Pipeline
## Addendum to Main Technical Spec · Offline · Raspberry Pi 4 8GB · Gemma 3 1B

---

> **TO CLAUDE CODE:** This is an addendum to ONEBUK_TECHNICAL_SPEC.md.
> Implement every file in this document exactly as written.
> Do not skip any section. All processing is 100% offline.
> This pipeline teaches OneBuk by reading any physics textbook PDF
> and automatically building a detailed knowledge graph from it.

---

## 1. What This Pipeline Does

The static `physics_graph.json` in the main spec has 48 manually written nodes.
This pipeline reads any uploaded physics textbook PDF and automatically produces:

- **Concept nodes** — every named concept in the book, with definition, difficulty, topic
- **Prerequisite edges** — which concept must be understood before another
- **Text chunks** — every section of the book, stored and searchable
- **Embeddings** — semantic vectors for every chunk and concept
- **Misconceptions** — any misconceptions the author mentions in the text
- **Challenges** — practice problems extracted from the book

After ingestion, the static graph is augmented with everything extracted.
A 500-page physics textbook typically yields 200–500 concept nodes and
1,000–3,000 searchable text chunks — far richer than anything hand-authored.

The extracted graph drives:
- The concept graph navigator (students see richer, book-specific nodes)
- The Learner Narrative (AI tutor can cite actual textbook passages)
- The challenge bank (real problems from the book, not just hand-written ones)
- The RAG context (tutoring answers are grounded in the student's own textbook)

---

## 2. Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────┐
│  PDF INGESTION PIPELINE (all offline, runs on Pi 4)                     │
│                                                                          │
│  ┌─────────────┐    ┌──────────────────┐    ┌────────────────────────┐ │
│  │  PDF Upload  │───►│  Text Extractor  │───►│  Semantic Chunker      │ │
│  │  (browser)   │    │  (PyMuPDF)       │    │  (heading-aware split) │ │
│  └─────────────┘    └──────────────────┘    └───────────┬────────────┘ │
│                                                          │               │
│                      ┌───────────────────────────────────┘               │
│                      ▼                                                    │
│  ┌───────────────────────────┐    ┌────────────────────────────────────┐ │
│  │  Concept Extractor        │    │  Embedding Engine                  │ │
│  │  (Gemma 3 1B)             │───►│  (sentence-transformers MiniLM)    │ │
│  │  → concepts, edges,       │    │  → 384-dim vectors per chunk       │ │
│  │    misconceptions,        │    │  → stored in SQLite as BLOB        │ │
│  │    practice problems      │    └────────────────┬───────────────────┘ │
│  └───────────┬───────────────┘                     │                     │
│              │                                      │                     │
│              ▼                                      ▼                     │
│  ┌───────────────────────┐    ┌──────────────────────────────────────┐  │
│  │  Graph Builder        │    │  Vector Search Index                  │  │
│  │  (NetworkX)           │    │  (numpy cosine on SQLite BLOBs)       │  │
│  │  → merge with static  │    │  → RAG retrieval for tutor context    │  │
│  │    physics_graph.json │    └──────────────────────────────────────┘  │
│  │  → save to SQLite     │                                               │
│  └───────────────────────┘                                               │
│                                                                          │
│  Background job queue: SQLite table `ingest_jobs`                        │
│  Progress streamed to frontend via SSE                                   │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 3. New Dependencies

### Addition to `backend/requirements.txt`

```
# PDF ingestion pipeline — append to existing requirements.txt
pymupdf==1.24.10           # PDF text extraction (pure Python + C, no system deps)
sentence-transformers==3.1.1 # Embedding model (all-MiniLM-L6-v2)
numpy==1.26.4               # Cosine similarity for vector search
torch==2.2.2               # Required by sentence-transformers (CPU only)
torchvision==0.17.2         # Required by torch on ARM64
```

### Download Embedding Model (offline-first)

Add to `scripts/setup.sh` before the frontend build step:

```bash
echo "[3.7/6] Downloading embedding model (all-MiniLM-L6-v2, ~90MB)..."
python3 -c "
from sentence_transformers import SentenceTransformer
model = SentenceTransformer('all-MiniLM-L6-v2')
model.save('/home/pi/onebuk/backend/models_cache/minilm')
print('Embedding model saved.')
"
echo "      → MiniLM saved to models_cache/minilm/"
```

After this, the embedding model runs fully offline from `models_cache/minilm/`.

### Install PyTorch CPU-only on ARM64 (Pi 4)

Add to `setup.sh` before `pip install -r requirements.txt`:

```bash
# Install PyTorch CPU-only (avoids downloading CUDA builds)
pip install torch==2.2.2 torchvision==0.17.2 --index-url https://download.pytorch.org/whl/cpu
```

---

## 4. Database Schema — New Tables

### Addition to `backend/database.py` — append inside `init_db()`

```python
        # ── PDF Ingestion Tables ───────────────────────────────────────────

        # Uploaded book sources
        await db.execute("""
            CREATE TABLE IF NOT EXISTS book_sources (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                filename        TEXT NOT NULL,
                title           TEXT,
                author          TEXT,
                subject         TEXT DEFAULT 'physics',
                total_pages     INTEGER,
                total_chunks    INTEGER DEFAULT 0,
                total_concepts  INTEGER DEFAULT 0,
                status          TEXT DEFAULT 'pending',
                    -- pending | extracting | embedding | building_graph
                    -- merging | complete | failed
                error_message   TEXT,
                uploaded_at     TEXT DEFAULT (datetime('now')),
                completed_at    TEXT,
                uploaded_by     INTEGER REFERENCES students(id)
            )
        """)

        # Background job queue
        await db.execute("""
            CREATE TABLE IF NOT EXISTS ingest_jobs (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                book_id         INTEGER NOT NULL REFERENCES book_sources(id),
                status          TEXT DEFAULT 'queued',
                    -- queued | running | complete | failed
                current_step    TEXT DEFAULT '',
                progress_pct    REAL DEFAULT 0.0,
                created_at      TEXT DEFAULT (datetime('now')),
                started_at      TEXT,
                completed_at    TEXT,
                error           TEXT
            )
        """)

        # Raw text chunks from PDF
        await db.execute("""
            CREATE TABLE IF NOT EXISTS book_chunks (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                book_id         INTEGER NOT NULL REFERENCES book_sources(id),
                chunk_index     INTEGER NOT NULL,
                chapter_title   TEXT,
                section_title   TEXT,
                page_number     INTEGER,
                content         TEXT NOT NULL,
                content_type    TEXT DEFAULT 'text',
                    -- text | definition | example | practice_problem | formula
                embedding       BLOB,   -- numpy float32 array, 384 dims, stored as bytes
                embedded_at     TEXT,
                UNIQUE(book_id, chunk_index)
            )
        """)

        # Extracted concept nodes (dynamic, from LLM analysis)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS dynamic_nodes (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                book_id         INTEGER NOT NULL REFERENCES book_sources(id),
                concept_id      TEXT NOT NULL,   -- normalized snake_case name
                label           TEXT NOT NULL,   -- human readable
                topic           TEXT,
                subtopic        TEXT,
                definition      TEXT,
                key_formula     TEXT,
                difficulty      INTEGER DEFAULT 3,   -- 1 to 8
                estimated_minutes INTEGER DEFAULT 30,
                simulation      TEXT,
                color           TEXT DEFAULT '#6B7280',
                source_chunk_id INTEGER REFERENCES book_chunks(id),
                page_number     INTEGER,
                embedding       BLOB,   -- embedding of the definition text
                UNIQUE(book_id, concept_id)
            )
        """)

        # Extracted edges (prerequisite relationships)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS dynamic_edges (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                book_id     INTEGER NOT NULL REFERENCES book_sources(id),
                from_id     TEXT NOT NULL,
                to_id       TEXT NOT NULL,
                edge_type   TEXT DEFAULT 'prerequisite',
                    -- prerequisite | related | part_of | example_of
                confidence  REAL DEFAULT 1.0,
                UNIQUE(book_id, from_id, to_id)
            )
        """)

        # Extracted misconceptions (from textbook author warnings)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS dynamic_misconceptions (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                book_id         INTEGER NOT NULL REFERENCES book_sources(id),
                misconception_id TEXT NOT NULL,
                statement       TEXT NOT NULL,
                correct_model   TEXT,
                topic           TEXT,
                severity        TEXT DEFAULT 'medium',
                source_chunk_id INTEGER REFERENCES book_chunks(id),
                UNIQUE(book_id, misconception_id)
            )
        """)

        # Extracted practice problems
        await db.execute("""
            CREATE TABLE IF NOT EXISTS dynamic_challenges (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                book_id         INTEGER NOT NULL REFERENCES book_sources(id),
                challenge_id    TEXT NOT NULL,
                concept_id      TEXT,
                question        TEXT NOT NULL,
                answer          TEXT,
                answer_unit     TEXT,
                explanation     TEXT,
                difficulty      INTEGER DEFAULT 3,
                challenge_type  TEXT DEFAULT 'calculation',
                source_chunk_id INTEGER REFERENCES book_chunks(id),
                page_number     INTEGER,
                UNIQUE(book_id, challenge_id)
            )
        """)

        await db.commit()
```

---

## 5. PDF Processor — `backend/pipeline/pdf_processor.py`

```python
"""
Extracts structured text from PDF using PyMuPDF.
Preserves heading hierarchy (chapters → sections → subsections).
Identifies content types: text, definition, example, formula, practice problem.

Output: list of TextChunk objects ready for embedding and LLM extraction.
"""

import fitz   # PyMuPDF
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional
import logging

logger = logging.getLogger("onebuk.pdf")


@dataclass
class TextChunk:
    chunk_index: int
    chapter_title: str
    section_title: str
    page_number: int
    content: str
    content_type: str          # text | definition | example | formula | practice_problem
    word_count: int = 0
    font_sizes: list = field(default_factory=list)


class PDFProcessor:
    """
    Extracts and structures text from a physics textbook PDF.
    Uses font size analysis to detect heading hierarchy.
    Splits content into semantic chunks of 150-400 words each.
    """

    MIN_CHUNK_WORDS = 60        # Don't create tiny chunks
    MAX_CHUNK_WORDS = 350       # Split large sections
    TARGET_CHUNK_WORDS = 200    # Ideal chunk size

    # Patterns that signal content type
    DEFINITION_PATTERNS = [
        r'^(definition|define|key term|terminology):?\s',
        r'is defined as',
        r'we define',
        r'\bdefn\b',
    ]
    EXAMPLE_PATTERNS = [
        r'^(example|worked example|sample problem|illustration):?\s',
        r'^example \d',
    ]
    FORMULA_PATTERNS = [
        r'^(equation|formula|expression):?\s',
        r'[=≈∝∫∑√∆]',
    ]
    PROBLEM_PATTERNS = [
        r'^(problem|exercise|question|practice):?\s',
        r'^problem \d',
        r'^\d+\.\s+[A-Z]',   # "1. A ball is..."
        r'find the|calculate the|determine the|what is the',
    ]

    def __init__(self, pdf_path: str):
        self.pdf_path = Path(pdf_path)
        self.doc = fitz.open(str(pdf_path))
        self.total_pages = len(self.doc)

    def extract(self, progress_callback=None) -> tuple[list[TextChunk], dict]:
        """
        Main entry point. Returns (chunks, metadata).
        metadata: {title, author, total_pages, total_words}
        """
        metadata = self._extract_metadata()
        raw_blocks = self._extract_blocks(progress_callback)
        heading_sizes = self._detect_heading_sizes(raw_blocks)
        structured = self._structure_blocks(raw_blocks, heading_sizes)
        chunks = self._create_chunks(structured)
        logger.info(f"Extracted {len(chunks)} chunks from {self.total_pages} pages")
        return chunks, metadata

    def _extract_metadata(self) -> dict:
        meta = self.doc.metadata or {}
        return {
            "title": meta.get("title", self.pdf_path.stem),
            "author": meta.get("author", "Unknown"),
            "total_pages": self.total_pages,
        }

    def _extract_blocks(self, progress_callback=None) -> list[dict]:
        """Extract all text blocks with font size info."""
        blocks = []
        for page_num, page in enumerate(self.doc):
            if progress_callback and page_num % 10 == 0:
                pct = (page_num / self.total_pages) * 20  # first 20% of progress
                progress_callback(pct, f"Reading page {page_num + 1}/{self.total_pages}")

            page_blocks = page.get_text("dict", flags=fitz.TEXT_PRESERVE_WHITESPACE)
            for block in page_blocks.get("blocks", []):
                if block.get("type") != 0:  # skip images
                    continue
                lines = []
                font_sizes = []
                for line in block.get("lines", []):
                    line_text = ""
                    for span in line.get("spans", []):
                        line_text += span.get("text", "")
                        font_sizes.append(span.get("size", 12.0))
                    if line_text.strip():
                        lines.append(line_text.strip())
                text = " ".join(lines).strip()
                if len(text) < 10:
                    continue
                avg_font = sum(font_sizes) / len(font_sizes) if font_sizes else 12.0
                blocks.append({
                    "text": text,
                    "page": page_num + 1,
                    "avg_font_size": avg_font,
                    "max_font_size": max(font_sizes) if font_sizes else 12.0,
                    "is_bold": any("Bold" in str(span.get("font", ""))
                                   for line in block.get("lines", [])
                                   for span in line.get("spans", [])),
                })
        return blocks

    def _detect_heading_sizes(self, blocks: list[dict]) -> dict:
        """
        Heuristically identify heading font sizes by finding
        the most common large font sizes above the body text size.
        Returns: {level: min_font_size} for h1, h2, h3
        """
        sizes = sorted(set(b["max_font_size"] for b in blocks), reverse=True)
        body_size = self._estimate_body_size(blocks)
        heading_sizes = [s for s in sizes if s > body_size * 1.15]
        return {
            "h1": heading_sizes[0] if len(heading_sizes) > 0 else body_size * 1.8,
            "h2": heading_sizes[1] if len(heading_sizes) > 1 else body_size * 1.4,
            "h3": heading_sizes[2] if len(heading_sizes) > 2 else body_size * 1.2,
            "body": body_size,
        }

    def _estimate_body_size(self, blocks: list[dict]) -> float:
        """Find the most common font size (body text)."""
        from collections import Counter
        sizes = [round(b["avg_font_size"], 1) for b in blocks]
        if not sizes:
            return 12.0
        return Counter(sizes).most_common(1)[0][0]

    def _structure_blocks(self, blocks: list[dict], heading_sizes: dict) -> list[dict]:
        """
        Annotate each block with its heading level and current chapter/section.
        """
        structured = []
        current_chapter = ""
        current_section = ""

        for block in blocks:
            fs = block["max_font_size"]
            text = block["text"]

            if fs >= heading_sizes["h1"] * 0.95:
                level = "chapter"
                current_chapter = text
                current_section = ""
            elif fs >= heading_sizes["h2"] * 0.95:
                level = "section"
                current_section = text
            elif fs >= heading_sizes["h3"] * 0.95 or (block["is_bold"] and len(text) < 80):
                level = "subsection"
            else:
                level = "body"

            content_type = self._classify_content(text)
            structured.append({
                **block,
                "level": level,
                "chapter": current_chapter,
                "section": current_section,
                "content_type": content_type,
            })
        return structured

    def _classify_content(self, text: str) -> str:
        text_lower = text.lower()
        for pat in self.PROBLEM_PATTERNS:
            if re.search(pat, text_lower):
                return "practice_problem"
        for pat in self.DEFINITION_PATTERNS:
            if re.search(pat, text_lower):
                return "definition"
        for pat in self.EXAMPLE_PATTERNS:
            if re.search(pat, text_lower):
                return "example"
        for pat in self.FORMULA_PATTERNS:
            if re.search(pat, text):
                return "formula"
        return "text"

    def _create_chunks(self, structured: list[dict]) -> list[TextChunk]:
        """
        Group body blocks into chunks of ~TARGET_CHUNK_WORDS words.
        Each chunk stays within the same section.
        Heading blocks always start a new chunk.
        """
        chunks = []
        chunk_index = 0
        current_texts = []
        current_words = 0
        current_chapter = ""
        current_section = ""
        current_page = 1
        current_types = []

        def flush():
            nonlocal chunk_index, current_texts, current_words, current_types
            if not current_texts:
                return
            content = " ".join(current_texts)
            wc = len(content.split())
            if wc < self.MIN_CHUNK_WORDS:
                return  # too short, skip
            # Dominant content type
            from collections import Counter
            ctype = Counter(current_types).most_common(1)[0][0] if current_types else "text"
            chunks.append(TextChunk(
                chunk_index=chunk_index,
                chapter_title=current_chapter,
                section_title=current_section,
                page_number=current_page,
                content=content,
                content_type=ctype,
                word_count=wc,
            ))
            chunk_index += 1
            current_texts.clear()
            current_words = 0
            current_types.clear()

        for block in structured:
            # Headings flush current chunk and start fresh
            if block["level"] in ("chapter", "section"):
                flush()
                current_chapter = block["chapter"]
                current_section = block["section"]
                current_page = block["page"]
                continue

            words = len(block["text"].split())
            # Section change forces flush
            if block["section"] != current_section and current_texts:
                flush()
                current_section = block["section"]
                current_chapter = block["chapter"]

            current_texts.append(block["text"])
            current_words += words
            current_page = block["page"]
            current_types.append(block["content_type"])

            # Flush when approaching max size
            if current_words >= self.MAX_CHUNK_WORDS:
                flush()

        flush()  # Last chunk
        return chunks

    def close(self):
        self.doc.close()
```

---

## 6. Concept Extractor — `backend/pipeline/concept_extractor.py`

```python
"""
Uses Gemma 3 1B to extract physics concepts, relationships,
misconceptions, and practice problems from text chunks.

Batches chunks to reduce LLM call overhead.
Falls back gracefully on malformed JSON.
"""

import json
import re
import logging
import asyncio
from typing import Optional
from models.llm import get_llm, build_gemma_prompt
from pipeline.pdf_processor import TextChunk

logger = logging.getLogger("onebuk.extractor")


# ─── Output schemas ─────────────────────────────────────────────────────────

class ExtractedConcept:
    def __init__(self, data: dict):
        self.concept_id: str = self._normalize_id(data.get("concept_id", data.get("name", "")))
        self.label: str = data.get("name", data.get("label", self.concept_id))
        self.topic: str = data.get("topic", "general")
        self.subtopic: str = data.get("subtopic", "")
        self.definition: str = data.get("definition", "")
        self.key_formula: str = data.get("formula", data.get("key_formula", ""))
        self.difficulty: int = min(8, max(1, int(data.get("difficulty", 3))))
        self.estimated_minutes: int = int(data.get("estimated_minutes", 30))
        self.color: str = self._topic_color(self.topic)

    @staticmethod
    def _normalize_id(name: str) -> str:
        """Convert 'Newton\'s Second Law' → 'newtons_second_law'"""
        s = name.lower()
        s = re.sub(r"[^a-z0-9\s]", "", s)
        s = re.sub(r"\s+", "_", s.strip())
        return s[:60] or "unknown_concept"

    @staticmethod
    def _topic_color(topic: str) -> str:
        colors = {
            "kinematics": "#3B82F6", "dynamics": "#10B981",
            "energy": "#F59E0B", "momentum": "#8B5CF6",
            "electricity": "#F97316", "waves": "#06B6D4",
            "optics": "#7C3AED", "thermodynamics": "#DC2626",
            "modern_physics": "#EC4899", "mechanics": "#10B981",
            "foundations": "#6B7280",
        }
        return colors.get(topic.lower(), "#6B7280")


class ExtractedEdge:
    def __init__(self, data: dict):
        self.from_id: str = ExtractedConcept._normalize_id(data.get("from", ""))
        self.to_id: str = ExtractedConcept._normalize_id(data.get("to", ""))
        self.edge_type: str = data.get("type", "prerequisite")
        self.confidence: float = float(data.get("confidence", 1.0))


class ExtractedMisconception:
    def __init__(self, data: dict, idx: int):
        self.misconception_id: str = f"M_DYN_{idx:04d}"
        self.statement: str = data.get("statement", "")
        self.correct_model: str = data.get("correct_model", "")
        self.topic: str = data.get("topic", "general")
        self.severity: str = data.get("severity", "medium")


class ExtractedChallenge:
    def __init__(self, data: dict, idx: int):
        self.challenge_id: str = f"CH_DYN_{idx:04d}"
        self.concept_id: str = ExtractedConcept._normalize_id(data.get("concept", ""))
        self.question: str = data.get("question", "")
        self.answer: str = str(data.get("answer", ""))
        self.answer_unit: str = data.get("unit", "")
        self.explanation: str = data.get("explanation", "")
        self.difficulty: int = min(8, max(1, int(data.get("difficulty", 3))))
        self.challenge_type: str = data.get("type", "calculation")


class ExtractionResult:
    def __init__(self):
        self.concepts: list[ExtractedConcept] = []
        self.edges: list[ExtractedEdge] = []
        self.misconceptions: list[ExtractedMisconception] = []
        self.challenges: list[ExtractedChallenge] = []


# ─── Prompts ─────────────────────────────────────────────────────────────────

CONCEPT_EXTRACTION_PROMPT = """You are a physics curriculum expert. Read this physics textbook excerpt and extract structured information.

OUTPUT ONLY valid JSON matching this schema. No explanation. No markdown.

{{
  "concepts": [
    {{
      "name": "concept name",
      "concept_id": "snake_case_id",
      "topic": "one of: kinematics|dynamics|energy|momentum|electricity|waves|optics|thermodynamics|modern_physics|foundations",
      "subtopic": "specific subtopic",
      "definition": "one sentence definition",
      "formula": "key equation if any, else empty string",
      "difficulty": 3,
      "estimated_minutes": 25
    }}
  ],
  "relationships": [
    {{"from": "prerequisite_concept_id", "to": "this_concept_id", "type": "prerequisite", "confidence": 0.9}}
  ],
  "misconceptions": [
    {{"statement": "wrong belief students hold", "correct_model": "what is actually true", "topic": "topic", "severity": "high|medium|low"}}
  ],
  "practice_problems": [
    {{"question": "problem text", "answer": "numerical answer", "unit": "m/s", "explanation": "solution approach", "concept": "concept_id", "difficulty": 3, "type": "calculation|conceptual"}}
  ]
}}

RULES:
- Extract only physics concepts that are explicitly named and defined.
- Include only relationships that are explicitly stated (not inferred).
- Include misconceptions only if the text explicitly mentions a common wrong belief.
- Include practice problems only if numerical questions appear in the text.
- If a section has no concepts, return empty arrays for all keys.
- Difficulty scale: 1=very easy, 4=intermediate, 8=very advanced.

TEXTBOOK EXCERPT (Chapter: {chapter}, Section: {section}):
{content}"""


TOPIC_CLASSIFICATION_PROMPT = """Classify this physics textbook section into exactly one topic.

Topics: kinematics | dynamics | energy | momentum | electricity | waves | optics | thermodynamics | modern_physics | foundations

Section title: {section}
First 100 words: {preview}

Reply with ONLY the topic word, nothing else."""


# ─── Main extractor ──────────────────────────────────────────────────────────

class ConceptExtractor:
    """
    Extracts structured physics knowledge from text chunks using Gemma 3 1B.
    Processes chunks in batches of BATCH_SIZE to balance speed and accuracy.
    """

    BATCH_SIZE = 1          # One chunk per LLM call on Pi (slow but accurate)
    MAX_RETRIES = 2         # Retry malformed JSON once

    def __init__(self):
        self._concept_counter = 0
        self._misconception_counter = 0
        self._challenge_counter = 0

    async def extract_from_chunks(
        self,
        chunks: list[TextChunk],
        progress_callback=None,
    ) -> ExtractionResult:
        """
        Main extraction loop. Processes all chunks and returns aggregated result.
        Skips very short chunks and non-text content types that have no concepts.
        """
        result = ExtractionResult()
        seen_concepts = set()   # Dedup by concept_id within this book
        seen_edges = set()

        extractable = [
            c for c in chunks
            if c.word_count >= 60 and c.content_type in ("text", "definition", "example")
        ]
        practice_chunks = [c for c in chunks if c.content_type == "practice_problem"]

        total = len(extractable) + len(practice_chunks)
        done = 0

        # ── Extract concepts from content chunks ──────────────────────────
        for chunk in extractable:
            chunk_result = await self._extract_from_chunk(chunk)

            for concept in chunk_result.concepts:
                if concept.concept_id not in seen_concepts:
                    seen_concepts.add(concept.concept_id)
                    concept.source_chunk_id = chunk.chunk_index
                    result.concepts.append(concept)

            for edge in chunk_result.edges:
                key = (edge.from_id, edge.to_id)
                if key not in seen_edges and edge.from_id and edge.to_id:
                    seen_edges.add(key)
                    result.edges.append(edge)

            for misc in chunk_result.misconceptions:
                misc.misconception_id = f"M_DYN_{self._misconception_counter:04d}"
                self._misconception_counter += 1
                result.misconceptions.append(misc)

            done += 1
            if progress_callback:
                # Extraction uses progress 20% → 75%
                pct = 20 + (done / total) * 55
                progress_callback(pct, f"Extracting concepts ({done}/{total} sections)")

            # Small yield so FastAPI can handle other requests
            await asyncio.sleep(0)

        # ── Extract challenges from practice problem chunks ───────────────
        for chunk in practice_chunks:
            chal_result = await self._extract_challenges(chunk)
            for ch in chal_result:
                ch.challenge_id = f"CH_DYN_{self._challenge_counter:04d}"
                self._challenge_counter += 1
                result.challenges.append(ch)
            done += 1
            if progress_callback:
                pct = 20 + (done / total) * 55
                progress_callback(pct, f"Extracting problems ({done}/{total})")
            await asyncio.sleep(0)

        logger.info(
            f"Extraction complete: {len(result.concepts)} concepts, "
            f"{len(result.edges)} edges, {len(result.misconceptions)} misconceptions, "
            f"{len(result.challenges)} challenges"
        )
        return result

    async def _extract_from_chunk(self, chunk: TextChunk) -> ExtractionResult:
        """Extract concepts/edges/misconceptions from a single chunk."""
        prompt_text = CONCEPT_EXTRACTION_PROMPT.format(
            chapter=chunk.chapter_title[:80] if chunk.chapter_title else "Unknown",
            section=chunk.section_title[:80] if chunk.section_title else "Unknown",
            content=chunk.content[:1200],  # cap at 1200 chars for context budget
        )

        raw = await self._call_llm(prompt_text, temperature=0.1)
        return self._parse_extraction_result(raw)

    async def _extract_challenges(self, chunk: TextChunk) -> list[ExtractedChallenge]:
        """Extract practice problems from a problem chunk."""
        prompt = f"""Extract physics practice problems from this textbook section.
OUTPUT ONLY valid JSON array. No explanation.

[
  {{"question": "problem text", "answer": "number", "unit": "m/s", 
    "explanation": "how to solve", "concept": "concept_id", 
    "difficulty": 3, "type": "calculation"}}
]

TEXT:
{chunk.content[:1000]}"""

        raw = await self._call_llm(prompt, temperature=0.1)
        return self._parse_challenges(raw)

    async def _call_llm(self, prompt: str, temperature: float = 0.1) -> str:
        """Run synchronous LLM call in thread pool."""
        def _run():
            llm = get_llm()
            full_prompt = build_gemma_prompt(
                "You are a physics curriculum expert. Output only valid JSON.",
                [],
                prompt,
            )
            out = llm(
                full_prompt,
                max_tokens=800,
                temperature=temperature,
                top_p=0.9,
                repeat_penalty=1.1,
                stop=["<end_of_turn>", "<start_of_turn>"],
            )
            return out["choices"][0]["text"].strip()

        for attempt in range(self.MAX_RETRIES):
            try:
                raw = await asyncio.to_thread(_run)
                return raw
            except Exception as e:
                logger.warning(f"LLM call attempt {attempt + 1} failed: {e}")
                if attempt == self.MAX_RETRIES - 1:
                    return "{}"
                await asyncio.sleep(1)
        return "{}"

    def _parse_extraction_result(self, raw: str) -> ExtractionResult:
        """Parse LLM output into ExtractionResult, handling malformed JSON."""
        result = ExtractionResult()
        data = self._safe_json_parse(raw)
        if not data:
            return result

        for c in data.get("concepts", []):
            try:
                result.concepts.append(ExtractedConcept(c))
            except Exception as e:
                logger.debug(f"Skipping malformed concept: {e}")

        for e in data.get("relationships", []):
            try:
                edge = ExtractedEdge(e)
                if edge.from_id and edge.to_id and edge.from_id != edge.to_id:
                    result.edges.append(edge)
            except Exception as ex:
                logger.debug(f"Skipping malformed edge: {ex}")

        for m in data.get("misconceptions", []):
            try:
                if m.get("statement"):
                    result.misconceptions.append(ExtractedMisconception(m, 0))
            except Exception as ex:
                logger.debug(f"Skipping malformed misconception: {ex}")

        return result

    def _parse_challenges(self, raw: str) -> list[ExtractedChallenge]:
        challenges = []
        data = self._safe_json_parse(raw)
        if isinstance(data, list):
            for i, item in enumerate(data):
                try:
                    if item.get("question"):
                        challenges.append(ExtractedChallenge(item, i))
                except Exception:
                    pass
        return challenges

    @staticmethod
    def _safe_json_parse(text: str):
        """Try multiple strategies to extract valid JSON from LLM output."""
        # Strategy 1: Direct parse
        try:
            return json.loads(text)
        except Exception:
            pass

        # Strategy 2: Find JSON block in markdown fences
        fence_match = re.search(r"```(?:json)?\s*(\{.*?\}|\[.*?\])\s*```", text, re.DOTALL)
        if fence_match:
            try:
                return json.loads(fence_match.group(1))
            except Exception:
                pass

        # Strategy 3: Find first { or [ and extract
        for start_char, end_char in [('{', '}'), ('[', ']')]:
            idx = text.find(start_char)
            if idx >= 0:
                # Find matching close
                depth = 0
                for i, ch in enumerate(text[idx:], start=idx):
                    if ch == start_char:
                        depth += 1
                    elif ch == end_char:
                        depth -= 1
                        if depth == 0:
                            try:
                                return json.loads(text[idx:i + 1])
                            except Exception:
                                break

        logger.debug(f"Could not parse JSON from LLM output: {text[:200]}")
        return None
```

---

## 7. Embedding Engine — `backend/pipeline/embedding_engine.py`

```python
"""
Creates semantic embeddings for text chunks and concept definitions.
Uses all-MiniLM-L6-v2 (384-dim, 22MB, CPU-optimised).
Stores embeddings as BLOB in SQLite.
Provides cosine similarity search for RAG retrieval.
"""

import numpy as np
import asyncio
import logging
from pathlib import Path
from config import settings

logger = logging.getLogger("onebuk.embeddings")

MINILM_PATH = str(Path(settings.MODEL_PATH).parent / "minilm")

_embedding_model = None


def get_embedding_model():
    global _embedding_model
    if _embedding_model is None:
        from sentence_transformers import SentenceTransformer
        logger.info(f"Loading MiniLM from {MINILM_PATH}...")
        _embedding_model = SentenceTransformer(MINILM_PATH)
        logger.info("MiniLM loaded.")
    return _embedding_model


def embed_texts(texts: list[str]) -> np.ndarray:
    """Embed a batch of texts. Returns (N, 384) float32 array."""
    model = get_embedding_model()
    embeddings = model.encode(
        texts,
        batch_size=32,
        show_progress_bar=False,
        normalize_embeddings=True,   # L2-normalise → dot product == cosine sim
        convert_to_numpy=True,
    )
    return embeddings.astype(np.float32)


def embedding_to_blob(vec: np.ndarray) -> bytes:
    """Serialise numpy float32 array to bytes for SQLite BLOB."""
    return vec.astype(np.float32).tobytes()


def blob_to_embedding(blob: bytes) -> np.ndarray:
    """Deserialise SQLite BLOB to numpy float32 array."""
    return np.frombuffer(blob, dtype=np.float32)


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """Cosine similarity between two normalised vectors (dot product)."""
    return float(np.dot(a, b))


class EmbeddingEngine:
    """
    Manages embedding creation and vector search for book chunks and concepts.
    All operations are async — embedding runs in a thread pool.
    """

    EMBED_BATCH_SIZE = 64   # Embed this many texts per call to MiniLM

    async def embed_chunks(self, chunks, db, book_id: int, progress_callback=None):
        """
        Embed all text chunks for a book and store in book_chunks table.
        chunks: list of TextChunk objects already inserted into DB
        """
        texts = [c.content for c in chunks]
        total = len(texts)

        for batch_start in range(0, total, self.EMBED_BATCH_SIZE):
            batch_texts = texts[batch_start:batch_start + self.EMBED_BATCH_SIZE]

            # Embed in thread pool
            embeddings = await asyncio.to_thread(embed_texts, batch_texts)

            # Store to DB
            for i, (chunk, emb) in enumerate(
                zip(chunks[batch_start:batch_start + self.EMBED_BATCH_SIZE], embeddings)
            ):
                await db.execute(
                    """UPDATE book_chunks
                       SET embedding = ?, embedded_at = datetime('now')
                       WHERE book_id = ? AND chunk_index = ?""",
                    (embedding_to_blob(emb), book_id, chunk.chunk_index)
                )

            await db.commit()

            if progress_callback:
                done = min(batch_start + self.EMBED_BATCH_SIZE, total)
                # Embedding uses 75%→95% of progress
                pct = 75 + (done / total) * 20
                progress_callback(pct, f"Embedding chunks ({done}/{total})")

            await asyncio.sleep(0)   # yield

        logger.info(f"Embedded {total} chunks for book {book_id}")

    async def embed_concepts(self, concepts, db, book_id: int):
        """Embed concept definitions for semantic deduplication and graph search."""
        texts = [f"{c.label}: {c.definition}" for c in concepts]
        if not texts:
            return

        embeddings = await asyncio.to_thread(embed_texts, texts)
        for concept, emb in zip(concepts, embeddings):
            await db.execute(
                """UPDATE dynamic_nodes
                   SET embedding = ?
                   WHERE book_id = ? AND concept_id = ?""",
                (embedding_to_blob(emb), book_id, concept.concept_id)
            )
        await db.commit()
        logger.info(f"Embedded {len(concepts)} concepts for book {book_id}")

    async def semantic_search(
        self,
        query: str,
        db,
        book_ids: list[int] = None,
        top_k: int = 5,
        content_types: list[str] = None,
    ) -> list[dict]:
        """
        Find the top_k most semantically relevant chunks for a query.
        Returns list of {chunk_id, book_id, content, chapter, section, score}.
        """
        query_emb = await asyncio.to_thread(embed_texts, [query])
        query_vec = query_emb[0]

        # Load all embeddings from DB (SQLite is fast enough for <5000 chunks)
        sql = "SELECT id, book_id, chunk_index, content, chapter_title, section_title, embedding, content_type FROM book_chunks WHERE embedding IS NOT NULL"
        params = []
        if book_ids:
            placeholders = ",".join("?" * len(book_ids))
            sql += f" AND book_id IN ({placeholders})"
            params.extend(book_ids)
        if content_types:
            placeholders = ",".join("?" * len(content_types))
            sql += f" AND content_type IN ({placeholders})"
            params.extend(content_types)

        cursor = await db.execute(sql, params)
        rows = await cursor.fetchall()

        if not rows:
            return []

        # Compute cosine similarities in numpy (fast)
        blobs = [r["embedding"] for r in rows]
        matrix = np.vstack([blob_to_embedding(b) for b in blobs])   # (N, 384)
        scores = matrix @ query_vec   # dot product = cosine sim (L2-normalised)

        # Get top_k indices
        top_indices = np.argsort(scores)[::-1][:top_k]
        results = []
        for idx in top_indices:
            row = rows[idx]
            results.append({
                "chunk_id": row["id"],
                "book_id": row["book_id"],
                "content": row["content"],
                "chapter": row["chapter_title"],
                "section": row["section_title"],
                "score": float(scores[idx]),
                "content_type": row["content_type"],
            })

        return results

    async def find_duplicate_concepts(
        self,
        new_concept_label: str,
        new_concept_emb: np.ndarray,
        db,
        threshold: float = 0.88,
    ) -> Optional[str]:
        """
        Check if a concept with similar embedding already exists in dynamic_nodes.
        Returns existing concept_id if duplicate found, else None.
        Threshold 0.88 = very similar; 0.75 = broadly similar.
        """
        cursor = await db.execute(
            "SELECT concept_id, label, embedding FROM dynamic_nodes WHERE embedding IS NOT NULL"
        )
        rows = await cursor.fetchall()
        if not rows:
            return None

        matrix = np.vstack([blob_to_embedding(r["embedding"]) for r in rows])
        scores = matrix @ new_concept_emb
        best_idx = int(np.argmax(scores))
        best_score = float(scores[best_idx])

        if best_score >= threshold:
            return rows[best_idx]["concept_id"]
        return None
```

---

## 8. Graph Builder — `backend/pipeline/graph_builder.py`

```python
"""
Builds and merges the dynamic knowledge graph from extracted concepts.

Three steps:
1. Deduplicate new concepts against the static graph AND existing dynamic_nodes
   using embedding similarity (>0.88 = same concept)
2. Add non-duplicate concepts as new nodes in dynamic_nodes
3. Add edges, mapping both endpoints through the deduplication table
4. Merge everything into a unified graph view for the student-facing API
"""

import json
import asyncio
import logging
import networkx as nx
import numpy as np
from pathlib import Path
from config import settings
from pipeline.concept_extractor import ExtractionResult, ExtractedConcept
from pipeline.embedding_engine import EmbeddingEngine, embed_texts, embedding_to_blob, blob_to_embedding

logger = logging.getLogger("onebuk.graph_builder")


class GraphBuilder:
    """
    Merges LLM-extracted concepts into the knowledge graph.
    Handles deduplication, edge mapping, and persistence.
    """

    DEDUP_THRESHOLD = 0.88   # cosine similarity above which = same concept

    def __init__(self):
        self.embedding_engine = EmbeddingEngine()

        # Load static graph for deduplication against existing nodes
        with open(settings.GRAPH_PATH) as f:
            static_data = json.load(f)
        self.static_nodes = {n["id"]: n for n in static_data["nodes"]}
        self.static_edges = [(e["from"], e["to"]) for e in static_data["edges"]]

        # Embed static node labels + descriptions for dedup comparison
        self._static_embeddings: dict[str, np.ndarray] = {}

    async def _ensure_static_embeddings(self):
        """Lazily embed static nodes for deduplication."""
        if self._static_embeddings:
            return
        texts = [f"{n['label']}: {n['description']}" for n in self.static_nodes.values()]
        ids = list(self.static_nodes.keys())
        if not texts:
            return
        vecs = await asyncio.to_thread(embed_texts, texts)
        for node_id, vec in zip(ids, vecs):
            self._static_embeddings[node_id] = vec
        logger.info(f"Embedded {len(ids)} static nodes for deduplication.")

    async def _find_canonical_id(
        self,
        concept: ExtractedConcept,
        concept_emb: np.ndarray,
        db,
    ) -> str:
        """
        Return the canonical concept_id for this concept.
        If it matches an existing static or dynamic node → return that node's ID.
        Otherwise → return concept.concept_id (new node).
        """
        # Check static nodes first
        await self._ensure_static_embeddings()
        if self._static_embeddings:
            static_ids = list(self._static_embeddings.keys())
            static_matrix = np.vstack([self._static_embeddings[i] for i in static_ids])
            static_scores = static_matrix @ concept_emb
            best_idx = int(np.argmax(static_scores))
            if float(static_scores[best_idx]) >= self.DEDUP_THRESHOLD:
                matched = static_ids[best_idx]
                logger.debug(f"'{concept.label}' → static node '{matched}' (score {static_scores[best_idx]:.2f})")
                return matched

        # Check dynamic nodes
        duplicate = await self.embedding_engine.find_duplicate_concepts(
            concept.label, concept_emb, db, self.DEDUP_THRESHOLD
        )
        if duplicate:
            logger.debug(f"'{concept.label}' → dynamic node '{duplicate}'")
            return duplicate

        # Truly new concept
        return concept.concept_id

    async def build(
        self,
        book_id: int,
        extraction: ExtractionResult,
        db,
        progress_callback=None,
    ) -> dict:
        """
        Full pipeline:
        1. Embed all extracted concepts
        2. Deduplicate against static + existing dynamic nodes
        3. Insert new nodes into dynamic_nodes
        4. Insert edges into dynamic_edges
        5. Insert misconceptions
        6. Insert challenges
        7. Return summary stats
        """
        if progress_callback:
            progress_callback(88, "Building knowledge graph…")

        # ── Step 1: Embed all new concepts ───────────────────────────────
        concept_texts = [f"{c.label}: {c.definition}" for c in extraction.concepts]
        if not concept_texts:
            return self._empty_summary()

        concept_embs = await asyncio.to_thread(embed_texts, concept_texts)

        # ── Step 2: Deduplication pass ────────────────────────────────────
        # Build mapping: new concept_id → canonical_id
        id_map: dict[str, str] = {}
        new_concepts: list[tuple[ExtractedConcept, np.ndarray]] = []

        for concept, emb in zip(extraction.concepts, concept_embs):
            canonical = await self._find_canonical_id(concept, emb, db)
            id_map[concept.concept_id] = canonical
            if canonical == concept.concept_id:
                new_concepts.append((concept, emb))

        logger.info(
            f"Deduplication: {len(extraction.concepts)} extracted → "
            f"{len(new_concepts)} new, "
            f"{len(extraction.concepts) - len(new_concepts)} merged with existing"
        )

        # ── Step 3: Insert new nodes ──────────────────────────────────────
        for concept, emb in new_concepts:
            await db.execute("""
                INSERT OR IGNORE INTO dynamic_nodes
                    (book_id, concept_id, label, topic, subtopic, definition,
                     key_formula, difficulty, estimated_minutes, color, embedding)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                book_id, concept.concept_id, concept.label, concept.topic,
                concept.subtopic, concept.definition, concept.key_formula,
                concept.difficulty, concept.estimated_minutes, concept.color,
                embedding_to_blob(emb),
            ))

        # ── Step 4: Insert edges (using canonical IDs) ────────────────────
        edges_inserted = 0
        for edge in extraction.edges:
            from_id = id_map.get(edge.from_id, edge.from_id)
            to_id = id_map.get(edge.to_id, edge.to_id)
            if not from_id or not to_id or from_id == to_id:
                continue
            try:
                await db.execute("""
                    INSERT OR IGNORE INTO dynamic_edges
                        (book_id, from_id, to_id, edge_type, confidence)
                    VALUES (?, ?, ?, ?, ?)
                """, (book_id, from_id, to_id, edge.edge_type, edge.confidence))
                edges_inserted += 1
            except Exception as e:
                logger.debug(f"Edge insert skip: {e}")

        # ── Step 5: Misconceptions ────────────────────────────────────────
        for misc in extraction.misconceptions:
            await db.execute("""
                INSERT OR IGNORE INTO dynamic_misconceptions
                    (book_id, misconception_id, statement, correct_model, topic, severity)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                book_id, misc.misconception_id, misc.statement,
                misc.correct_model, misc.topic, misc.severity
            ))

        # ── Step 6: Challenges ────────────────────────────────────────────
        for ch in extraction.challenges:
            mapped_concept = id_map.get(ch.concept_id, ch.concept_id)
            await db.execute("""
                INSERT OR IGNORE INTO dynamic_challenges
                    (book_id, challenge_id, concept_id, question, answer,
                     answer_unit, explanation, difficulty, challenge_type)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                book_id, ch.challenge_id, mapped_concept, ch.question,
                ch.answer, ch.answer_unit, ch.explanation,
                ch.difficulty, ch.challenge_type
            ))

        await db.commit()

        # ── Step 7: Update book stats ─────────────────────────────────────
        cursor = await db.execute(
            "SELECT COUNT(*) as n FROM dynamic_nodes WHERE book_id = ?", (book_id,)
        )
        row = await cursor.fetchone()
        total_concepts = row["n"] if row else 0

        await db.execute("""
            UPDATE book_sources
            SET total_concepts = ?, status = 'complete', completed_at = datetime('now')
            WHERE id = ?
        """, (total_concepts, book_id))
        await db.commit()

        if progress_callback:
            progress_callback(100, "Complete!")

        return {
            "new_concepts": len(new_concepts),
            "merged_concepts": len(extraction.concepts) - len(new_concepts),
            "edges_added": edges_inserted,
            "misconceptions_added": len(extraction.misconceptions),
            "challenges_added": len(extraction.challenges),
            "total_book_concepts": total_concepts,
        }

    def _empty_summary(self):
        return {
            "new_concepts": 0, "merged_concepts": 0,
            "edges_added": 0, "misconceptions_added": 0,
            "challenges_added": 0, "total_book_concepts": 0,
        }

    async def get_unified_graph(self, db, student_mastery: dict) -> dict:
        """
        Returns the full merged graph: static nodes + all dynamic nodes from
        all completed books, with student mastery overlaid.
        Used by /api/graph/ to serve the concept graph navigator.
        """
        # Load static graph
        with open(settings.GRAPH_PATH) as f:
            static_data = json.load(f)

        nodes_by_id = {n["id"]: {**n, "source": "static"} for n in static_data["nodes"]}
        edges_set = set((e["from"], e["to"]) for e in static_data["edges"])
        edges_list = list(static_data["edges"])

        # Load all dynamic nodes from completed books
        cursor = await db.execute("""
            SELECT dn.concept_id, dn.label, dn.topic, dn.subtopic, dn.definition,
                   dn.key_formula, dn.difficulty, dn.estimated_minutes, dn.color,
                   bs.title as book_title
            FROM dynamic_nodes dn
            JOIN book_sources bs ON dn.book_id = bs.id
            WHERE bs.status = 'complete'
            ORDER BY dn.difficulty
        """)
        dyn_nodes = await cursor.fetchall()

        for n in dyn_nodes:
            nid = n["concept_id"]
            if nid not in nodes_by_id:
                nodes_by_id[nid] = {
                    "id": nid,
                    "label": n["label"],
                    "topic": n["topic"] or "general",
                    "description": n["definition"] or "",
                    "difficulty": n["difficulty"],
                    "estimated_minutes": n["estimated_minutes"],
                    "simulation": None,
                    "color": n["color"],
                    "source": "dynamic",
                    "book_title": n["book_title"],
                    "key_formula": n["key_formula"],
                }

        # Load dynamic edges
        cursor = await db.execute("""
            SELECT de.from_id, de.to_id, de.edge_type
            FROM dynamic_edges de
            JOIN book_sources bs ON de.book_id = bs.id
            WHERE bs.status = 'complete'
        """)
        dyn_edges = await cursor.fetchall()

        for e in dyn_edges:
            key = (e["from_id"], e["to_id"])
            if key not in edges_set and e["from_id"] in nodes_by_id and e["to_id"] in nodes_by_id:
                edges_set.add(key)
                edges_list.append({"from": e["from_id"], "to": e["to_id"]})

        # Build NetworkX for unlock computation
        G = nx.DiGraph()
        for nid in nodes_by_id:
            G.add_node(nid)
        for e in edges_list:
            if e["from"] in G and e["to"] in G:
                G.add_edge(e["from"], e["to"])

        # Overlay mastery + unlock status
        result_nodes = []
        for nid, node in nodes_by_id.items():
            prereqs = list(G.predecessors(nid))
            unlocked = not prereqs or all(
                student_mastery.get(p, 0.0) >= 0.6 for p in prereqs
            )
            mastery = student_mastery.get(nid, 0.0)
            result_nodes.append({
                **node,
                "mastery": mastery,
                "unlocked": unlocked,
                "mastered": mastery >= 0.8,
            })

        result_edges = [{"source": e["from"], "target": e["to"]} for e in edges_list]
        return {"nodes": result_nodes, "edges": result_edges}
```

---

## 9. Ingest Orchestrator — `backend/pipeline/ingest_orchestrator.py`

```python
"""
End-to-end pipeline coordinator.
Called from the API route — runs the full pipeline as a background task:
  PDF extract → chunk → LLM extract → embed chunks → embed concepts → build graph
"""

import asyncio
import logging
import aiosqlite
from config import settings
from pipeline.pdf_processor import PDFProcessor
from pipeline.concept_extractor import ConceptExtractor
from pipeline.embedding_engine import EmbeddingEngine
from pipeline.graph_builder import GraphBuilder

logger = logging.getLogger("onebuk.ingest")


class IngestOrchestrator:

    def __init__(self):
        self.concept_extractor = ConceptExtractor()
        self.embedding_engine = EmbeddingEngine()
        self.graph_builder = GraphBuilder()

    async def run(self, book_id: int, pdf_path: str, job_id: int):
        """
        Full pipeline. Runs entirely in the background.
        Updates ingest_jobs and book_sources tables throughout.
        """
        async with aiosqlite.connect(settings.DATABASE_PATH) as db:
            db.row_factory = aiosqlite.Row
            await db.execute("PRAGMA journal_mode=WAL")

            async def update_progress(pct: float, step: str):
                logger.info(f"[Job {job_id}] {pct:.0f}% — {step}")
                await db.execute("""
                    UPDATE ingest_jobs
                    SET progress_pct = ?, current_step = ?, status = 'running',
                        started_at = COALESCE(started_at, datetime('now'))
                    WHERE id = ?
                """, (pct, step, job_id))
                await db.execute("""
                    UPDATE book_sources SET status = ? WHERE id = ?
                """, (self._step_to_status(step), book_id))
                await db.commit()

            try:
                # ── Phase 1: Extract PDF text ─────────────────────────────
                await update_progress(0, "Reading PDF…")
                processor = PDFProcessor(pdf_path)
                chunks, metadata = await asyncio.to_thread(
                    processor.extract,
                    lambda pct, msg: asyncio.ensure_future(update_progress(pct, msg))
                )
                processor.close()

                # Update book metadata
                await db.execute("""
                    UPDATE book_sources
                    SET title = ?, author = ?, total_pages = ?, total_chunks = ?
                    WHERE id = ?
                """, (metadata["title"], metadata["author"],
                      metadata["total_pages"], len(chunks), book_id))

                # ── Phase 2: Insert chunks into DB ────────────────────────
                await update_progress(20, "Storing text chunks…")
                for chunk in chunks:
                    await db.execute("""
                        INSERT OR IGNORE INTO book_chunks
                            (book_id, chunk_index, chapter_title, section_title,
                             page_number, content, content_type)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (
                        book_id, chunk.chunk_index,
                        chunk.chapter_title, chunk.section_title,
                        chunk.page_number, chunk.content, chunk.content_type,
                    ))
                await db.commit()

                # ── Phase 3: LLM concept extraction ──────────────────────
                await update_progress(22, "Extracting concepts with Gemma 3 1B…")
                extraction = await self.concept_extractor.extract_from_chunks(
                    chunks,
                    progress_callback=lambda pct, msg: asyncio.ensure_future(
                        update_progress(pct, msg)
                    ),
                )

                # ── Phase 4: Embed chunks ─────────────────────────────────
                await update_progress(75, "Embedding text chunks…")
                await self.embedding_engine.embed_chunks(
                    chunks, db, book_id,
                    progress_callback=lambda pct, msg: asyncio.ensure_future(
                        update_progress(pct, msg)
                    ),
                )

                # ── Phase 5: Build graph ──────────────────────────────────
                await update_progress(88, "Building knowledge graph…")
                summary = await self.graph_builder.build(
                    book_id, extraction, db,
                    progress_callback=lambda pct, msg: asyncio.ensure_future(
                        update_progress(pct, msg)
                    ),
                )

                # ── Complete ──────────────────────────────────────────────
                await db.execute("""
                    UPDATE ingest_jobs
                    SET status = 'complete', progress_pct = 100,
                        current_step = 'Complete',
                        completed_at = datetime('now')
                    WHERE id = ?
                """, (job_id,))
                await db.commit()

                logger.info(f"[Job {job_id}] COMPLETE — {summary}")
                return summary

            except Exception as e:
                logger.exception(f"[Job {job_id}] FAILED: {e}")
                await db.execute("""
                    UPDATE ingest_jobs
                    SET status = 'failed', error = ?, current_step = 'Error'
                    WHERE id = ?
                """, (str(e), job_id))
                await db.execute("""
                    UPDATE book_sources
                    SET status = 'failed', error_message = ?
                    WHERE id = ?
                """, (str(e), book_id))
                await db.commit()
                raise

    @staticmethod
    def _step_to_status(step: str) -> str:
        if "Reading" in step or "Storing" in step:
            return "extracting"
        if "Extracting" in step:
            return "extracting"
        if "Embedding" in step:
            return "embedding"
        if "Building" in step:
            return "building_graph"
        return "processing"
```

---

## 10. API Routes — `backend/routes/ingest.py`

```python
"""
PDF ingestion API routes.

POST /api/ingest/upload          — upload a PDF, start background job
GET  /api/ingest/status/{job_id} — poll job progress
GET  /api/ingest/status/{job_id}/stream — SSE progress stream
GET  /api/ingest/books           — list all ingested books
DELETE /api/ingest/books/{book_id} — remove a book and its data
GET  /api/ingest/rag             — semantic search across all book chunks
GET  /api/ingest/books/{book_id}/graph — preview graph from a specific book
"""

import asyncio
import json
import os
import aiosqlite
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from database import get_db
from routes.auth import get_current_student
from pipeline.ingest_orchestrator import IngestOrchestrator
from pipeline.embedding_engine import EmbeddingEngine
from config import settings

router = APIRouter(prefix="/api/ingest", tags=["ingest"])

UPLOAD_DIR = Path(settings.DATABASE_PATH).parent / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

orchestrator = IngestOrchestrator()
embedding_engine = EmbeddingEngine()

# Track running background tasks to prevent GC
_running_tasks: set = set()


# ─── Upload ──────────────────────────────────────────────────────────────────

@router.post("/upload")
async def upload_pdf(
    file: UploadFile = File(...),
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db),
):
    """
    Accept a PDF upload, create DB records, start background ingestion job.
    Returns immediately with job_id — client polls /status/{job_id} for progress.
    """
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted.")

    # Save file to disk
    safe_name = "".join(c for c in file.filename if c.isalnum() or c in "._- ")
    pdf_path = UPLOAD_DIR / f"{student_id}_{safe_name}"
    content = await file.read()

    if len(content) > 200 * 1024 * 1024:  # 200MB limit
        raise HTTPException(status_code=413, detail="PDF too large. Max 200MB.")

    with open(pdf_path, "wb") as f:
        f.write(content)

    # Create book record
    cursor = await db.execute("""
        INSERT INTO book_sources (filename, uploaded_by)
        VALUES (?, ?)
    """, (file.filename, student_id))
    book_id = cursor.lastrowid

    # Create job record
    cursor = await db.execute("""
        INSERT INTO ingest_jobs (book_id) VALUES (?)
    """, (book_id,))
    job_id = cursor.lastrowid
    await db.commit()

    # Launch background pipeline (asyncio.create_task keeps it alive)
    task = asyncio.create_task(
        orchestrator.run(book_id, str(pdf_path), job_id)
    )
    _running_tasks.add(task)
    task.add_done_callback(_running_tasks.discard)

    return {
        "book_id": book_id,
        "job_id": job_id,
        "filename": file.filename,
        "message": "Ingestion started. Poll /api/ingest/status/{job_id} for progress.",
    }


# ─── Status polling ───────────────────────────────────────────────────────────

@router.get("/status/{job_id}")
async def get_job_status(
    job_id: int,
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db),
):
    cursor = await db.execute("""
        SELECT j.*, b.filename, b.title, b.total_pages, b.total_chunks,
               b.total_concepts, b.status as book_status
        FROM ingest_jobs j
        JOIN book_sources b ON j.book_id = b.id
        WHERE j.id = ?
    """, (job_id,))
    row = await cursor.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Job not found")

    return {
        "job_id": job_id,
        "book_id": row["book_id"],
        "status": row["status"],
        "progress_pct": row["progress_pct"],
        "current_step": row["current_step"],
        "error": row["error"],
        "book": {
            "filename": row["filename"],
            "title": row["title"],
            "total_pages": row["total_pages"],
            "total_chunks": row["total_chunks"],
            "total_concepts": row["total_concepts"],
            "status": row["book_status"],
        },
        "started_at": row["started_at"],
        "completed_at": row["completed_at"],
    }


@router.get("/status/{job_id}/stream")
async def stream_job_progress(
    job_id: int,
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db),
):
    """SSE endpoint — streams progress updates every 2 seconds until job completes."""

    async def event_generator():
        while True:
            cursor = await db.execute(
                "SELECT status, progress_pct, current_step, error FROM ingest_jobs WHERE id = ?",
                (job_id,)
            )
            row = await cursor.fetchone()
            if not row:
                yield f"data: {json.dumps({'error': 'Job not found'})}\n\n"
                break

            data = {
                "status": row["status"],
                "progress_pct": row["progress_pct"],
                "current_step": row["current_step"],
                "error": row["error"],
            }
            yield f"data: {json.dumps(data)}\n\n"

            if row["status"] in ("complete", "failed"):
                break

            await asyncio.sleep(2)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


# ─── Book management ──────────────────────────────────────────────────────────

@router.get("/books")
async def list_books(
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db),
):
    cursor = await db.execute("""
        SELECT b.*, j.progress_pct, j.current_step, j.status as job_status
        FROM book_sources b
        LEFT JOIN ingest_jobs j ON j.book_id = b.id
        ORDER BY b.uploaded_at DESC
    """)
    rows = await cursor.fetchall()
    return {"books": [dict(r) for r in rows]}


@router.delete("/books/{book_id}")
async def delete_book(
    book_id: int,
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db),
):
    # Delete all related data
    for table in ("book_chunks", "dynamic_nodes", "dynamic_edges",
                  "dynamic_misconceptions", "dynamic_challenges", "ingest_jobs"):
        await db.execute(f"DELETE FROM {table} WHERE book_id = ?", (book_id,))
    await db.execute("DELETE FROM book_sources WHERE id = ?", (book_id,))
    await db.commit()
    return {"message": f"Book {book_id} and all extracted data deleted."}


@router.get("/books/{book_id}/graph")
async def book_graph_preview(
    book_id: int,
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db),
):
    """Returns the concept graph extracted from a specific book."""
    cursor = await db.execute(
        "SELECT * FROM dynamic_nodes WHERE book_id = ? ORDER BY difficulty",
        (book_id,)
    )
    nodes = [dict(r) for r in await cursor.fetchall()]

    cursor = await db.execute(
        "SELECT from_id, to_id, edge_type FROM dynamic_edges WHERE book_id = ?",
        (book_id,)
    )
    edges = [{"source": r["from_id"], "target": r["to_id"]} for r in await cursor.fetchall()]

    return {
        "book_id": book_id,
        "total_nodes": len(nodes),
        "total_edges": len(edges),
        "nodes": nodes,
        "edges": edges,
    }


# ─── RAG search ───────────────────────────────────────────────────────────────

@router.get("/rag")
async def rag_search(
    query: str = Query(..., min_length=3),
    top_k: int = Query(5, ge=1, le=20),
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db),
):
    """
    Semantic search across all ingested book chunks.
    Used by the Learner Narrative context composer.
    """
    results = await embedding_engine.semantic_search(
        query=query,
        db=db,
        top_k=top_k,
    )
    return {"query": query, "results": results}
```

Add to `backend/main.py`:

```python
from routes.ingest import router as ingest_router
app.include_router(ingest_router)
```

---

## 11. Updated Graph Route — Merge Static + Dynamic

Replace `backend/routes/graph.py` GET `/` with:

```python
from pipeline.graph_builder import GraphBuilder
_graph_builder = GraphBuilder()

@router.get("/")
async def get_graph(
    student_id: int = Depends(get_current_student),
    db: aiosqlite.Connection = Depends(get_db),
):
    mastery = await get_student_mastery(student_id, db)
    # Check if any books are ingested
    cursor = await db.execute(
        "SELECT COUNT(*) as n FROM book_sources WHERE status = 'complete'"
    )
    row = await cursor.fetchone()
    has_dynamic = row["n"] > 0 if row else False

    if has_dynamic:
        # Use unified graph builder (static + all dynamic nodes)
        graph_data = await _graph_builder.get_unified_graph(db, mastery)
    else:
        # Fall back to static graph only
        from models.concept_graph import ConceptGraph
        static_graph = ConceptGraph()
        graph_data = static_graph.get_graph_for_student(mastery)

    from models.concept_graph import ConceptGraph
    static_graph = ConceptGraph()
    recommended = static_graph.get_recommended_next(mastery)
    return {**graph_data, "recommended": recommended}
```

---

## 12. Updated RAG Context Composer Integration

When the Learner Narrative system (from the tutoring engine redesign) calls the context
composer, it should pull textbook passages from the RAG index. Add to
`backend/engine/context_composer.py`:

```python
async def get_rag_context(self, focus_text: str, db, top_k: int = 3) -> str:
    """
    Retrieve the most semantically relevant textbook passages for the
    current focus of the tutoring conversation.
    Falls back to empty string if no books are ingested.
    """
    from pipeline.embedding_engine import EmbeddingEngine
    emb_engine = EmbeddingEngine()

    results = await emb_engine.semantic_search(
        query=focus_text,
        db=db,
        top_k=top_k,
        content_types=["text", "definition", "example"],
    )

    if not results:
        return ""

    parts = []
    for r in results:
        source = f"[{r['chapter']} › {r['section']} · p.{r.get('page', '?')}]"
        parts.append(f"{source}\n{r['content']}")

    return "\n\n---\n\n".join(parts)
```

---

## 13. Frontend — Ingest Page

### `frontend/src/pages/IngestPage.jsx`

```jsx
import React, { useState, useRef, useEffect, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import api from '../api/client'

const STEPS = [
  { key: 'reading',    label: 'Reading PDF',          icon: '📄', range: [0, 20] },
  { key: 'extracting', label: 'Extracting concepts',   icon: '🧠', range: [20, 75] },
  { key: 'embedding',  label: 'Creating embeddings',   icon: '🔢', range: [75, 95] },
  { key: 'building',   label: 'Building graph',        icon: '🕸️', range: [95, 100] },
]

export default function IngestPage() {
  const [books, setBooks] = useState([])
  const [dragging, setDragging] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [activeJob, setActiveJob] = useState(null)       // {job_id, filename, progress, step, status}
  const [error, setError] = useState('')
  const fileRef = useRef()
  const eventSourceRef = useRef()
  const navigate = useNavigate()

  // Load existing books on mount
  useEffect(() => {
    api.get('/ingest/books').then(res => setBooks(res.data.books || []))
  }, [])

  const handleFile = useCallback(async (file) => {
    if (!file?.name.toLowerCase().endsWith('.pdf')) {
      setError('Please upload a PDF file.')
      return
    }
    setError('')
    setUploading(true)

    const formData = new FormData()
    formData.append('file', file)

    try {
      const res = await fetch('/api/ingest/upload', {
        method: 'POST',
        headers: { Authorization: `Bearer ${localStorage.getItem('onebuk_token')}` },
        body: formData,
      })
      const data = await res.json()
      if (!res.ok) throw new Error(data.detail || 'Upload failed')

      setActiveJob({
        job_id: data.job_id,
        book_id: data.book_id,
        filename: data.filename,
        progress: 0,
        step: 'Starting…',
        status: 'queued',
      })
      startProgressStream(data.job_id)
    } catch (e) {
      setError(e.message)
    } finally {
      setUploading(false)
    }
  }, [])

  const startProgressStream = (jobId) => {
    if (eventSourceRef.current) eventSourceRef.current.close()

    const token = localStorage.getItem('onebuk_token')
    const url = `/api/ingest/status/${jobId}/stream`

    // Use fetch-based SSE (EventSource doesn't support Authorization header)
    let done = false
    const readStream = async () => {
      const response = await fetch(url, {
        headers: { Authorization: `Bearer ${token}` }
      })
      const reader = response.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''

      while (!done) {
        const { value, done: streamDone } = await reader.read()
        if (streamDone) break
        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop() || ''
        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const data = JSON.parse(line.slice(6))
              setActiveJob(prev => prev ? {
                ...prev,
                progress: data.progress_pct || prev.progress,
                step: data.current_step || prev.step,
                status: data.status || prev.status,
                error: data.error,
              } : prev)
              if (data.status === 'complete' || data.status === 'failed') {
                done = true
                // Refresh book list
                api.get('/ingest/books').then(r => setBooks(r.data.books || []))
                break
              }
            } catch {}
          }
        }
      }
    }
    readStream().catch(console.error)
  }

  const deleteBook = async (bookId) => {
    await api.delete(`/ingest/books/${bookId}`)
    setBooks(prev => prev.filter(b => b.id !== bookId))
  }

  const currentStepIndex = activeJob
    ? STEPS.findIndex(s => activeJob.progress >= s.range[0] && activeJob.progress < s.range[1])
    : -1

  return (
    <div className="min-h-screen bg-[#0f0f1a]">
      {/* Header */}
      <div className="flex items-center gap-4 px-6 py-4 border-b border-slate-800">
        <button onClick={() => navigate('/graph')} className="text-slate-500 hover:text-white transition">
          ← Graph
        </button>
        <h1 className="text-white font-semibold">Upload Textbook</h1>
      </div>

      <div className="max-w-2xl mx-auto px-6 py-8 space-y-8">

        {/* Explainer */}
        <div className="bg-indigo-900/20 border border-indigo-800/40 rounded-2xl p-5">
          <h2 className="text-indigo-300 font-medium mb-2">How this works</h2>
          <p className="text-slate-400 text-sm leading-relaxed">
            Upload any physics textbook PDF. OneBuk reads every page, extracts all
            physics concepts using Gemma 3 1B, and automatically builds a detailed
            knowledge graph. The AI tutor will then ground its explanations in your
            actual textbook. Processing takes <strong className="text-white">5–30 minutes</strong> depending
            on the book's size.
          </p>
        </div>

        {/* Drop zone */}
        <div
          onDragOver={e => { e.preventDefault(); setDragging(true) }}
          onDragLeave={() => setDragging(false)}
          onDrop={e => { e.preventDefault(); setDragging(false); handleFile(e.dataTransfer.files[0]) }}
          onClick={() => fileRef.current?.click()}
          className={`border-2 border-dashed rounded-2xl p-12 text-center cursor-pointer transition-all ${
            dragging
              ? 'border-indigo-500 bg-indigo-900/20'
              : 'border-slate-700 hover:border-slate-500 hover:bg-slate-800/20'
          }`}
        >
          <input
            ref={fileRef}
            type="file"
            accept=".pdf"
            className="hidden"
            onChange={e => handleFile(e.target.files[0])}
          />
          <div className="text-4xl mb-3">{uploading ? '⏳' : '📚'}</div>
          <p className="text-white font-medium mb-1">
            {uploading ? 'Uploading…' : 'Drop your textbook PDF here'}
          </p>
          <p className="text-slate-500 text-sm">or click to browse · Max 200MB</p>
        </div>

        {error && (
          <div className="bg-red-900/20 border border-red-800/50 rounded-xl p-4 text-red-400 text-sm">
            {error}
          </div>
        )}

        {/* Active job progress */}
        {activeJob && (
          <div className="bg-[#1a1a2e] rounded-2xl p-6">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h3 className="text-white font-medium text-sm truncate max-w-xs">
                  {activeJob.filename}
                </h3>
                <p className="text-slate-500 text-xs mt-0.5">
                  {activeJob.status === 'complete' ? '✓ Complete!' :
                   activeJob.status === 'failed' ? '✗ Failed' :
                   activeJob.step || 'Processing…'}
                </p>
              </div>
              <span className={`text-sm font-semibold ${
                activeJob.status === 'complete' ? 'text-green-400' :
                activeJob.status === 'failed' ? 'text-red-400' : 'text-indigo-400'
              }`}>
                {Math.round(activeJob.progress || 0)}%
              </span>
            </div>

            {/* Overall progress bar */}
            <div className="h-2 bg-slate-800 rounded-full overflow-hidden mb-5">
              <div
                className={`h-2 rounded-full transition-all duration-500 ${
                  activeJob.status === 'complete' ? 'bg-green-500' :
                  activeJob.status === 'failed' ? 'bg-red-500' : 'bg-indigo-500'
                }`}
                style={{ width: `${activeJob.progress || 0}%` }}
              />
            </div>

            {/* Step indicators */}
            <div className="grid grid-cols-4 gap-2">
              {STEPS.map((step, i) => {
                const done = activeJob.progress >= step.range[1]
                const active = activeJob.progress >= step.range[0] && activeJob.progress < step.range[1]
                return (
                  <div key={step.key} className={`text-center p-2 rounded-xl border transition-all ${
                    done ? 'border-green-800/50 bg-green-900/10' :
                    active ? 'border-indigo-600/50 bg-indigo-900/20' :
                    'border-slate-800 bg-transparent'
                  }`}>
                    <div className="text-lg mb-1">{done ? '✓' : step.icon}</div>
                    <p className={`text-xs leading-tight ${
                      done ? 'text-green-400' : active ? 'text-indigo-300' : 'text-slate-600'
                    }`}>
                      {step.label}
                    </p>
                  </div>
                )
              })}
            </div>

            {activeJob.status === 'complete' && (
              <button
                onClick={() => navigate('/graph')}
                className="w-full mt-4 bg-indigo-600 hover:bg-indigo-500 text-white py-2.5 rounded-xl text-sm font-medium transition"
              >
                Explore the new graph →
              </button>
            )}
          </div>
        )}

        {/* Ingested books list */}
        {books.length > 0 && (
          <div>
            <h2 className="text-white font-semibold mb-4">Ingested Books</h2>
            <div className="space-y-3">
              {books.map(book => (
                <div key={book.id} className="bg-[#1a1a2e] rounded-xl p-4 flex items-center gap-4">
                  <div className="text-2xl">📗</div>
                  <div className="flex-1 min-w-0">
                    <p className="text-white font-medium text-sm truncate">
                      {book.title || book.filename}
                    </p>
                    <p className="text-slate-500 text-xs mt-0.5">
                      {book.total_pages} pages · {book.total_concepts} concepts · {book.total_chunks} chunks
                    </p>
                    <div className="flex items-center gap-2 mt-1">
                      <span className={`text-xs px-2 py-0.5 rounded-full ${
                        book.status === 'complete' ? 'bg-green-900/30 text-green-400' :
                        book.status === 'failed' ? 'bg-red-900/30 text-red-400' :
                        'bg-amber-900/30 text-amber-400'
                      }`}>
                        {book.status}
                      </span>
                      {book.progress_pct < 100 && book.status !== 'complete' && (
                        <span className="text-xs text-slate-500">
                          {Math.round(book.progress_pct)}% · {book.current_step}
                        </span>
                      )}
                    </div>
                  </div>
                  <button
                    onClick={() => deleteBook(book.id)}
                    className="text-slate-600 hover:text-red-400 transition text-sm px-2 py-1 rounded-lg"
                  >
                    Remove
                  </button>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Performance note */}
        <div className="bg-slate-800/30 rounded-xl p-4 text-xs text-slate-500 leading-relaxed">
          <strong className="text-slate-400">Processing time estimate (Raspberry Pi 4):</strong><br />
          100-page book → ~10 min · 300-page book → ~25 min · 500-page book → ~45 min<br />
          Gemma 3 1B processes one section at a time. The Pi stays cool and responsive.
          You can navigate the rest of OneBuk while processing runs in the background.
        </div>
      </div>
    </div>
  )
}
```

Add to `App.jsx`:

```jsx
import IngestPage from './pages/IngestPage'
// Inside Routes:
<Route path="/ingest" element={
  <PrivateRoute><IngestPage /></PrivateRoute>
} />
```

Add link to GraphPage header:

```jsx
<button onClick={() => navigate('/ingest')} className="text-sm text-slate-500 hover:text-white transition">
  + Upload Book
</button>
```

---

## 14. Configuration Additions

### Addition to `backend/config.py`

```python
    # PDF Ingestion
    UPLOAD_DIR: str = str(BASE_DIR / "uploads")
    MAX_PDF_SIZE_MB: int = 200
    MINILM_PATH: str = str(BASE_DIR / "models_cache" / "minilm")

    # Extraction tuning
    CONCEPT_EXTRACTION_BATCH_SIZE: int = 1    # chunks per LLM call (1 = safest on Pi)
    DEDUP_THRESHOLD: float = 0.88             # cosine sim for concept deduplication
    MIN_CHUNK_WORDS: int = 60
    MAX_CHUNK_WORDS: int = 350
```

---

## 15. Implementation Order for Claude Code

```
Step 1:  Add new dependencies to backend/requirements.txt
Step 2:  Add embed model download to scripts/setup.sh
Step 3:  Add PyTorch CPU install to scripts/setup.sh
Step 4:  Add new tables to backend/database.py (inside init_db())
Step 5:  Create backend/pipeline/__init__.py  (empty)
Step 6:  Create backend/pipeline/pdf_processor.py
Step 7:  Create backend/pipeline/concept_extractor.py
Step 8:  Create backend/pipeline/embedding_engine.py
Step 9:  Create backend/pipeline/graph_builder.py
Step 10: Create backend/pipeline/ingest_orchestrator.py
Step 11: Create backend/routes/ingest.py
Step 12: Add router to backend/main.py
Step 13: Update backend/routes/graph.py GET / (merge static + dynamic)
Step 14: Create frontend/src/pages/IngestPage.jsx
Step 15: Update frontend/src/App.jsx (add IngestPage route)
Step 16: Update frontend/src/pages/GraphPage.jsx (add Upload Book button)
Step 17: Run: pip install -r requirements.txt (in venv, with cmake flags for llama-cpp)
Step 18: Run: python3 -c "from database import init_db; import asyncio; asyncio.run(init_db())"
Step 19: Rebuild frontend: bash scripts/build_frontend.sh
Step 20: Restart backend: sudo systemctl restart onebuk-backend
Step 21: Test: upload a 10-page physics PDF, watch progress stream
```

---

## 16. Testing the Pipeline

```bash
# Test 1: PDF extraction alone (no LLM needed)
cd /home/pi/onebuk/backend
source venv/bin/activate
python3 -c "
from pipeline.pdf_processor import PDFProcessor
p = PDFProcessor('/path/to/test.pdf')
chunks, meta = p.extract()
p.close()
print(f'Title: {meta[\"title\"]}')
print(f'Pages: {meta[\"total_pages\"]}')
print(f'Chunks: {len(chunks)}')
print(f'Sample chunk: {chunks[5].content[:200]}')
"

# Test 2: Concept extraction from a single chunk
python3 -c "
import asyncio
from pipeline.pdf_processor import TextChunk
from pipeline.concept_extractor import ConceptExtractor
e = ConceptExtractor()
chunk = TextChunk(0, 'Chapter 3', 'Newton\'s Laws', 45,
    'Newton\'s Second Law states that the net force on an object equals the product of its mass and acceleration. F = ma. This means that a larger force produces greater acceleration, and a greater mass requires more force to achieve the same acceleration.', 'text', 50)
result = asyncio.run(e._extract_from_chunk(chunk))
print(f'Concepts: {[(c.label, c.difficulty) for c in result.concepts]}')
print(f'Edges: {[(e.from_id, e.to_id) for e in result.edges]}')
"

# Test 3: Embedding search
python3 -c "
import asyncio, aiosqlite
from pipeline.embedding_engine import EmbeddingEngine
async def test():
    e = EmbeddingEngine()
    async with aiosqlite.connect('onebuk.db') as db:
        db.row_factory = aiosqlite.Row
        results = await e.semantic_search('what is force and acceleration', db, top_k=3)
        for r in results:
            print(r['section'], '|', r['score']:.3f, '|', r['content'][:80])
asyncio.run(test())
"

# Test 4: Full upload via curl
TOKEN="your-token"
curl -X POST http://localhost:8000/api/ingest/upload \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@/path/to/physics_textbook.pdf"
# → Returns {book_id, job_id}

# Test 5: Poll progress
JOB_ID=1
curl http://localhost:8000/api/ingest/status/$JOB_ID \
  -H "Authorization: Bearer $TOKEN" | python3 -m json.tool
```

---

## 17. Performance Profile on Raspberry Pi 4

| Stage | 100-page book | 300-page book | 500-page book |
|-------|--------------|--------------|--------------|
| PDF text extraction | ~5 sec | ~15 sec | ~25 sec |
| LLM concept extraction | ~6 min | ~18 min | ~30 min |
| MiniLM chunk embedding | ~45 sec | ~2.5 min | ~4 min |
| Graph build + dedup | ~20 sec | ~45 sec | ~90 sec |
| **Total** | **~8 min** | **~22 min** | **~36 min** |

**Memory during extraction:**
- Gemma 3 1B loaded: ~950MB
- MiniLM: ~180MB
- Python + SQLite: ~120MB
- Total peak: ~1.35GB (safe on 8GB Pi)

**Note:** Gemma 3 1B and MiniLM are both resident in memory simultaneously during the
embedding phase. If memory pressure is high, load/unload them sequentially.
Add to `ingest_orchestrator.py` before embedding:

```python
# Optional: unload Gemma before loading MiniLM if memory is tight
# (adds ~30s reload time later but frees ~950MB during embedding)
import gc
global _llm_instance
_llm_instance = None
gc.collect()
```

---

*OneBuk PDF-to-Knowledge-Graph Pipeline — COMPLETE.*
*7 new Python files · 1 new React page · 7 new database tables*
*Fully offline · Raspberry Pi 4 8GB · Gemma 3 1B + MiniLM-L6-v2*
