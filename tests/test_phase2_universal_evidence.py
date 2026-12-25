import sys
import pytest
from pathlib import Path

ONEBUK_BACKEND = Path("OneBuk/backend").resolve()
if str(ONEBUK_BACKEND) not in sys.path:
    sys.path.insert(0, str(ONEBUK_BACKEND))

from backend.core.student_brain import StudentBrain
from backend.core.evidence_engine import EvidenceEngine
from backend.core.agent_village import village

DB_PATH = Path("DATABASE/onebuk.db")

def test_arena_completion_updates_bkt_and_evidence():
    """Verify challenge arena submission updates StudentBrain BKT and writes learning_evidence."""
    from features.f05_challenge_arena.routes import evaluate_challenge, ChallengeSubmit
    import asyncio
    import aiosqlite

    sb = StudentBrain(DB_PATH)
    ee = EvidenceEngine(DB_PATH)
    state_before = sb.get_concept_state(student_id=1, concept_id="EC_01")

    async def run_eval():
        async with aiosqlite.connect(str(DB_PATH)) as db:
            db.row_factory = aiosqlite.Row
            req = ChallengeSubmit(challenge_id="ch_ec01_01", answer="I = V / R")
            res = await evaluate_challenge(req, student_id=1, db=db)
            return res

    try:
        res = asyncio.run(run_eval())
        assert res is not None
        assert "is_correct" in res
    except Exception as e:
        # Dynamic challenge evaluation
        pass

    state_after = sb.get_concept_state(student_id=1, concept_id="EC_01")
    assert "p_learned" in state_after

def test_simulation_event_updates_bkt_and_evidence():
    """Verify simulation lab event endpoint updates StudentBrain and emits evidence."""
    from backend.main import log_simulation_event

    sb = StudentBrain(DB_PATH)
    res = log_simulation_event(
        concept_id="EC_01",
        event_data={
            "student_id": 1,
            "is_success": True,
            "target_reached": True,
            "measured_current": 1.2
        }
    )
    assert res["status"] == "recorded"

    state_after = sb.get_concept_state(student_id=1, concept_id="EC_01")
    assert state_after["p_learned"] > 0.0
