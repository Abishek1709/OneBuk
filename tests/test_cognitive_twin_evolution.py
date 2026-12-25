import pytest
from pathlib import Path
from backend.core.student_brain import StudentBrain
from backend.core.twin_sandbox import TwinSandbox

DB_PATH = Path("DATABASE/onebuk.db")

def test_cognitive_twin_profile_synthesis():
    """Verify StudentBrain generates multi-dimensional Cognitive Twin profile."""
    sb = StudentBrain(DB_PATH)
    profile = sb.get_cognitive_twin_profile(student_id=1)

    assert profile["profile_version"] == "2.0.0-COGNITIVE-TWIN"
    assert "knowledge_state" in profile
    assert profile["knowledge_state"]["total_concepts_tracked"] > 0
    assert "memory_dynamics" in profile
    assert "learning_strategies" in profile
    assert "independence_ratio" in profile["learning_strategies"]
    assert "epistemic_bounds" in profile
    assert "confidence_interval" in profile["epistemic_bounds"]

def test_twin_sandbox_simulation_isolation():
    """Verify TwinSandbox projects study plan progression without mutating real evidence."""
    sb = StudentBrain(DB_PATH)
    sandbox = TwinSandbox(DB_PATH)

    # Record real state before
    real_before = sb.get_concept_state(student_id=1, concept_id="EC_05")
    p_before = real_before["p_learned"]

    # Run sandbox simulation for 4 weeks
    result = sandbox.simulate_study_plan(
        student_id=1,
        target_concepts=["EC_05"],
        hours_per_week=6.0,
        duration_weeks=4
    )

    assert result["real_evidence_mutated"] is False
    assert "projected_outcomes" in result
    assert "EC_05" in result["projected_outcomes"]
    proj_outcome = result["projected_outcomes"]["EC_05"]
    assert proj_outcome["projected_p_learned"] >= p_before

    # Verify real state after is completely untouched
    real_after = sb.get_concept_state(student_id=1, concept_id="EC_05")
    assert real_after["p_learned"] == p_before
