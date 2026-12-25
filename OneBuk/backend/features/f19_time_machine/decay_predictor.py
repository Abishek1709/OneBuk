import json
from datetime import datetime, timezone
from typing import Dict, List, Any
import aiosqlite
from features.f01_companion.acse_engine import ACSEEngine

class DecayPredictor:
    """Predicts mastery decay and schedules reviews."""

    @staticmethod
    def parse_iso_time(time_str: str) -> datetime:
        if not time_str:
            return datetime.now(timezone.utc)
        try:
            dt = datetime.fromisoformat(time_str.replace('Z', '+00:00'))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt
        except ValueError:
            return datetime.now(timezone.utc)

    async def get_student_decay_forecast(self, db: aiosqlite.Connection, student_id: int, days_ahead: int = 14) -> List[Dict[str, Any]]:
        """Predicts concept masteries over the next days_ahead days."""
        # Get all concept nodes
        cursor = await db.execute("""
            SELECT m.concept_id, n.label, n.topic, m.level, m.cognitive_profile, m.updated_at
            FROM mastery m
            JOIN dynamic_nodes n ON m.concept_id = n.concept_id
            WHERE m.student_id = ?
        """, (student_id,))
        
        masteries = await cursor.fetchall()
        forecast = []
        now = datetime.now(timezone.utc)
        
        for row in masteries:
            concept_id = row["concept_id"]
            label = row["label"]
            topic = row["topic"]
            current_level = row["level"]
            updated_at_str = row["updated_at"]
            
            try:
                profile = json.loads(row["cognitive_profile"] or "{}")
            except:
                profile = {}
                
            # Default profile if empty
            if not profile:
                profile = {"recall": current_level, "conceptual": current_level, "application": current_level}
                
            updated_at = self.parse_iso_time(updated_at_str)
            hours_since_update = (now - updated_at).total_seconds() / 3600.0
            
            # Predict decay for each day interval
            day_predictions = []
            for day in range(0, days_ahead + 1):
                target_hours = hours_since_update + (day * 24.0)
                # Calculate decayed profile manually to support future offset
                decayed_profile = {}
                for dimension, value in profile.items():
                    if dimension in ACSEEngine.HALF_LIVES:
                        half_life = ACSEEngine.HALF_LIVES[dimension]
                        decayed_val = value * (0.5 ** (target_hours / half_life))
                        decayed_profile[dimension] = max(0.0, decayed_val)
                    else:
                        decayed_profile[dimension] = value
                
                # Average profile value to get predicted level
                predicted_level = sum(decayed_profile.values()) / len(decayed_profile) if decayed_profile else 0.0
                day_predictions.append({
                    "day": day,
                    "level": round(predicted_level, 3)
                })
                
            # Determine when it collapses below threshold (e.g. 0.5)
            collapse_day = None
            for p in day_predictions:
                if p["level"] < 0.5:
                    collapse_day = p["day"]
                    break
                    
            forecast.append({
                "concept_id": concept_id,
                "label": label,
                "topic": topic,
                "current_level": current_level,
                "decay_curve": day_predictions,
                "collapse_day": collapse_day, # Day when it drops below 0.5, or None if it remains high
                "days_until_rescue": collapse_day if collapse_day is not None else days_ahead + 1
            })
            
        # Sort by urgency (earliest collapse first)
        forecast.sort(key=lambda x: x["days_until_rescue"])
        return forecast

    async def get_rescue_list(self, db: aiosqlite.Connection, student_id: int) -> List[Dict[str, Any]]:
        """Returns concepts that are currently below 0.5 or collapsing within 2 days."""
        forecast = await self.get_student_decay_forecast(db, student_id, days_ahead=2)
        rescue_list = [
            f for f in forecast 
            if f["current_level"] < 0.5 or (f["collapse_day"] is not None and f["collapse_day"] <= 2)
        ]
        return rescue_list
