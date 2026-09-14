"""
OneBuk Mission Control Dashboard — SQLite Database Layer
=========================================================
Manages tasks, tickets, and meetings for the Agent Village.
Uses aiosqlite for async operations. Schema auto-created on init.
"""

import aiosqlite
import os
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime

DB_DIR = Path(__file__).parent / "data"
DB_PATH = DB_DIR / "dashboard.db"

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT DEFAULT '',
    assignee TEXT NOT NULL DEFAULT 'Unassigned',
    status TEXT DEFAULT 'TODO',
    priority TEXT DEFAULT 'MEDIUM',
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now')),
    meeting_id INTEGER,
    FOREIGN KEY (meeting_id) REFERENCES meetings(id)
);

CREATE TABLE IF NOT EXISTS tickets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT DEFAULT '',
    reported_by TEXT DEFAULT 'QA Team',
    assigned_to TEXT DEFAULT '',
    severity TEXT DEFAULT 'MEDIUM',
    status TEXT DEFAULT 'OPEN',
    category TEXT DEFAULT 'BUG',
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now')),
    resolution TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS meetings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    date TEXT NOT NULL,
    attendees TEXT DEFAULT '',
    agenda TEXT DEFAULT '',
    decisions TEXT DEFAULT '',
    created_at TEXT DEFAULT (datetime('now'))
);
"""


async def init_db():
    """Create database directory and tables if they don't exist."""
    DB_DIR.mkdir(parents=True, exist_ok=True)
    async with aiosqlite.connect(str(DB_PATH)) as db:
        await db.executescript(SCHEMA_SQL)
        await db.commit()


def _row_to_dict(cursor_description, row) -> Dict[str, Any]:
    """Convert a sqlite row to a dictionary."""
    if row is None:
        return None
    return {col[0]: row[i] for i, col in enumerate(cursor_description)}


# ─────────────────────────────────────────────────────────────────────────────
# TASKS CRUD
# ─────────────────────────────────────────────────────────────────────────────

async def get_tasks(
    status: Optional[str] = None,
    assignee: Optional[str] = None,
    priority: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Retrieve tasks with optional filters."""
    query = "SELECT * FROM tasks WHERE 1=1"
    params = []
    if status:
        query += " AND status = ?"
        params.append(status)
    if assignee:
        query += " AND assignee = ?"
        params.append(assignee)
    if priority:
        query += " AND priority = ?"
        params.append(priority)
    query += " ORDER BY CASE priority WHEN 'CRITICAL' THEN 0 WHEN 'HIGH' THEN 1 WHEN 'MEDIUM' THEN 2 WHEN 'LOW' THEN 3 END, created_at DESC"

    async with aiosqlite.connect(str(DB_PATH)) as db:
        cursor = await db.execute(query, params)
        desc = cursor.description
        rows = await cursor.fetchall()
        return [_row_to_dict(desc, r) for r in rows]


async def create_task(data: Dict[str, Any]) -> Dict[str, Any]:
    """Create a new task and return it."""
    now = datetime.utcnow().isoformat(timespec="seconds")
    async with aiosqlite.connect(str(DB_PATH)) as db:
        cursor = await db.execute(
            """INSERT INTO tasks (title, description, assignee, status, priority, meeting_id, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                data.get("title", "Untitled Task"),
                data.get("description", ""),
                data.get("assignee", "Unassigned"),
                data.get("status", "TODO"),
                data.get("priority", "MEDIUM"),
                data.get("meeting_id"),
                now,
                now,
            ),
        )
        await db.commit()
        task_id = cursor.lastrowid
        cursor2 = await db.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
        desc = cursor2.description
        row = await cursor2.fetchone()
        return _row_to_dict(desc, row)


