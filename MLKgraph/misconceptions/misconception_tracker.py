from .persistence import PersistenceManager

class MisconceptionTracker:
    """Tracks student attempts over time to identify behavioral patterns."""
    
    def __init__(self, filepath="misconception_memory.json", history_limit=5):
        self.persistence = PersistenceManager(filepath)
        self.memory = self.persistence.load()
        self.limit = history_limit
        
    def record_attempt(self, student_id: str, concept: str, is_correct: bool):
        if student_id not in self.memory:
            self.memory[student_id] = {}
        if concept not in self.memory[student_id]:
            self.memory[student_id][concept] = []
            
        history = self.memory[student_id][concept]
        history.append(is_correct)
        
        # O(1) memory bound per concept
        if len(history) > self.limit:
            history.pop(0)
            
        self.persistence.save(self.memory)
        
    def analyze_pattern(self, student_id: str, concept: str) -> dict:
        """
        Analyzes the recent history to assign a pattern and an action score.
        Score impacts the Decision Engine. Positive scores mean worse understanding.
        """
        if student_id not in self.memory or concept not in self.memory[student_id]:
            return {"pattern": None, "score": 0}
            
        history = self.memory[student_id][concept]
        
        # Helpers for checking recent sub-windows
        last_3 = history[-3:] if len(history) >= 3 else []
        last_4 = history[-4:] if len(history) >= 4 else []
        
        # 1. Mastered (3 consecutive correct) -> Very negative score (good thing)
        if len(last_3) == 3 and all(last_3):
            return {"pattern": "mastered", "score": -2}
            
        # 2. Repeated Failure (3 consecutive incorrect) -> Forces deep reteach intervention
        if len(last_3) == 3 and not any(last_3):
            return {"pattern": "repeated_failure", "score": 3}
            
        # 3. Slow Learning (Mostly incorrect recently, e.g. 3 of last 4 wrong)
        if len(last_4) == 4 and last_4.count(False) >= 3 and not all(x == False for x in last_4):
             return {"pattern": "slow_learning", "score": 2}   
             
        # 4. Recovery (Wrong -> Wrong -> Correct)
        if len(last_3) == 3 and last_3 == [False, False, True]:
             return {"pattern": "recovery", "score": -1}
             
        # 5. Unstable (Mixed correct and incorrect) - Just requires gentle monitoring
        if len(history) >= 2 and True in history and False in history:
            return {"pattern": "unstable", "score": 1}

        # Catch-all
        return {"pattern": None, "score": 0}
