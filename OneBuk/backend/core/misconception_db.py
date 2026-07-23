import json
from pathlib import Path
from config import settings

class MisconceptionEngine:
    """Loads misconception taxonomy and evaluates diagnostic answers."""

    def __init__(self):
        try:
            with open(settings.MISCONCEPTIONS_PATH, encoding="utf-8") as f:
                data = json.load(f)
            self.misconceptions: list[dict] = data["misconceptions"]
        except (FileNotFoundError, json.JSONDecodeError):
            self.misconceptions = []
            
        self.by_id: dict[str, dict] = {m["id"]: m for m in self.misconceptions}

    def get_diagnostic_questions(self) -> list[dict]:
        """Return 20 questions for the diagnostic probe (first 20 misconceptions)."""
        questions = []
        for m in self.misconceptions[:20]:
            questions.append({
                "id": m["id"],
                "question": m["diagnostic_question"],
                "options": m["options"],
            })
        return questions

    def evaluate_diagnostic(self, answers: dict[str, str]) -> dict[str, float]:
        """
        answers: {misconception_id: selected_option_letter}
        Returns: {misconception_id: belief_strength}
          1.0 = strong misconception, 0.0 = correct belief
        """
        belief_map = {}
        for m in self.misconceptions[:20]:
            mid = m["id"]
            selected = answers.get(mid, "")
            correct = m["correct_option"]
            misconception_opts = m["misconception_options"]

            if selected == correct:
                belief_map[mid] = 0.0   # Correct answer — no misconception
            elif selected in misconception_opts:
                belief_map[mid] = 1.0   # Classic misconception held
            elif selected:
                belief_map[mid] = 0.5   # Wrong but not the common misconception
            else:
                belief_map[mid] = 0.5   # No answer — uncertain

        return belief_map

    def get_misconceptions_for_concept(self, concept_id: str) -> list[dict]:
        """Return misconceptions related to a given concept."""
        return [m for m in self.misconceptions
                if concept_id in m.get("prerequisite_concepts", [])]

    def get_active_misconceptions(self, belief_map: dict[str, float]) -> list[dict]:
        """Return misconceptions with belief_strength >= 0.5."""
        active = []
        for mid, strength in belief_map.items():
            if strength >= 0.5 and mid in self.by_id:
                m = self.by_id[mid].copy()
                m["belief_strength"] = strength
                active.append(m)
        return active