async def update_task(task_id: int, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Update an existing task."""
    now = datetime.utcnow().isoformat(timespec="seconds")
    allowed = {"title", "description", "assignee", "status", "priority", "meeting_id"}
    fields = {k: v for k, v in data.items() if k in allowed}
    if not fields:
        return None
    fields["updated_at"] = now
    set_clause = ", ".join(f"{k} = ?" for k in fields)
    values = list(fields.values()) + [task_id]

    async with aiosqlite.connect(str(DB_PATH)) as db:
        await db.execute(f"UPDATE tasks SET {set_clause} WHERE id = ?", values)
        await db.commit()
        cursor = await db.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
        desc = cursor.description
        row = await cursor.fetchone()
        return _row_to_dict(desc, row)


async def delete_task(task_id: int) -> bool:
    """Delete a task. Returns True if deleted."""
    async with aiosqlite.connect(str(DB_PATH)) as db:
        cursor = await db.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        await db.commit()
        return cursor.rowcount > 0


# ─────────────────────────────────────────────────────────────────────────────
# TICKETS CRUD
# ─────────────────────────────────────────────────────────────────────────────

async def get_tickets(
    status: Optional[str] = None,
    severity: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Retrieve QA tickets with optional filters."""
    query = "SELECT * FROM tickets WHERE 1=1"
    params = []
    if status:
        query += " AND status = ?"
        params.append(status)
    if severity:
        query += " AND severity = ?"
        params.append(severity)
    query += " ORDER BY CASE severity WHEN 'CRITICAL' THEN 0 WHEN 'HIGH' THEN 1 WHEN 'MEDIUM' THEN 2 WHEN 'LOW' THEN 3 END, created_at DESC"

    async with aiosqlite.connect(str(DB_PATH)) as db:
        cursor = await db.execute(query, params)
        desc = cursor.description
        rows = await cursor.fetchall()
        return [_row_to_dict(desc, r) for r in rows]


async def create_ticket(data: Dict[str, Any]) -> Dict[str, Any]:
    """Create a new QA ticket and return it."""
    now = datetime.utcnow().isoformat(timespec="seconds")
    async with aiosqlite.connect(str(DB_PATH)) as db:
        cursor = await db.execute(
            """INSERT INTO tickets (title, description, reported_by, assigned_to, severity, status, category, created_at, updated_at, resolution)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                data.get("title", "Untitled Ticket"),
                data.get("description", ""),
                data.get("reported_by", "QA Team"),
                data.get("assigned_to", ""),
                data.get("severity", "MEDIUM"),
                data.get("status", "OPEN"),
                data.get("category", "BUG"),
                now,
                now,
                data.get("resolution", ""),
            ),
        )
        await db.commit()
        ticket_id = cursor.lastrowid
        cursor2 = await db.execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,))
        desc = cursor2.description
        row = await cursor2.fetchone()
        return _row_to_dict(desc, row)


async def update_ticket(ticket_id: int, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Update an existing QA ticket."""
    now = datetime.utcnow().isoformat(timespec="seconds")
    allowed = {"title", "description", "reported_by", "assigned_to", "severity", "status", "category", "resolution"}
    fields = {k: v for k, v in data.items() if k in allowed}
    if not fields:
        return None
    fields["updated_at"] = now
    set_clause = ", ".join(f"{k} = ?" for k in fields)
    values = list(fields.values()) + [ticket_id]

    async with aiosqlite.connect(str(DB_PATH)) as db:
        await db.execute(f"UPDATE tickets SET {set_clause} WHERE id = ?", values)
        await db.commit()
        cursor = await db.execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,))
        desc = cursor.description
        row = await cursor.fetchone()
        return _row_to_dict(desc, row)


async def delete_ticket(ticket_id: int) -> bool:
    """Delete a QA ticket. Returns True if deleted."""
    async with aiosqlite.connect(str(DB_PATH)) as db:
        cursor = await db.execute("DELETE FROM tickets WHERE id = ?", (ticket_id,))
        await db.commit()
        return cursor.rowcount > 0


# ─────────────────────────────────────────────────────────────────────────────
# MEETINGS CRUD
# ─────────────────────────────────────────────────────────────────────────────

async def get_meetings() -> List[Dict[str, Any]]:
    """Retrieve all meetings, newest first."""
    async with aiosqlite.connect(str(DB_PATH)) as db:
        cursor = await db.execute("SELECT * FROM meetings ORDER BY date DESC, created_at DESC")
        desc = cursor.description
        rows = await cursor.fetchall()
        return [_row_to_dict(desc, r) for r in rows]


async def create_meeting(data: Dict[str, Any]) -> Dict[str, Any]:
    """Create a new meeting log and return it."""
    async with aiosqlite.connect(str(DB_PATH)) as db:
        cursor = await db.execute(
            """INSERT INTO meetings (title, date, attendees, agenda, decisions)
               VALUES (?, ?, ?, ?, ?)""",
            (
                data.get("title", "Team Meeting"),
                data.get("date", datetime.utcnow().strftime("%Y-%m-%d")),
                data.get("attendees", ""),
                data.get("agenda", ""),
                data.get("decisions", ""),
            ),
        )
        await db.commit()
        meeting_id = cursor.lastrowid
        cursor2 = await db.execute("SELECT * FROM meetings WHERE id = ?", (meeting_id,))
        desc = cursor2.description
        row = await cursor2.fetchone()
        return _row_to_dict(desc, row)
