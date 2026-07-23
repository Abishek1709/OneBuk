import json
import logging
import math
from datetime import datetime, timezone
from typing import Dict, List, Tuple

logger = logging.getLogger("onebuk.acse")

class ACSEEngine:
    """
    Adaptive Cognitive Stabilization Engine (ACSE).
    Models non-uniform decay and predicts dependency collapse.
    """

    # Decay Half-lives (in hours)
    HALF_LIVES = {
        "recall": 48.0,        # Facts fade fast
        "conceptual": 240.0,   # Concepts stick longer
        "application": 96.0    # Application fades without practice
    }

    @staticmethod
    def calculate_decay(profile: Dict, last_updated_iso: str) -> Dict:
        """Calculates current mastery levels after non-uniform decay."""
        try:
            last_dt = datetime.fromisoformat(last_updated_iso.replace('Z', '+00:00'))
            now = datetime.now(timezone.utc)
            hours_passed = (now - last_dt).total_seconds() / 3600.0
        except:
            hours_passed = 0.0

        new_profile = {}
        for dimension, value in profile.items():
            if dimension in ACSEEngine.HALF_LIVES:
                half_life = ACSEEngine.HALF_LIVES[dimension]
                # Exponential decay formula: N(t) = N0 * (0.5 ^ (t/h))
                decayed_value = value * (0.5 ** (hours_passed / half_life))
                new_profile[dimension] = round(max(0.0, decayed_value), 3)
            else:
                new_profile[dimension] = value
        
        return new_profile

    @staticmethod
    def predict_instability(
        concept_id: str, 
        current_profile: Dict, 
        prerequisites: List[Dict]
    ) -> float:
        """
        Calculates future_instability_score (0.0 to 1.0).
        High score means the concept is at risk of 'collapsing'.
        """
        # 1. Internal Stability (Average of dimensions)
        internal_stability = sum(current_profile.values()) / len(current_profile) if current_profile else 0.0
        
        # 2. Dependency Stability
        if not prerequisites:
            dep_stability = 1.0
        else:
            # Weighting foundation nodes higher
            dep_stability = sum(p.get("readiness", 0.0) for p in prerequisites) / len(prerequisites)

        # 3. Future Instability = (1 - internal) * 0.4 + (1 - dep) * 0.6
        # Dependency weakness is the #1 predictor of future collapse
        instability_score = ((1.0 - internal_stability) * 0.4) + ((1.0 - dep_stability) * 0.6)
        
        return round(min(1.0, instability_score), 3)

    @staticmethod
    def get_stabilization_priority(nodes: List[Dict]) -> List[Dict]:
        """Ranks nodes by instability_score to prioritize interventions."""
        return sorted(nodes, key=lambda x: x.get("future_instability_score", 0), reverse=True)
