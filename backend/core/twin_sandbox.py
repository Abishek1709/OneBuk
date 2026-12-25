"""
OneBuk / IAECLS — Hypothetical Digital Cognitive Twin Sandbox
=============================================================
Provides a strictly isolated in-memory simulation sandbox to project hypothetical
learning trajectories without mutating real student learning evidence or BKT states.
"""

import math
from typing import Dict, List, Any
from pathlib import Path
from backend.core.student_brain import StudentBrain

class TwinSandbox:
    """
    Hypothetical Digital Twin simulation sandbox.
    Projects what-if learning paths without persisting to SQLite.
    """

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.brain = StudentBrain(db_path)

    def simulate_study_plan(
        self,
        student_id: int,
        target_concepts: List[str],
        hours_per_week: float = 5.0,
        duration_weeks: int = 4
    ) -> Dict[str, Any]:
        """
        Simulates what-if study scenario:
        Estimates mastery progression and prerequisite unlocks over the duration.
        """
        # Load baseline snapshot from authoritative database
        baseline = {}
        for cid in target_concepts:
            state = self.brain.get_concept_state(student_id, cid)
            baseline[cid] = {
                "p_learned": float(state.get("p_learned", 0.20)),
                "memory_stability": float(state.get("memory_stability", 0.80)),
                "mastery_score": float(state.get("mastery_score", 16.0))
            }

        total_study_hours = hours_per_week * duration_weeks
        hours_per_concept = total_study_hours / max(1, len(target_concepts))

        # In-memory projection
        projected = {}
        unlocked = []

        for cid, state in baseline.items():
            curr_p = state["p_learned"]
            curr_s = state["memory_stability"]

            # Assume 1 study hour yields approx 3 verified learning interactions
            simulated_interactions = int(hours_per_concept * 3)
            p_step = curr_p
            s_step = curr_s

            for _ in range(simulated_interactions):
                # Simulated Bayesian transition: P(L) -> P(L) + (1-P(L))*0.15*0.85
                p_step = min(0.99, p_step + (1.0 - p_step) * 0.12)
                s_step = min(1.00, s_step + 0.05 * (1.0 - s_step))

            proj_mastery = round(p_step * s_step * 100.0, 1)
            projected[cid] = {
                "initial_mastery": state["mastery_score"],
                "projected_p_learned": round(p_step, 4),
                "projected_stability": round(s_step, 4),
                "projected_mastery": proj_mastery,
                "delta_mastery": round(proj_mastery - state["mastery_score"], 1)
            }

            if proj_mastery >= 75.0 and state["mastery_score"] < 75.0:
                unlocked.append(cid)

        return {
            "student_id": student_id,
            "simulation_mode": "HYPOTHETICAL_SANDBOX_STRICTLY_ISOLATED",
            "real_evidence_mutated": False,
            "parameters": {
                "target_concepts": target_concepts,
                "hours_per_week": hours_per_week,
                "duration_weeks": duration_weeks,
                "total_study_hours": total_study_hours
            },
            "projected_outcomes": projected,
            "newly_unlocked_concepts": unlocked,
            "summary": f"Allocating {hours_per_week} hrs/week over {duration_weeks} weeks is projected to advance {len(target_concepts)} concepts by an average of +{round(sum(p['delta_mastery'] for p in projected.values()) / max(1, len(projected)), 1)}% mastery."
        }
