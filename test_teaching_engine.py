import json
import os
from MLKgraph.teaching.teaching_engine import TeachingEngine

def run_teaching_tests():
    # Clean persistence files for a fresh test
    for f in ["student_profiles.json", "analogy_metadata.json", "misconception_memory.json"]:
        if os.path.exists(f):
            os.remove(f)

    engine = TeachingEngine()
    results = []

    # CASE 1: ANTICIPATION (Predict Confusion)
    engine.cognitive_model._ensure_concept("S_pred", "Potential Difference")
    engine.cognitive_model._ensure_concept("S_pred", "Energy")
    engine.cognitive_model.profiles["S_pred"]["concepts"]["Potential Difference"]["clarity_score"] = 1.0
    engine.cognitive_model.profiles["S_pred"]["concepts"]["Energy"]["clarity_score"] = 1.0
    engine.cognitive_model.update_confusion("S_pred", "Voltage", "Current", 0.9)
    res1_incorrect = engine.generate_response({
        "recommended_action": "TARGETED_EXPLANATION",
        "concept": "Voltage",
        "status": "incorrect",
        "confusion": {"confused_with": "Current", "confidence": 0.85}
    }, "S_pred")
    results.append(("CASE 1: Prediction (Voltage vs Current)", res1_incorrect))

    # CASE 2: ROOT CAUSE (Dependency)
    engine.cognitive_model.update_concept_clarity("S_root", "Charge", 0.0) 
    engine.cognitive_model.profiles["S_root"]["concepts"]["Charge"]["clarity_score"] = 0.2
    res2 = engine.generate_response({
        "recommended_action": "TARGETED_EXPLANATION",
        "concept": "Electric Current",
        "status": "incorrect",
        "response_time": 20.0
    }, "S_root")
    results.append(("CASE 2: Root Cause (Charge before Current)", res2))

    # CASE 3: COGNITIVE OVERLOAD
    engine.cognitive_model._ensure_concept("S_load", "Material")
    engine.cognitive_model._ensure_concept("S_load", "Opposing Force")
    engine.cognitive_model.profiles["S_load"]["concepts"]["Material"]["clarity_score"] = 1.0
    engine.cognitive_model.profiles["S_load"]["concepts"]["Opposing Force"]["clarity_score"] = 1.0
    res3 = engine.generate_response({
        "recommended_action": "TARGETED_EXPLANATION",
        "concept": "Resistance",
        "status": "incorrect",
        "pattern": "repeated_failure",
        "response_time": 25.0 
    }, "S_load")
    results.append(("CASE 3: Cognitive Overload", res3))

    # CASE 5: BEHAVIOR DETECTION (Rote Learning)
    res5 = engine.generate_response({
        "recommended_action": "PROCEED",
        "concept": "Voltage",
        "status": "correct",
        "misconceptions": [{"type": "FLOW_CONFUSION"}],
        "response_time": 10.0
    }, "S_rote")
    results.append(("CASE 5: Behavior Detection (Rote Learning)", res5))

    # Clean up
    for f in ["student_profiles.json", "analogy_metadata.json", "misconception_memory.json"]:
        if os.path.exists(f):
            os.remove(f)
            
    return results

def print_result(case, response):
    print(f"\n=================================")
    print(f"--- {case} ---")
    print("\n[META OUTCOMES]")
    print(json.dumps(response.get("meta"), indent=2))
    print("\n[LAYERED EXPLANATIONS STRIPPED BY ARBITRATOR]")
    for layer, text in response.get("layers", {}).items():
        print(f"  [{layer.upper()}] {text}")

if __name__ == "__main__":
    print("RUNNING ARBITRATED COGNITIVE TUTOR TESTS...\n")
    all_results = run_teaching_tests()
    for case, res in all_results:
        print_result(case, res)
