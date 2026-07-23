import logging
import aiosqlite
import random
import time
from typing import Dict, Any

logger = logging.getLogger("onebuk.features.f05.arena_engine")

class ArenaEngine:
    """Manages matchmaking, ghost retrieval, and scoring logic for F05."""

    async def find_match(self, db: aiosqlite.Connection, concept_id: str, student_id: int) -> Dict[str, Any]:
        """
        Finds a "Ghost" run for this concept from a peer with similar mastery.
        If no ghost exists, returns an "AI Ghost".
        """
        # 1. Try to find a real peer ghost
        cursor = await db.execute("""
            SELECT g.id, g.student_id, s.name as opponent_name, g.score, g.time_taken, g.performance_data 
            FROM arena_ghosts g
            JOIN students s ON g.student_id = s.id
            WHERE g.concept_id = ? AND g.student_id != ?
            ORDER BY RANDOM() LIMIT 1
        """, (concept_id, student_id))
        
        ghost = await cursor.fetchone()
        
        if ghost:
            return {
                "match_found": True,
                "opponent_type": "peer",
                "opponent_name": ghost["opponent_name"],
                "ghost_id": ghost["id"],
                "expected_score": ghost["score"],
                "expected_time": ghost["time_taken"],
                # We could send the pacing data if we wanted a simulated real-time bar
            }
        
        # 2. Fallback to AI Ghost
        return {
            "match_found": True,
            "opponent_type": "ai",
            "opponent_name": "Ghost AI",
            "ghost_id": None,
            "expected_score": random.randint(1, 3), # 1 to 3 correct answers
            "expected_time": random.randint(30, 90) # 30 to 90 seconds
        }

    async def record_performance(
        self, 
        db: aiosqlite.Connection, 
        student_id: int, 
        concept_id: str, 
        score: int, 
        time_taken: int, 
        win: bool
    ):
        """
        Saves the performance as a future Ghost and updates the student's Arena Points.
        """
        # Save Ghost
        await db.execute("""
            INSERT INTO arena_ghosts (student_id, concept_id, score, time_taken)
            VALUES (?, ?, ?, ?)
        """, (student_id, concept_id, score, time_taken))

        # Update Points (Base + Win Bonus)
        points_earned = (score * 10) + (50 if win else 10)
        
        await db.execute("""
            INSERT INTO arena_stats (student_id, total_points, wins, losses)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(student_id) DO UPDATE SET 
                total_points = total_points + excluded.total_points,
                wins = wins + excluded.wins,
                losses = losses + excluded.losses
        """, (student_id, points_earned, 1 if win else 0, 0 if win else 1))

        await db.commit()
        return points_earned

    async def get_leaderboard(self, db: aiosqlite.Connection) -> list[dict]:
        """Returns the top 10 students by Arena Points."""
        cursor = await db.execute("""
            SELECT s.id, s.name, a.total_points, a.wins, a.losses 
            FROM arena_stats a
            JOIN students s ON a.student_id = s.id
            ORDER BY a.total_points DESC LIMIT 10
        """)
        return [dict(r) for r in await cursor.fetchall()]
