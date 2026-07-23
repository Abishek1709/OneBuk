"""
IAECLS -- Prompt Bias Tracker (Feedback Loop)
------------------------------------------------
Tracks recurring LLM extraction failures and adjusts prompt weights
to improve future extraction accuracy over time.
"""

import os
import json

BIAS_FILE = "DATA/prompt_bias_state.json"


class PromptBiasTracker:
    """Tracks extraction error patterns and adjusts prompt emphasis."""

    def __init__(self):
        self.state = self._load_state()

    def _load_state(self):
        if os.path.exists(BIAS_FILE):
            try:
                with open(BIAS_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {
            "formula_errors": 0,
            "definition_errors": 0,
            "relationship_errors": 0,
            "misconception_gaps": 0,
            "total_extractions": 0,
            "prompt_weights": {
                "formula_emphasis": 1.0,
                "definition_emphasis": 1.0,
                "relationship_emphasis": 1.0,
                "misconception_emphasis": 1.0
            }
        }

    def _save_state(self):
        os.makedirs(os.path.dirname(BIAS_FILE), exist_ok=True)
        with open(BIAS_FILE, "w", encoding="utf-8") as f:
            json.dump(self.state, f, indent=2)

    def record_extraction(self, validation_errors):
        """Record errors from a validation pass and adjust weights."""
        self.state["total_extractions"] += 1

        for err in validation_errors:
            err_type = err.get("type", "")
            if "formula" in err_type:
                self.state["formula_errors"] += 1
            elif "definition" in err_type or "missing_definition" in err_type:
                self.state["definition_errors"] += 1
            elif "dependency" in err_type or "cyclic" in err_type:
                self.state["relationship_errors"] += 1
            elif "misconception" in err_type:
                self.state["misconception_gaps"] += 1

        self._recalculate_weights()
        self._save_state()

    def _recalculate_weights(self):
        """Increase prompt emphasis for categories with high error rates."""
        total = max(1, self.state["total_extractions"])
        weights = self.state["prompt_weights"]

        # If formula errors > 20% of extractions, boost formula emphasis
        if self.state["formula_errors"] / total > 0.2:
            weights["formula_emphasis"] = min(2.0, weights["formula_emphasis"] + 0.1)
        else:
            weights["formula_emphasis"] = max(0.8, weights["formula_emphasis"] - 0.05)

        if self.state["definition_errors"] / total > 0.2:
            weights["definition_emphasis"] = min(2.0, weights["definition_emphasis"] + 0.1)
        else:
            weights["definition_emphasis"] = max(0.8, weights["definition_emphasis"] - 0.05)

        if self.state["relationship_errors"] / total > 0.15:
            weights["relationship_emphasis"] = min(2.0, weights["relationship_emphasis"] + 0.1)
        else:
            weights["relationship_emphasis"] = max(0.8, weights["relationship_emphasis"] - 0.05)

        if self.state["misconception_gaps"] / total > 0.3:
            weights["misconception_emphasis"] = min(2.0, weights["misconception_emphasis"] + 0.15)

    def get_prompt_modifier(self):
        """Return a string that can be appended to extraction prompts."""
        weights = self.state["prompt_weights"]
        modifiers = []

        if weights["formula_emphasis"] > 1.2:
            modifiers.append("PAY EXTRA ATTENTION to extracting mathematical formulas and equations.")
        if weights["definition_emphasis"] > 1.2:
            modifiers.append("ENSURE every concept has a clear, complete definition.")
        if weights["relationship_emphasis"] > 1.2:
            modifiers.append("Be thorough in extracting prerequisite and dependency relationships.")
        if weights["misconception_emphasis"] > 1.2:
            modifiers.append("Look for common student mistakes and misconceptions in the text.")

        return " ".join(modifiers) if modifiers else ""

    def get_stats(self):
        """Return current tracking stats."""
        return dict(self.state)


# Singleton
prompt_bias_tracker = PromptBiasTracker()
