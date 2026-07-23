import aiosqlite
import logging
from typing import Dict

logger = logging.getLogger("onebuk.core.mastery")

class MasteryTracker:
    """
    Central service for reading and updating student mastery state.
    """
    
    async def get_student_mastery(self, db: aiosqlite.Connection, student_id: int) -> Dict[str, float]:
        """
        Returns a dictionary mapping concept_id -> mastery_level (0.0 to 1.0)
        """
        cursor = await db.execute(
            "SELECT concept_id, level FROM mastery WHERE student_id = ?", 
            (student_id,)
        )
        return {r["concept_id"]: r["level"] for r in await cursor.fetchall()}
        
    async def update_mastery(self, db: aiosqlite.Connection, student_id: int, concept_id: str, new_level: float):
        """
        Updates a student's mastery level for a specific concept.
        """
        await db.execute("""
            INSERT INTO mastery (student_id, concept_id, level)
            VALUES (?, ?, ?)
            ON CONFLICT(student_id, concept_id) DO UPDATE SET level = excluded.level
        """, (student_id, concept_id, new_level))
        await db.commit()
        logger.info(f"Updated mastery for student {student_id}, concept {concept_id} to {new_level}")

    async def get_class_mastery_heatmap(self, db: aiosqlite.Connection) -> list[dict]:
        """
        Returns an aggregated view of the entire class's mastery (used by F15 Teacher Command).
        """
        # This will be expanded later
        return []
