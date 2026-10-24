"""
OneBuk / IAECLS — Authoritative Curriculum & Document Intelligence Service
=========================================================================
Represents and manages structured curricular knowledge extracted from textbooks:
- Chapter, section, and concept hierarchy
- Authoritative textbook definitions, core explanations, and real-world examples
- Structured textbook activities (materials, steps, observations, explanation, conclusion, check)
- In-text questions and chapter-end exercises with canonical grounded answers
- Deterministic 10-step progression sequence for active learning
"""

import sqlite3
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Dict, Any, Optional

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DB_PATH = ROOT_DIR / "DATABASE" / "onebuk.db"


@dataclass
class CurriculumActivity:
    activity_id: str
    activity_number: str
    title: str
    concept_id: str
    page: int
    purpose: str
    materials: List[str]
    steps: List[str]
    observations: str
    scientific_explanation: str
    conclusion: str
    understanding_check: str

    def format_structured_explanation(self) -> str:
        """Formats the activity into the strict 7-part pedagogical structure required for students."""
        steps_str = "\n".join(f"   {i+1}. {s}" for i, s in enumerate(self.steps))
        materials_str = ", ".join(self.materials)
        return (
            f"### Textbook Activity {self.activity_number}: {self.title}\n\n"
            f"1. **Title & Purpose:** {self.purpose}\n"
            f"2. **Materials Needed:** {materials_str}\n"
            f"3. **Steps to Perform:**\n{steps_str}\n"
            f"4. **What to Observe:** {self.observations}\n"
            f"5. **Scientific Explanation:** {self.scientific_explanation}\n"
            f"6. **Conclusion:** {self.conclusion}\n"
            f"7. **Understanding Check:** {self.understanding_check}\n\n"
            f"📖 *Source: Class 9 Science — Chapter 1: Matter in Our Surroundings, Page {self.page}*"
        )


@dataclass
class CurriculumQuestion:
    question_id: str
    concept_id: str
    page: int
    section: str
    question_number: str
    question_text: str
    canonical_answer: str

    def format_solution(self) -> str:
        return (
            f"### Textbook Question ({self.section}, Page {self.page}, Q{self.question_number})\n\n"
            f"**Question:**\n{self.question_text}\n\n"
            f"**Authoritative Solution:**\n{self.canonical_answer}\n\n"
            f"📖 *Reference: Class 9 Science — Page {self.page}*"
        )


@dataclass
class CurriculumConcept:
    concept_id: str
    sequence_order: int
    title: str
    chapter_title: str
    section_number: str
    start_page: int
    end_page: int
    prerequisite_id: Optional[str]
    learning_objectives: List[str]
    textbook_definition: str
    core_explanation: str
    everyday_examples: List[str]
    activity_ids: List[str] = field(default_factory=list)
    question_ids: List[str] = field(default_factory=list)


