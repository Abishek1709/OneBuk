import logging
from typing import Dict, Any

logger = logging.getLogger("onebuk.core.signals")

class SignalDetector:
    """
    Detects cognitive and emotional states from user interaction patterns.
    Used by:
    - F01: Confusion Companion (proactive intervention)
    - F04: Writing Workshop (block detection)
    - F22: Mindful Pause (distress/overload detection)
    """

    def analyze_interaction_signals(self, session_data: Dict[str, Any]) -> Dict[str, bool]:
        """
        Heuristic analysis of interaction data.
        Expected session_data keys: idle_time_seconds, backspaces_count, re_read_count, etc.
        """
        idle_time = session_data.get("idle_time_seconds", 0)
        backspaces = session_data.get("backspaces_count", 0)
        re_reads = session_data.get("re_read_count", 0)
        
        signals = {
            "is_confused": False,
            "is_blocked": False,
            "is_distressed": False
        }
        
        # F01: Confusion heuristics
        if idle_time > 60 or re_reads > 2:
            signals["is_confused"] = True
            
        # F04: Writer's block heuristics
        if idle_time > 120 and backspaces > 10:
            signals["is_blocked"] = True
            
        # F22: Emotional overload / distress heuristics
        # 8 mins (480s) idle + repeated deletion
        if idle_time > 480 and backspaces > 30:
            signals["is_distressed"] = True
            
        return signals
