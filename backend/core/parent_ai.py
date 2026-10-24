"""
OneBuk / IAECLS — On-Device Parent AI Assistant
Runs locally using Gemma 3 1B via Ollama / ModelProvider with deterministic fallback.
Provides evidence-grounded, empathetic summaries to parents.
Strictly read-only: CANNOT alter student mastery, evidence, or cognitive state.
Conversations isolated in parent_conversations and parent_messages.
"""

import sqlite3
import json
import uuid
import contextlib
from pathlib import Path
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List

from backend.core.coach_service import OllamaModelProvider, ModelProvider
from backend.core.parent_reporting import ParentReportingEngine

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DB_PATH = ROOT_DIR / "DATABASE" / "onebuk.db"


class ParentAIEngine:
    """Local, evidence-grounded AI dialogue engine for parents."""

    def __init__(self, db_path: Path = DB_PATH, model_provider: Optional[ModelProvider] = None):
        self.db_path = db_path
        self.reporting = ParentReportingEngine(db_path=db_path)
        self.model_provider = model_provider or OllamaModelProvider()

    @contextlib.contextmanager
    def _db_connection(self):
        """Yields an SQLite connection and guarantees clean closing."""
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def get_or_create_conversation(self, parent_id: int, student_id: int, title: str = "Learning Progress Discussion") -> str:
        """Finds active conversation or creates a new one."""
        with self._db_connection() as conn:
            cur = conn.cursor()
            cur.execute("""
                SELECT conversation_id FROM parent_conversations
                WHERE parent_id = ? AND student_id = ?
                ORDER BY updated_at DESC LIMIT 1
            """, (parent_id, student_id))
            row = cur.fetchone()
            if row:
                return row["conversation_id"]

            new_id = f"pconv_{uuid.uuid4().hex[:12]}"
            cur.execute("""
                INSERT INTO parent_conversations (conversation_id, parent_id, student_id, title)
                VALUES (?, ?, ?, ?)
            """, (new_id, parent_id, student_id, title))
            return new_id

    def get_messages(self, conversation_id: str, limit: int = 30) -> List[Dict[str, Any]]:
        """Returns message history for a parent conversation."""
        with self._db_connection() as conn:
            cur = conn.cursor()
            cur.execute("""
                SELECT message_id, conversation_id, sender_role, content, evidence_context_json, created_at
                FROM parent_messages
                WHERE conversation_id = ?
                ORDER BY created_at ASC
                LIMIT ?
            """, (conversation_id, limit))
            return [dict(r) for r in cur.fetchall()]

    def ask(
        self,
        parent_id: int,
        student_id: int,
        query: str,
        conversation_id: Optional[str] = None,
        client_ip: str = ""
    ) -> Dict[str, Any]:
        """
        Processes parent question against genuine learner evidence and responds.
        Guarantees zero writes to student cognitive tables.
        """
        conv_id = conversation_id or self.get_or_create_conversation(parent_id, student_id)

        # 1. Retrieve Authentic Evidence Context
        report = self.reporting.get_student_learning_report(student_id)
        student_name = report.get("student_name", "your child")
        metrics = report.get("metrics", {})
        conquered = [c["concept_id"].replace("_", " ") for c in report.get("conquered_concepts", [])]
        growing = [g["concept_id"].replace("_", " ") for g in report.get("growing_concepts", [])]
        evidence_signals = report.get("recent_evidence", [])

        evidence_summary = {
            "student_name": student_name,
            "concepts_mastered": metrics.get("concepts_mastered", 0),
            "concepts_practicing": metrics.get("concepts_practicing", 0),
            "conquered_topics": conquered[:3],
            "growing_topics": growing[:3],
            "recent_observations": [e.get("observation") for e in evidence_signals[:3] if e.get("observation")]
        }

        # 2. Format Prompts
        system_prompt = (
            "You are the OneBuk Parent AI Guide, an empathetic, supportive educational assistant "
            "running entirely locally on the family's OneBuk appliance. "
            "Your role is to explain your child's genuine learning progress, celebrate effort, "
            "and suggest supportive at-home discussions. "
            "CRITICAL CONSTRAINTS: "
            "1. You are strictly read-only. Never claim you can alter scores, grades, or tests. "
            "2. Ground every claim directly in the student's verified evidence below. Do not fabricate progress. "
            "3. Keep answers warm, encouraging, concise, and accessible to parents."
        )

        user_prompt = (
            f"Verified Student Evidence Context:\n"
            f"- Student: {student_name} ({report.get('grade_level', 'Grade 10')})\n"
            f"- Mastered Topics: {', '.join(conquered[:3]) or 'Foundational topics in progress'}\n"
            f"- Active Topics Needing Practice: {', '.join(growing[:3]) or 'None currently flagged'}\n"
            f"- Total Sessions: {metrics.get('total_sessions', 1)}\n\n"
            f"Parent's Question: \"{query}\"\n\n"
            f"Provide an evidence-grounded, empathetic response:"
        )

        # 3. Generate Response
        reply_text = ""
        try:
            # Attempt LLM generation
            tokens = list(self.model_provider.generate_stream(system_prompt, user_prompt, max_tokens=220))
            if tokens:
                reply_text = "".join(tokens).strip()
        except Exception as e:
            print(f"[ParentAI] LLM stream error: {e}")

        # If LLM unavailable or produced empty string, use deterministic grounded fallback
        if not reply_text:
            reply_text = self._deterministic_grounded_reply(query, evidence_summary)

        # 4. Persist in parent_messages ONLY (Zero mutation to student mastery)
        user_msg_id = f"pmsg_{uuid.uuid4().hex[:12]}"
        ai_msg_id = f"pmsg_{uuid.uuid4().hex[:12]}"

        with self._db_connection() as conn:
            cur = conn.cursor()
            # Store parent's message
            cur.execute("""
                INSERT INTO parent_messages (message_id, conversation_id, sender_role, content, evidence_context_json)
                VALUES (?, ?, 'parent', ?, ?)
            """, (user_msg_id, conv_id, query.strip(), json.dumps({"query": query})))

            # Store assistant's message
            cur.execute("""
                INSERT INTO parent_messages (message_id, conversation_id, sender_role, content, evidence_context_json)
                VALUES (?, ?, 'assistant', ?, ?)
            """, (ai_msg_id, conv_id, reply_text, json.dumps(evidence_summary)))

            # Update conversation timestamp
            cur.execute("UPDATE parent_conversations SET updated_at = CURRENT_TIMESTAMP WHERE conversation_id = ?", (conv_id,))

        # 5. Audit Logging
        with self._db_connection() as conn:
            conn.execute("""
                INSERT INTO parent_access_audit (parent_id, student_id, action, resource, ip_address, success, details_json)
                VALUES (?, ?, 'PARENT_AI_QUERY', 'parent_messages', ?, 1, ?)
            """, (parent_id, student_id, client_ip, json.dumps({"conversation_id": conv_id, "query_len": len(query)})))

        return {
            "conversation_id": conv_id,
            "message_id": ai_msg_id,
            "response": reply_text,
            "grounding": evidence_summary,
            "created_at": datetime.now(timezone.utc).isoformat()
        }

    def _deterministic_grounded_reply(self, query: str, context: Dict[str, Any]) -> str:
        """
        Deterministic, offline evidence-grounded fallback generator.
        Answers common parent questions when neural inference is unavailable.
        """
        q_lower = query.lower()
        s_name = context.get("student_name", "Your child")
        conquered = ", ".join(context.get("conquered_topics", [])) or "introductory science concepts"
        growing = ", ".join(context.get("growing_topics", []))
        mastered_count = context.get("concepts_mastered", 0)

        if any(w in q_lower for w in ["struggle", "difficult", "hard", "help", "support"]):
            if growing:
                return (
                    f"{s_name} is currently working through practice problems in {growing}. "
                    f"They have already shown strong understanding in {conquered}, which proves they can conquer complex ideas with persistence! "
                    f"A great way to support them at home is to ask: 'Can you show me what you discovered in the simulation lab today?' "
                    f"This lets them teach you what they are exploring without pressure."
                )
            else:
                return (
                    f"{s_name} is currently progressing smoothly with no critical stumbling blocks recorded! "
                    f"They have mastered {mastered_count} concepts including {conquered}. "
                    f"Keep encouraging their natural curiosity by celebrating their consistent study habits."
                )

        if any(w in q_lower for w in ["how is", "progress", "doing", "summary", "overview"]):
            return (
                f"{s_name} is doing wonderfully! Based on recent session evidence, {s_name} has successfully conquered "
                f"{mastered_count} key concepts (including {conquered}). "
                f"{'They are currently active in ' + growing + '.' if growing else 'Their mastery stability is strong across active modules.'} "
                f"Their companion Bramble continues to guide their pace and encourage frequent check-ins."
            )

        if any(w in q_lower for w in ["talk", "ask", "dinner", "conversation", "question"]):
            return (
                f"Here is a wonderful dinner table conversation starter for {s_name}: "
                f"'How does what you learned about {conquered.split(',')[0] if conquered else 'energy'} relate to something in our house?' "
                f"Connecting real-world home appliances to what they just practiced helps lock in deep understanding."
            )

        # Default grounded response
        return (
            f"Based on recent learning records on OneBuk, {s_name} has mastered {mastered_count} concepts, "
            f"with strong performance in {conquered}. "
            f"{'Current active practice is focused on ' + growing + '. ' if growing else ''}"
            f"You can send {s_name} a motivational cheer directly through the portal to encourage their hard work!"
        )
