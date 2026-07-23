import sqlite3
import datetime
from engine.db import get_connection

class StudentBrainModel:
    """The Cognitive Digital Twin that tracks specific micro-understandings."""
    
    # Mapping of misconception IDs into micro-skill impact
    MISCONCEPTION_IMPACT = {
        "inverse_relation_error": {"skill": "resistance_relation", "impact": -0.2},
        "formula_confusion": {"skill": "equation_application", "impact": -0.15},
        "unit_conversion_ignored": {"skill": "problem_solving_rigor", "impact": -0.1},
        "instrument_confusion": {"skill": "physical_awareness", "impact": -0.2},
        "protons_move_misconception": {"skill": "charge_physics", "impact": -0.25},
        "sign_confusion": {"skill": "charge_arithmetic", "impact": -0.1},
        "direct_proportionality_misconception": {"skill": "linearity_understanding", "impact": -0.2},
        "volume_conservation_ignored": {"skill": "geometric_resistance", "impact": -0.25},
        "parallel_circuit_confusion": {"skill": "circuit_topology", "impact": -0.2},
        "series_circuit_confusion": {"skill": "circuit_topology", "impact": -0.2},
    }

    # Prerequisite map for jumping back
    PREREQUISITE_MAP = {
        "resistance_relation": "EC_04", # Needs to review Resistance
        "charge_physics": "EC_01",      # Needs to review Electric Charge
        "circuit_topology": "EC_06",    # Needs to review Series/Parallel
        "equation_application": "EC_05", # Needs to review Ohm's Law
    }

    def __init__(self, student_id):
        self.student_id = student_id

    def update_micro_skill(self, node_id, misconception_id):
        """Processes a specific error and updates the micro-skill score."""
        if misconception_id not in self.MISCONCEPTION_IMPACT:
            return None

        impact_data = self.MISCONCEPTION_IMPACT[misconception_id]
        skill_key = impact_data["skill"]
        impact = impact_data["impact"]

        conn = get_connection()
        cursor = conn.cursor()

        # 1. Fetch current score or initialize
        cursor.execute("""
            SELECT score FROM student_micro_understandings 
            WHERE student_id = ? AND node_id = ? AND skill_key = ?
        """, (self.student_id, node_id, skill_key))
        
        row = cursor.fetchone()
        current_score = row["score"] if row else 0.5
        
        # 2. Apply impact (clamped 0 to 1)
        new_score = max(0.0, min(1.0, current_score + impact))
        
        # 3. Save
        now = datetime.datetime.now().isoformat()
        cursor.execute("""
            INSERT INTO student_micro_understandings (student_id, node_id, skill_key, score, last_updated)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(student_id, node_id, skill_key) DO UPDATE SET
            score = excluded.score,
            last_updated = excluded.last_updated
        """, (self.student_id, node_id, skill_key, new_score, now))
        
        conn.commit()
        conn.close()
        
        return {"skill": skill_key, "new_score": new_score}

    def check_for_traversal_jump(self, node_id, misconception_id):
        """Determines if the student needs to jump back to a prerequisite."""
        if misconception_id not in self.MISCONCEPTION_IMPACT:
            return None

        impact_data = self.MISCONCEPTION_IMPACT[misconception_id]
        skill_key = impact_data["skill"]
        
        # Fetch current score
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT score FROM student_micro_understandings 
            WHERE student_id = ? AND node_id = ? AND skill_key = ?
        """, (self.student_id, node_id, skill_key))
        
        row = cursor.fetchone()
        conn.close()
        
        if row and row["score"] < 0.3: # Threshold for critical failure
            target_prereq = self.PREREQUISITE_MAP.get(skill_key)
            if target_prereq and target_prereq != node_id:
                return {
                    "type": "JUMP_BACK",
                    "target_node": target_prereq,
                    "reason": f"Critical misunderstanding of {skill_key.replace('_', ' ')} detected."
                }
        
        return None

    def get_cognitive_profile(self):
        """Returns a full dictionary of the student's micro-understandings."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT node_id, skill_key, score FROM student_micro_understandings
            WHERE student_id = ?
        """, (self.student_id,))
        
        rows = cursor.fetchall()
        conn.close()
        
        profile = {}
        for r in rows:
            nid = r["node_id"]
            if nid not in profile: profile[nid] = {}
            profile[nid][r["skill_key"]] = r["score"]
            
        return profile