class CurriculumService:
    """Singleton service accessing structured curriculum data and managing progression."""

    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or DB_PATH
        self._ensure_tables()

    def _get_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _ensure_tables(self):
        if not self.db_path.exists():
            return
        with self._get_conn() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS curriculum_concepts (
                    concept_id TEXT PRIMARY KEY,
                    book_id TEXT NOT NULL,
                    sequence_order INTEGER NOT NULL,
                    title TEXT NOT NULL,
                    chapter_title TEXT NOT NULL,
                    section_number TEXT NOT NULL,
                    start_page INTEGER NOT NULL,
                    end_page INTEGER NOT NULL,
                    prerequisite_id TEXT,
                    learning_objectives TEXT NOT NULL,
                    textbook_definition TEXT NOT NULL,
                    core_explanation TEXT NOT NULL,
                    everyday_examples TEXT NOT NULL,
                    activity_ids TEXT NOT NULL,
                    question_ids TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS curriculum_activities (
                    activity_id TEXT PRIMARY KEY,
                    book_id TEXT NOT NULL,
                    activity_number TEXT NOT NULL,
                    title TEXT NOT NULL,
                    concept_id TEXT NOT NULL,
                    page INTEGER NOT NULL,
                    purpose TEXT NOT NULL,
                    materials TEXT NOT NULL,
                    steps TEXT NOT NULL,
                    observations TEXT NOT NULL,
                    scientific_explanation TEXT NOT NULL,
                    conclusion TEXT NOT NULL,
                    understanding_check TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS curriculum_questions (
                    question_id TEXT PRIMARY KEY,
                    book_id TEXT NOT NULL,
                    concept_id TEXT NOT NULL,
                    page INTEGER NOT NULL,
                    section TEXT NOT NULL,
                    question_number TEXT NOT NULL,
                    question_text TEXT NOT NULL,
                    canonical_answer TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS student_tutoring_state (
                    student_id INTEGER NOT NULL,
                    session_id TEXT NOT NULL,
                    book_id TEXT NOT NULL,
                    topic_id TEXT NOT NULL,
                    current_concept_id TEXT NOT NULL,
                    current_activity_id TEXT,
                    teaching_stage TEXT NOT NULL,
                    completed_concepts TEXT NOT NULL,
                    interrupted_concept_id TEXT,
                    last_user_intent TEXT,
                    last_assistant_response TEXT,
                    unanswered_question TEXT,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (student_id, session_id)
                );
            """)

    def get_concept(self, concept_id: str) -> Optional[CurriculumConcept]:
        with self._get_conn() as conn:
            row = conn.execute("SELECT * FROM curriculum_concepts WHERE concept_id = ?", (concept_id,)).fetchone()
            if not row:
                return None
            import json
            return CurriculumConcept(
                concept_id=row["concept_id"],
                sequence_order=row["sequence_order"],
                title=row["title"],
                chapter_title=row["chapter_title"],
                section_number=row["section_number"],
                start_page=row["start_page"],
                end_page=row["end_page"],
                prerequisite_id=row["prerequisite_id"],
                learning_objectives=json.loads(row["learning_objectives"]),
                textbook_definition=row["textbook_definition"],
                core_explanation=row["core_explanation"],
                everyday_examples=json.loads(row["everyday_examples"]),
                activity_ids=json.loads(row["activity_ids"]),
                question_ids=json.loads(row["question_ids"])
            )

    def get_all_concepts_for_book(self, book_id: str = "39") -> List[CurriculumConcept]:
        with self._get_conn() as conn:
            rows = conn.execute(
                "SELECT * FROM curriculum_concepts WHERE book_id = ? OR book_id = 'matter' ORDER BY sequence_order ASC",
                (str(book_id),)
            ).fetchall()
            import json
            res = []
            for r in rows:
                res.append(CurriculumConcept(
                    concept_id=r["concept_id"],
                    sequence_order=r["sequence_order"],
                    title=r["title"],
                    chapter_title=r["chapter_title"],
                    section_number=r["section_number"],
                    start_page=r["start_page"],
                    end_page=r["end_page"],
                    prerequisite_id=r["prerequisite_id"],
                    learning_objectives=json.loads(r["learning_objectives"]),
                    textbook_definition=r["textbook_definition"],
                    core_explanation=r["core_explanation"],
                    everyday_examples=json.loads(r["everyday_examples"]),
                    activity_ids=json.loads(r["activity_ids"]),
                    question_ids=json.loads(r["question_ids"])
                ))
            return res

    def get_next_concept(self, current_concept_id: str, book_id: str = "39") -> Optional[CurriculumConcept]:
        curr = self.get_concept(current_concept_id)
        if not curr:
            all_c = self.get_all_concepts_for_book(book_id)
            return all_c[0] if all_c else None
        next_order = curr.sequence_order + 1
        with self._get_conn() as conn:
            row = conn.execute(
                "SELECT * FROM curriculum_concepts WHERE (book_id = ? OR book_id = 'matter') AND sequence_order = ?",
                (str(book_id), next_order)
            ).fetchone()
            if row:
                return self.get_concept(row["concept_id"])
        return None

    def get_activity(self, activity_id_or_num: str) -> Optional[CurriculumActivity]:
        with self._get_conn() as conn:
            clean = activity_id_or_num.lower().replace("activity", "").replace("_", "").replace(" ", "").strip()
            row = conn.execute("""
                SELECT * FROM curriculum_activities 
                WHERE activity_id = ? 
                   OR activity_number = ?
                   OR LOWER(REPLACE(activity_id, '_', '')) LIKE ?
                   OR activity_number LIKE ?
            """, (activity_id_or_num, activity_id_or_num, f"%{clean}%", f"%{clean}%")).fetchone()
            if not row:
                return None
            import json
            return CurriculumActivity(
                activity_id=row["activity_id"],
                activity_number=row["activity_number"],
                title=row["title"],
                concept_id=row["concept_id"],
                page=row["page"],
                purpose=row["purpose"],
                materials=json.loads(row["materials"]),
                steps=json.loads(row["steps"]),
                observations=row["observations"],
                scientific_explanation=row["scientific_explanation"],
                conclusion=row["conclusion"],
                understanding_check=row["understanding_check"]
            )

    def get_activities_for_concept(self, concept_id: str) -> List[CurriculumActivity]:
        with self._get_conn() as conn:
            rows = conn.execute(
                "SELECT * FROM curriculum_activities WHERE concept_id = ? ORDER BY page ASC, activity_number ASC",
                (concept_id,)
            ).fetchall()
            import json
            return [
                CurriculumActivity(
                    activity_id=r["activity_id"],
                    activity_number=r["activity_number"],
                    title=r["title"],
                    concept_id=r["concept_id"],
                    page=r["page"],
                    purpose=r["purpose"],
                    materials=json.loads(r["materials"]),
                    steps=json.loads(r["steps"]),
                    observations=r["observations"],
                    scientific_explanation=r["scientific_explanation"],
                    conclusion=r["conclusion"],
                    understanding_check=r["understanding_check"]
                ) for r in rows
            ]

    def get_question(self, query: str, concept_id: Optional[str] = None) -> Optional[CurriculumQuestion]:
        with self._get_conn() as conn:
            import re
            # Extract numbers from query e.g. "question 3", "q 2", "exercise 4"
            match = re.search(r'\b(?:question|q|exercise|ex)?\s*(\d+)\b', query.lower())
            q_num = match.group(1) if match else None

            # First priority: matching concept and question number
            if concept_id and q_num:
                row = conn.execute(
                    "SELECT * FROM curriculum_questions WHERE concept_id = ? AND question_number = ?",
                    (concept_id, q_num)
                ).fetchone()
                if row:
                    return self._row_to_question(row)

            # Second priority: question number in active topic
            if q_num:
                # If query mentions "exercise", prioritize exercise questions
                is_ex = "exercise" in query.lower()
                query_str = "SELECT * FROM curriculum_questions WHERE question_number = ? "
                if is_ex:
                    query_str += "AND section LIKE '%Exercise%' "
                query_str += "ORDER BY page ASC LIMIT 1"
                row = conn.execute(query_str, (q_num,)).fetchone()
                if row:
                    return self._row_to_question(row)

            # Keyword matching on question_text
            terms = [re.sub(r'[^\w]', '', w).lower() for w in query.split() if len(w) > 3]
            if terms:
                for t in terms:
                    row = conn.execute(
                        "SELECT * FROM curriculum_questions WHERE LOWER(question_text) LIKE ? LIMIT 1",
                        (f"%{t}%",)
                    ).fetchone()
                    if row:
                        return self._row_to_question(row)
        return None

    def _row_to_question(self, row) -> CurriculumQuestion:
        return CurriculumQuestion(
            question_id=row["question_id"],
            concept_id=row["concept_id"],
            page=row["page"],
            section=row["section"],
            question_number=row["question_number"],
            question_text=row["question_text"],
            canonical_answer=row["canonical_answer"]
        )

    # ─────────────────────────────────────────────────────────────────────────
    # PERSISTENT TUTORING STATE MANAGEMENT (Phase 4)
    # ─────────────────────────────────────────────────────────────────────────

    def get_tutoring_state(self, student_id: int, session_id: str) -> Dict[str, Any]:
        with self._get_conn() as conn:
            row = conn.execute(
                "SELECT * FROM student_tutoring_state WHERE student_id = ? AND session_id = ?",
                (student_id, session_id)
            ).fetchone()
            if row:
                import json
                return {
                    "student_id": row["student_id"],
                    "session_id": row["session_id"],
                    "book_id": row["book_id"],
                    "topic_id": row["topic_id"],
                    "current_concept_id": row["current_concept_id"],
                    "current_activity_id": row["current_activity_id"],
                    "teaching_stage": row["teaching_stage"],
                    "completed_concepts": json.loads(row["completed_concepts"] or "[]"),
                    "interrupted_concept_id": row["interrupted_concept_id"],
                    "last_user_intent": row["last_user_intent"],
                    "last_assistant_response": row["last_assistant_response"],
                    "unanswered_question": row["unanswered_question"]
                }
            # Initialize default state
            return {
                "student_id": student_id,
                "session_id": session_id,
                "book_id": "39",
                "topic_id": "matter",
                "current_concept_id": "MATT_01",
                "current_activity_id": "act_1_1",
                "teaching_stage": "INTRODUCE",
                "completed_concepts": [],
                "interrupted_concept_id": None,
                "last_user_intent": None,
                "last_assistant_response": None,
                "unanswered_question": None
            }

    def update_tutoring_state(self, student_id: int, session_id: str, updates: Dict[str, Any]):
        curr = self.get_tutoring_state(student_id, session_id)
        curr.update(updates)
        import json
        with self._get_conn() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO student_tutoring_state (
                    student_id, session_id, book_id, topic_id, current_concept_id,
                    current_activity_id, teaching_stage, completed_concepts,
                    interrupted_concept_id, last_user_intent, last_assistant_response,
                    unanswered_question, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            """, (
                student_id,
                session_id,
                curr.get("book_id", "39"),
                curr.get("topic_id", "matter"),
                curr.get("current_concept_id", "MATT_01"),
                curr.get("current_activity_id", "act_1_1"),
                curr.get("teaching_stage", "INTRODUCE"),
                json.dumps(curr.get("completed_concepts", [])),
                curr.get("interrupted_concept_id"),
                curr.get("last_user_intent"),
                curr.get("last_assistant_response"),
                curr.get("unanswered_question")
            ))
            conn.commit()


curriculum_service = CurriculumService()
