import logging
import random
import aiosqlite
from typing import Dict, Any, List

logger = logging.getLogger("onebuk.features.f16.game_factory")

class GameFactory:
    """Generates mini-game configurations from textbook concepts."""

    async def get_match_game(self, db: aiosqlite.Connection, book_id: int = 1) -> Dict[str, Any]:
        """Generates a Match-Pairs game: Concepts vs Definitions."""
        cursor = await db.execute("""
            SELECT concept_id, label, definition 
            FROM dynamic_nodes 
            WHERE book_id = ? AND definition IS NOT NULL AND definition != ''
            ORDER BY RANDOM() LIMIT 5
        """, (book_id,))
        rows = await cursor.fetchall()
        
        if len(rows) < 3:
            # Fallback mock data if DB has too few entries
            items = [
                {"id": "c1", "label": "Force", "val": "A push or pull acting on an object."},
                {"id": "c2", "label": "Mass", "val": "A measure of the amount of matter in an object."},
                {"id": "c3", "label": "Acceleration", "val": "The rate of change of velocity."}
            ]
        else:
            items = [{"id": r["concept_id"], "label": r["label"], "val": r["definition"]} for r in rows]

        # Return separate shuffled lists of terms and definitions
        terms = [{"id": item["id"], "text": item["label"]} for item in items]
        definitions = [{"id": item["id"], "text": item["val"]} for item in items]
        
        random.shuffle(terms)
        random.shuffle(definitions)

        return {
            "game_type": "match",
            "terms": terms,
            "definitions": definitions
        }

    async def get_sort_game(self, db: aiosqlite.Connection, book_id: int = 1) -> Dict[str, Any]:
        """Generates a sequencing game: Sort by difficulty or logic."""
        cursor = await db.execute("""
            SELECT concept_id, label, difficulty 
            FROM dynamic_nodes 
            WHERE book_id = ? AND difficulty IS NOT NULL
            ORDER BY RANDOM() LIMIT 4
        """, (book_id,))
        rows = await cursor.fetchall()

        if len(rows) < 3:
            items = [
                {"id": "d1", "label": "Kinematics Equations", "difficulty": 1},
                {"id": "d2", "label": "Newton's Second Law", "difficulty": 2},
                {"id": "d3", "label": "Conservation of Momentum", "difficulty": 3},
                {"id": "d4", "label": "Relativistic Mechanics", "difficulty": 5}
            ]
        else:
            items = [{"id": r["concept_id"], "label": r["label"], "difficulty": r["difficulty"]} for r in rows]

        # Sort correctly to establish target order
        sorted_items = sorted(items, key=lambda x: x["difficulty"])
        
        # Shuffle for presentation
        shuffled_items = items.copy()
        random.shuffle(shuffled_items)

        return {
            "game_type": "sort",
            "instruction": "Sort the concepts from easiest (1) to hardest (5) difficulty:",
            "items": shuffled_items,
            "correct_sequence": [item["id"] for item in sorted_items]
        }
