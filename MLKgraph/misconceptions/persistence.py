import json
import os

class PersistenceManager:
    """Manages saving and loading misconception data to JSON for session continuity."""
    
    def __init__(self, filepath="misconception_memory.json"):
        self.filepath = filepath

    def save(self, data):
        with open(self.filepath, "w") as f:
            json.dump(data, f, indent=2)

    def load(self):
        if not os.path.exists(self.filepath):
            return {}
        with open(self.filepath, "r") as f:
            return json.load(f)
