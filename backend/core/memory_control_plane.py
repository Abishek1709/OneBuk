"""
OneBuk / IAECLS  -  Memory Control Plane (MCP)
=============================================
Implements a standardized, auditable multi-tier memory architecture:
1. Short-Term Episodic Buffer: Turn-by-turn rolling context.
2. Long-Term Semantic Memory: BKT mastery, persistent misconceptions, concept anchors.
3. Procedural Lab Memory: Component values, voltages, multimeter probes, overcurrent burnouts.
4. Episodic Consolidated Memory: Cross-session reflective summaries & learning flashcards.
Provides standard recall() and remember() tool APIs with privacy namespace isolation.
"""

import json
import sqlite3
import uuid
import re
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Dict, Any, List, Optional


class MemoryType(str, Enum):
    EPISODIC_SHORT = "EPISODIC_SHORT"           # Recent conversation turns
    SEMANTIC_LONG = "SEMANTIC_LONG"             # Concept mastery, factual knowledge
    PROCEDURAL_LAB = "PROCEDURAL_LAB"           # Live circuit & hands-on lab experiments
    EPISODIC_CONSOLIDATED = "EPISODIC_CONSOLIDATED" # Cross-session reflective summaries


class MemoryControlPlane:
    def __init__(self, db_path: Optional[Path] = None):
        if db_path is None:
            root_dir = Path(__file__).resolve().parent.parent.parent
            self.db_path = root_dir / "DATABASE" / "onebuk.db"
        else:
            self.db_path = Path(db_path)

        self._ensure_tables()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=10.0)
        conn.row_factory = sqlite3.Row
        return conn

    def _ensure_tables(self):
        with self._get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS mcp_memory_store (
                    memory_id TEXT PRIMARY KEY,
                    student_id INTEGER NOT NULL,
                    session_id TEXT,
                    memory_type TEXT NOT NULL,
                    key_tag TEXT,
                    content TEXT NOT NULL,
                    metadata_json TEXT,
                    created_at TEXT NOT NULL,
                    importance REAL DEFAULT 1.0,
                    access_count INTEGER DEFAULT 0
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_mcp_student ON mcp_memory_store(student_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_mcp_type ON mcp_memory_store(student_id, memory_type)")
            conn.commit()

    def remember(
        self,
        student_id: int,
        memory_type: str,
        content: str,
        key_tag: Optional[str] = None,
        session_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        importance: float = 1.0
    ) -> str:
        """
        Stores an item into the Memory Control Plane.
        """
        memory_id = f"mem_{uuid.uuid4().hex[:12]}"
        now = datetime.now(timezone.utc).isoformat()
        meta_str = json.dumps(metadata or {})

        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO mcp_memory_store (
                    memory_id, student_id, session_id, memory_type,
                    key_tag, content, metadata_json, created_at, importance, access_count
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
                """,
                (memory_id, student_id, session_id, memory_type, key_tag, content, meta_str, now, importance)
            )
            conn.commit()

        return memory_id

    def recall(
        self,
        student_id: int,
        query: str = "",
        memory_types: Optional[List[str]] = None,
        limit: int = 5,
        concept_id: Optional[str] = None,
        tag_filter: Optional[List[str]] = None,
        require_query_match: bool = False
    ) -> List[Dict[str, Any]]:
        """
        Retrieves relevant memory items across allowed memory types.
        Combines recency, importance, lexical keyword matching, and domain scoping.
        """
        with self._get_connection() as conn:
            type_filter = ""
            params: List[Any] = [student_id]

            if memory_types:
                placeholders = ",".join("?" for _ in memory_types)
                type_filter = f" AND memory_type IN ({placeholders})"
                params.extend(memory_types)

            cursor = conn.execute(
                f"""
                SELECT memory_id, student_id, session_id, memory_type,
                       key_tag, content, metadata_json, created_at, importance, access_count
                FROM mcp_memory_store
                WHERE student_id = ? {type_filter}
                ORDER BY created_at DESC
                LIMIT ?
                """,
                params + [limit * 5]
            )
            rows = cursor.fetchall()

            if not rows:
                return []

            results = []
            tokens = [t.lower() for t in re.findall(r"\w+", query) if len(t) > 2]

            is_circuit_active = bool(concept_id and (str(concept_id).startswith("EC") or "circuit" in str(concept_id).lower()))

            for r in rows:
                key_tag = r["key_tag"] or ""
                mem_type = r["memory_type"]
                content = r["content"]
                content_lower = content.lower()

                # Domain Isolation: Never allow procedural circuit memories to leak into non-circuit lessons
                if concept_id is not None and not is_circuit_active and (mem_type == MemoryType.PROCEDURAL_LAB.value or "circuit" in key_tag.lower()):
                    continue
                if concept_id is not None and not is_circuit_active and any(w in content_lower for w in ["ammeter", "voltmeter", "multimeter", "overcurrent", "filament burned out", "battery voltage"]):
                    continue

                # Domain tag scoping
                if tag_filter and key_tag not in tag_filter:
                    continue
                score = r["importance"]

                # Keyword match bonus
                matches = 0
                if tokens:
                    matches = sum(1 for t in tokens if t in content_lower)
                    score += matches * 0.5
                    if require_query_match and matches == 0:
                        # Memory has zero relevance to current student query
                        continue

                results.append({
                    "memory_id": r["memory_id"],
                    "student_id": r["student_id"],
                    "session_id": r["session_id"],
                    "memory_type": r["memory_type"],
                    "key_tag": key_tag,
                    "content": content,
                    "metadata": json.loads(r["metadata_json"] or "{}"),
                    "created_at": r["created_at"],
                    "score": round(score, 3)
                })

            results.sort(key=lambda x: x["score"], reverse=True)
            top_results = results[:limit]

            # Update access counts
            mem_ids = [m["memory_id"] for m in top_results]
            if mem_ids:
                ph = ",".join("?" for _ in mem_ids)
                conn.execute(f"UPDATE mcp_memory_store SET access_count = access_count + 1 WHERE memory_id IN ({ph})", mem_ids)
                conn.commit()

            return top_results

    def get_short_term_buffer(self, student_id: int, session_id: Optional[str] = None, limit: int = 6) -> List[Dict[str, Any]]:
        """Returns the chronological short-term conversational context buffer."""
        with self._get_connection() as conn:
            params: List[Any] = [student_id, MemoryType.EPISODIC_SHORT.value]
            session_sql = ""
            if session_id:
                session_sql = " AND session_id = ?"
                params.append(session_id)

            cursor = conn.execute(
                f"""
                SELECT memory_id, key_tag, content, metadata_json, created_at
                FROM mcp_memory_store
                WHERE student_id = ? AND memory_type = ? {session_sql}
                ORDER BY created_at DESC
                LIMIT ?
                """,
                params + [limit]
            )
            rows = cursor.fetchall()
            # Return in chronological order
            items = []
            for r in reversed(rows):
                items.append({
                    "role": r["key_tag"] or "unknown",
                    "content": r["content"],
                    "metadata": json.loads(r["metadata_json"] or "{}")
                })
            return items

    def record_procedural_circuit_event(
        self,
        student_id: int,
        session_id: str,
        circuit_state: Dict[str, Any]
    ) -> str:
        """
        Ingests a live circuit lab interaction into procedural memory.
        """
        v = circuit_state.get("battery_voltage", 9.0)
        r = circuit_state.get("resistor_1_ohms") or circuit_state.get("resistor_value", 100.0)
        i = circuit_state.get("calculated_current_a") or circuit_state.get("total_current", 0.0)
        is_over = circuit_state.get("is_overcurrent") or circuit_state.get("is_led_overcurrent", False)
        is_short = circuit_state.get("is_direct_short", False)

        content = (
            f"Circuit Lab: Configured battery {v}V across {r}O. "
            f"Current measured: {i:.3f}A. "
            f"{'OVERCURRENT / BULB BURNOUT TRIGGERED! ' if is_over else ''}"
            f"{'DIRECT SHORT CIRCUIT! ' if is_short else ''}"
        )
        return self.remember(
            student_id=student_id,
            memory_type=MemoryType.PROCEDURAL_LAB.value,
            content=content,
            key_tag="circuit_simulation",
            session_id=session_id,
            metadata=circuit_state,
            importance=1.4 if (is_over or is_short) else 1.0
        )

    def consolidate_session(self, student_id: int, session_id: str) -> Dict[str, Any]:
        """
        Performs offline memory consolidation:
        Extracts salient learning milestones and lab events into a permanent flashcard,
        then archives or condenses the raw short-term dialogue turns.
        """
        with self._get_connection() as conn:
            cursor = conn.execute(
                """
                SELECT key_tag, content, memory_type
                FROM mcp_memory_store
                WHERE student_id = ? AND session_id = ?
                ORDER BY created_at ASC
                """,
                (student_id, session_id)
            )
            rows = cursor.fetchall()

            if not rows:
                return {"status": "NO_RECORDS"}

            dialogue_count = sum(1 for r in rows if r["memory_type"] == MemoryType.EPISODIC_SHORT.value)
            lab_events = [r["content"] for r in rows if r["memory_type"] == MemoryType.PROCEDURAL_LAB.value]

            summary_text = (
                f"Session {session_id} Summary: Completed {dialogue_count} conversational learning turns. "
            )
            if lab_events:
                summary_text += f"Key Lab Interactions: {len(lab_events)} experiments conducted. Recent: {lab_events[-1]}"

            consolidated_id = self.remember(
                student_id=student_id,
                memory_type=MemoryType.EPISODIC_CONSOLIDATED.value,
                content=summary_text,
                key_tag=f"recap_{session_id}",
                session_id=session_id,
                metadata={"turn_count": dialogue_count, "lab_count": len(lab_events)},
                importance=1.5
            )

            return {
                "status": "CONSOLIDATED",
                "consolidated_id": consolidated_id,
                "summary": summary_text
            }

