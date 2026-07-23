import sqlite3
import json
import os
from datetime import datetime

class CompanionBrain:
    """The AI Companion's Digital Twin - Mirroring Student Growth."""
    
    def __init__(self, student_id):
        self.student_id = student_id
        self.db_path = 'ai_learning_engine/data/student.db'
        self._init_companion_tables()

    def _init_companion_tables(self):
        """Initializes the AI's own mastery tables."""
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS ai_companion_state (
                student_id TEXT,
                node_id TEXT,
                pedagogical_mastery FLOAT DEFAULT 0.0,
                discovery_status TEXT DEFAULT 'UNKNOWN',
                explanation_count INTEGER DEFAULT 0,
                last_reflection TEXT,
                PRIMARY KEY (student_id, node_id)
            )
        """)
        conn.commit()
        conn.close()

    def get_ai_mastery_for_node(self, node_id):
        """Checks how 'well' the AI understands a specific node pedagogy."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        row = conn.execute("SELECT pedagogical_mastery FROM ai_companion_state WHERE student_id = ? AND node_id = ?", (self.student_id, node_id)).fetchone()
        conn.close()
        return row['pedagogical_mastery'] if row else 0.0

    def sync_growth(self, node_id, student_correct, doubt_resolved=False):
        """
        Updates the AI's internal state.
        If the student masters a node, the AI's understanding of how to teach it grows.
        """
        conn = sqlite3.connect(self.db_path)
        
        # Ensure row exists
        conn.execute("INSERT OR IGNORE INTO ai_companion_state (student_id, node_id) VALUES (?, ?)", (self.student_id, node_id))
        
        growth_step = 0.05
        if student_correct: growth_step += 0.05
        if doubt_resolved: growth_step += 0.15 # Massive growth for successful doubt clearing
        
        conn.execute("""
            UPDATE ai_companion_state 
            SET pedagogical_mastery = MIN(1.0, pedagogical_mastery + ?),
                explanation_count = explanation_count + 1,
                last_reflection = ?
            WHERE student_id = ? AND node_id = ?
        """, (growth_step, datetime.now().isoformat(), self.student_id, node_id))
        
        conn.commit()
        conn.close()

    def get_companion_mood(self):
        """Returns a mood based on average mastery/alignment."""
        # Simple for now: If average mastery > 0.5, 'Confident Explorer'
        return "🤝 Steady Companion"
