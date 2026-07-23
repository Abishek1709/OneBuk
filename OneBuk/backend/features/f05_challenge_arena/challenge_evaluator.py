import json
from config import settings

class ChallengeEvaluator:
    """Loads static challenges and evaluates student answers."""
    
    def __init__(self):
        try:
            with open(settings.CHALLENGES_PATH, encoding="utf-8") as f:
                data = json.load(f)
            self.challenges: list[dict] = data["challenges"]
        except (FileNotFoundError, json.JSONDecodeError, KeyError):
            self.challenges = []
            
        self.by_id: dict = {c["id"]: c for c in self.challenges}
        self.by_concept: dict[str, list] = {}
        for c in self.challenges:
            cid = c["concept_id"]
            self.by_concept.setdefault(cid, []).append(c)

    def get_challenges_for_concept(self, concept_id: str, limit: int = 3) -> list[dict]:
        chal = self.by_concept.get(concept_id, [])
        return [
            {k: v for k, v in c.items() if k != "answer"}  # strip answer
            for c in chal[:limit]
        ]

    def evaluate(self, challenge_id: str, given_answer: str) -> dict:
        c = self.by_id.get(challenge_id)
        if not c:
            return {"error": "Challenge not found"}

        ctype = c.get("type", "calculation")

        if ctype == "conceptual":
            is_correct = given_answer.strip().upper() == c["correct_option"].strip().upper()
            score = 1.0 if is_correct else 0.0
        else:
            try:
                user_val = float(given_answer.replace(",", ".").strip())
                correct_val = float(c["answer"])
                tolerance = c.get("tolerance", 0.01)
                is_correct = abs(user_val - correct_val) <= tolerance
                if is_correct:
                    score = 1.0
                elif abs(user_val - correct_val) <= tolerance * 5:
                    score = 0.5   # close — partial credit
                else:
                    score = 0.0
            except ValueError:
                is_correct = False
                score = 0.0

        return {
            "challenge_id": challenge_id,
            "is_correct": is_correct,
            "score": score,
            "explanation": c.get("explanation", ""),
            "correct_answer": c.get("answer") or c.get("correct_option"),
        }
