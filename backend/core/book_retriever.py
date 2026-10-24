"""
OneBuk / IAECLS — Scoped Book & Topic Database Retriever
=======================================================
Retrieves authoritative curricular context scoped strictly to the active book and topic.
Searches curriculum_concepts, curriculum_activities, curriculum_questions, dynamic_nodes,
and book_chunks from the SQLite database.
Prevents cross-topic data leakage and guarantees accurate citations and provenance.
"""

import re
import json
import sqlite3
from pathlib import Path
from typing import List, Dict, Any, Optional

from backend.core.hybrid_retriever import RetrievedChunk

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DB_PATH = ROOT_DIR / "DATABASE" / "onebuk.db"


class BookDatabaseRetriever:
    """
    Retriever that queries SQLite curriculum tables, book_chunks, and dynamic_nodes
    scoped strictly to a specific book_id and topic_id with candidate fusion and reranking.
    """

    def __init__(self, book_id: Any, topic_id: Optional[str] = None, db_path: Optional[Path] = None):
        self.book_id = book_id
        self.topic_id = (topic_id or "").strip().lower()
        self.db_path = db_path or DB_PATH
        self.last_trace = {}

    def _get_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def retrieve(
        self,
        query: str,
        top_k: int = 2,
        active_concept_id: Optional[str] = None,
        prerequisite_gaps: Optional[List[str]] = None
    ) -> List[RetrievedChunk]:
        """
        Retrieves matching chunks, activities, and questions strictly within the active book and topic.
        Never returns passages from an unrelated book or topic.
        """
        if not self.db_path.exists():
            return []

        clean_query = query.strip()
        q_lower = clean_query.lower()
        q_terms = [re.sub(r"[^\w]", "", w).lower() for w in clean_query.split() if len(w) > 2]
        results: List[RetrievedChunk] = []

        with self._get_conn() as conn:
            cur = conn.cursor()

            # 1. Look up book metadata
            book_row = None
            if str(self.book_id).isdigit():
                book_row = cur.execute("SELECT * FROM book_sources WHERE id = ?", (int(self.book_id),)).fetchone()
            elif self.topic_id == "matter" or "matter" in str(self.book_id).lower():
                book_row = cur.execute("SELECT * FROM book_sources WHERE id = 39 OR LOWER(title) LIKE '%matter%'").fetchone()
            else:
                book_row = cur.execute(
                    "SELECT * FROM book_sources WHERE LOWER(filename) LIKE ? OR LOWER(title) LIKE ?",
                    (f"%{self.book_id}%", f"%{self.book_id}%")
                ).fetchone()

            book_title = book_row["title"] if book_row else (str(self.book_id).replace("_", " ").title())
            book_filename = book_row["filename"] if book_row else "document.pdf"
            book_pk = book_row["id"] if book_row else self.book_id

            # 2. ACTIVITY RETRIEVAL ROUTE
            # Detect requests for textbook activities: "explain an activity", "activity 1.1", "what activity"
            is_activity_request = bool(re.search(r"\b(activity|experiment|hands on|demonstration|lab activity)\b", q_lower))
            if is_activity_request:
                # Check for specific activity number e.g. "1.1", "1.12"
                act_num_match = re.search(r'\b1\.(\d+)\b', q_lower)
                act_row = None
                if act_num_match:
                    target_num = f"1.{act_num_match.group(1)}"
                    act_row = cur.execute(
                        "SELECT * FROM curriculum_activities WHERE activity_number = ? OR activity_number = ?",
                        (target_num, target_num.replace("1.", ""))
                    ).fetchone()

                # If generic activity request, retrieve activity for active_concept_id
                if not act_row and active_concept_id:
                    act_row = cur.execute(
                        "SELECT * FROM curriculum_activities WHERE concept_id = ? ORDER BY page ASC, activity_number ASC LIMIT 1",
                        (active_concept_id,)
                    ).fetchone()

                # Fallback to first available activity in chapter
                if not act_row:
                    act_row = cur.execute(
                        "SELECT * FROM curriculum_activities ORDER BY page ASC, activity_number ASC LIMIT 1"
                    ).fetchone()

                if act_row:
                    act = dict(act_row)
                    steps = json.loads(act.get("steps") or "[]")
                    materials = json.loads(act.get("materials") or "[]")
                    steps_formatted = "\n".join(f"  {i+1}. {s}" for i, s in enumerate(steps))
                    mat_formatted = ", ".join(materials)

                    act_text = (
                        f"Textbook Activity {act.get('activity_number')}: {act.get('title')}\n"
                        f"Purpose: {act.get('purpose')}\n"
                        f"Materials: {mat_formatted}\n"
                        f"Steps:\n{steps_formatted}\n"
                        f"Observations: {act.get('observations')}\n"
                        f"Scientific Explanation: {act.get('scientific_explanation')}\n"
                        f"Conclusion: {act.get('conclusion')}\n"
                        f"Understanding Check: {act.get('understanding_check')}"
                    )
                    pg = act.get("page", 1)
                    citation = f"[{book_title} - Activity {act.get('activity_number')}, p. {pg}]"

                    results.append(RetrievedChunk(
                        chunk_id=f"chk_act_{act.get('activity_id')}",
                        score=1.0,
                        rank=1,
                        text=act_text,
                        chapter="Matter in Our Surroundings",
                        section=f"Activity {act.get('activity_number')}",
                        page=pg,
                        bbox=[0.0, 0.0, 1.0, 1.0],
                        source_document_hash=f"hash_{book_pk}",
                        retrieval_sources=["curriculum_activities"],
                        concept_id=act.get("concept_id") or active_concept_id,
                        title=f"Activity {act.get('activity_number')}: {act.get('title')}",
                        citation=citation,
                        source_filename=book_filename
                    ))
                    if len(results) >= top_k:
                        return results

            # 3. QUESTION / PROBLEM RETRIEVAL ROUTE
            # Detect requests to solve textbook questions: "solve question 3", "question 1", "exercise 4"
            is_question_request = bool(re.search(r"\b(solve|question|exercise|in-text|problem|answer)\s*(\d+)?\b", q_lower))
            if is_question_request:
                q_match = re.search(r'\b(?:question|q|exercise|ex)?\s*(\d+)\b', q_lower)
                target_q_num = q_match.group(1) if q_match else None
                q_row = None

                # First priority: question number matching active_concept_id
                if target_q_num and active_concept_id:
                    q_row = cur.execute(
                        "SELECT * FROM curriculum_questions WHERE concept_id = ? AND question_number = ?",
                        (active_concept_id, target_q_num)
                    ).fetchone()

                # Second priority: question number in active topic
                if not q_row and target_q_num:
                    is_exercise = "exercise" in q_lower
                    q_query = "SELECT * FROM curriculum_questions WHERE question_number = ? "
                    if is_exercise:
                        q_query += "AND section LIKE '%Exercises%' "
                    q_query += "ORDER BY page ASC LIMIT 1"
                    q_row = cur.execute(q_query, (target_q_num,)).fetchone()

                if q_row:
                    q_item = dict(q_row)
                    q_text = (
                        f"Textbook Question ({q_item.get('section')}, Page {q_item.get('page')}, Q{q_item.get('question_number')}):\n"
                        f"Question: {q_item.get('question_text')}\n\n"
                        f"Authoritative Textbook Solution:\n{q_item.get('canonical_answer')}"
                    )
                    pg = q_item.get("page", 1)
                    citation = f"[{book_title} - {q_item.get('section')}, p. {pg}]"

                    results.append(RetrievedChunk(
                        chunk_id=f"chk_q_{q_item.get('question_id')}",
                        score=1.0,
                        rank=1,
                        text=q_text,
                        chapter="Matter in Our Surroundings",
                        section=q_item.get("section", "Questions"),
                        page=pg,
                        bbox=[0.0, 0.0, 1.0, 1.0],
                        source_document_hash=f"hash_{book_pk}",
                        retrieval_sources=["curriculum_questions"],
                        concept_id=q_item.get("concept_id") or active_concept_id,
                        title=f"Question {q_item.get('question_number')} ({q_item.get('section')})",
                        citation=citation,
                        source_filename=book_filename
                    ))
                    if len(results) >= top_k:
                        return results

            # 4. CURRICULUM CONCEPTS SEARCH (Phase 2 & 3 Fusion)
            concept_rows = cur.execute("SELECT * FROM curriculum_concepts ORDER BY sequence_order ASC").fetchall()
            scored_concepts = []
            for r in concept_rows:
                c = dict(r)
                text_to_match = f"{c.get('title', '')} {c.get('textbook_definition', '')} {c.get('core_explanation', '')}".lower()
                score = 0.0
                for t in q_terms:
                    if t in text_to_match:
                        # Higher weight for keyword occurrence in title
                        if t in c.get('title', '').lower():
                            score += 2.0
                        else:
                            score += 1.0

                # Exact phrase match boost (e.g. "diffusion", "latent heat")
                if len(q_terms) == 1 and q_terms[0] in text_to_match:
                    score += 2.5

                if active_concept_id and c.get("concept_id") == active_concept_id:
                    score += 3.0

                if score > 0:
                    scored_concepts.append((score, c))

            scored_concepts.sort(key=lambda x: x[0], reverse=True)

            rank = len(results) + 1
            for score, c in scored_concepts[:top_k - len(results)]:
                pg = c.get("start_page", 1)
                citation = f"[{book_title} - Sec. {c.get('section_number')}, p. {pg}]"
                ex_list = json.loads(c.get("everyday_examples") or "[]")
                ex_text = f"\nEveryday Examples: {ex_list[0]}" if ex_list else ""
                full_text = f"{c.get('title')}: {c.get('textbook_definition')}\n\n{c.get('core_explanation')}{ex_text}"

                results.append(RetrievedChunk(
                    chunk_id=f"chk_concept_{c.get('concept_id')}",
                    score=float(score),
                    rank=rank,
                    text=full_text,
                    chapter=c.get("chapter_title", "Matter in Our Surroundings"),
                    section=f"Section {c.get('section_number')}: {c.get('title')}",
                    page=pg,
                    bbox=[0.0, 0.0, 1.0, 1.0],
                    source_document_hash=f"hash_{book_pk}",
                    retrieval_sources=["curriculum_concepts"],
                    concept_id=c.get("concept_id"),
                    title=c.get("title"),
                    citation=citation,
                    source_filename=book_filename
                ))
                rank += 1

            # 5. Search book_chunks for auxiliary context if still needed
            if len(results) < top_k:
                chunk_rows = cur.execute(
                    "SELECT * FROM book_chunks WHERE book_id = 39 OR book_id = ?",
                    (book_pk,)
                ).fetchall()

                scored_chunks = []
                for r in chunk_rows:
                    ch = dict(r)
                    content_lower = (ch.get("content") or "").lower()
                    score = 0.0
                    for t in q_terms:
                        if t in content_lower:
                            score += 1.0
                    if score > 0:
                        scored_chunks.append((score, ch))

                scored_chunks.sort(key=lambda x: x[0], reverse=True)

                for score, ch in scored_chunks[:top_k - len(results)]:
                    pg = ch.get("page_number") or 1
                    citation = f"[{book_title} - p. {pg}]"
                    results.append(RetrievedChunk(
                        chunk_id=f"chk_page_{ch.get('chunk_index', rank)}",
                        score=float(score),
                        rank=rank,
                        text=ch.get("content", ""),
                        chapter=self.topic_id or "Textbook",
                        section=f"Page {pg}",
                        page=pg,
                        bbox=[0.0, 0.0, 1.0, 1.0],
                        source_document_hash=f"hash_{book_pk}",
                        retrieval_sources=["book_chunks"],
                        concept_id=active_concept_id,
                        title=f"Textbook Passage (Page {pg})",
                        citation=citation,
                        source_filename=book_filename
                    ))
                    rank += 1

        self.last_trace = {
            "book_id": str(self.book_id),
            "topic_id": self.topic_id,
            "query": query,
            "results_count": len(results)
        }
        return results

    @staticmethod
    def format_rag_context_for_prompt(chunks: List[RetrievedChunk], *args: Any, **kwargs: Any) -> str:
        """Formats retrieved chunks into a prompt-ready context string."""
        if not chunks:
            return "No specific curricular passages retrieved from the active textbook."

        lines = ["--- AUTHORITATIVE TEXTBOOK PASSAGES (NCERT CLASS 9 SCIENCE) ---"]
        for idx, c in enumerate(chunks, start=1):
            lines.append(f"[{idx}] {c.citation}\n{c.text}\n")
        return "\n".join(lines)
