import json
import os
import shutil
from MLKgraph.misconceptions import MisconceptionEngine

# Mock Graph for Testing
class MockGraph:
    def __init__(self):
        self.concept_list = ["Electric Current", "Voltage", "Resistance", "Power"]
        import numpy as np
        self.concept_vectors = [np.zeros(384) for _ in self.concept_list]
        
    def get_dependencies(self, concept):
        if concept == "Voltage": return ["Electric Current"]
        return []
        
    def get_next_concept(self, concept):
        if concept == "Electric Current": return ["Voltage"]
        return []

def run_misconception_tests():
    # Temporarily clear persistence memory
    if os.path.exists("misconception_memory.json"):
        os.remove("misconception_memory.json")

    graph = MockGraph()
    engine = MisconceptionEngine(graph)
    results = []

    def log_test(name, student_id, concept, answer, is_correct):
        res = engine.analyze(student_id, concept, answer, is_correct)
        results.append({
            "name": name,
            "student_id": student_id,
            "concept": concept,
            "answer": answer,
            "is_correct": is_correct,
            "output": res
        })

    # TestCase 1
    log_test("Rule Detection", "S1", "Electric Current", "Current is stored in the battery", False)
    # TestCase 2
    log_test("Confusion + Rule", "S2", "Voltage", "Voltage flows like current through the wire", False)
    # TestCase 3
    log_test("Weak Signal", "S3", "Electric Current", "I think something moves", False)
    # TestCase 4
    log_test("Attempt 1", "S4", "Electric Current", "electrons go away", False)
    log_test("Attempt 2", "S4", "Electric Current", "current is used", False)
    log_test("Repeated Failure", "S4", "Electric Current", "i don't know", False)
    # TestCase 5
    log_test("Recovery 1", "S5", "Voltage", "flows", False)
    log_test("Recovery 2", "S5", "Voltage", "voltage moves", False)
    log_test("Recovery Mode", "S5", "Voltage", "Voltage is the push across the circuit", True)
    # TestCase 6
    log_test("Stable Correct", "S6", "Electric Current", "current flows", True)
    log_test("Unstable Pattern", "S6", "Electric Current", "current is stored", False)

    # Clean up memory
    if os.path.exists("misconception_memory.json"):
        os.remove("misconception_memory.json")
        
    return results

if __name__ == "__main__":
    print("🧪 RUNNING MISCONCEPTION ENGINE TESTS...\n")
    all_results = run_misconception_tests()
    for r in all_results:
        print(f"\n[{r['name'].upper()}]")
        print(f"Student: {r['student_id']} | Concept: {r['concept']} | Answer: '{r['answer']}' | Correct: {r['is_correct']}")
        print("OUTPUT:", json.dumps(r['output'], indent=2))
        print("-" * 50)
