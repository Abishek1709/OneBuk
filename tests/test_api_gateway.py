"""
OneBuk / IAECLS — API Gateway & Coach Streaming Integration Tests (Slice 2)
===========================================================================
Validates:
1. Health & Telemetry endpoint (SQLite status, memory RSS)
2. Closed-loop MCQ evaluation via REST API
3. MNA Circuit simulation solving via REST API
4. Server-Sent Events (SSE) Coach dialogue token streaming
5. Multi-dimensional Student Brain state inspection
6. Knowledge Graph DAG topology and dynamic unlocks
7. Socratic Shield invariance (zero leaked direct solutions)
"""

import sys
import json
import unittest
from pathlib import Path
from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.main import app, DB_PATH
from scripts.init_canonical_db import init_db


class TestAPIGatewaySlice2(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        # Ensure database is initialized
        if not DB_PATH.exists():
            init_db()
        cls.client = TestClient(app)

    def test_01_health_endpoint(self):
        """Validates system health, database connectivity, and RAM headroom."""
        response = self.client.get("/api/v1/health")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "healthy")
        self.assertTrue(data["database_connected"])
        self.assertLess(data["memory_rss_mb"], 250.0) # well within Pi 4 budget

    def test_02_mcq_interaction_closed_loop(self):
        """Tests complete closed-loop MCQ evaluation and Coach response via REST."""
        payload = {
            "student_id": 301,
            "session_id": "sess_api_01",
            "concept_id": "EC_05",
            "question_id": "q_ohm_api",
            "selected_answer_text": "I = V / R; current is proportional to voltage",
            "is_correct": True,
            "response_time_seconds": 18.0,
            "hints_requested": 0
        }

        response = self.client.post("/api/v1/interact/mcq", json=payload)
        self.assertEqual(response.status_code, 200)
        data = response.json()

        self.assertIn("cycle_id", data)
        self.assertIn("decision_id", data)
        self.assertEqual(data["evidence"]["signal_type"], "CONCEPTUAL_SUCCESS")
        self.assertGreater(data["state_after"]["mastery_score"], 0.0)
        self.assertIn("coach_message", data)
        self.assertGreater(len(data["coach_message"]), 10)
        self.assertFalse(data["intervention"]["allow_direct_answer"])

    def test_03_mcq_misconception_socratic_counterexample(self):
        """Tests that a misconception triggers Socratic counterexample from Coach."""
        payload = {
            "student_id": 302,
            "session_id": "sess_api_02",
            "concept_id": "EC_06",
            "question_id": "q_series_misc",
            "selected_answer_text": "The current is used up by the first resistor",
            "is_correct": False,
            "response_time_seconds": 14.0,
            "hints_requested": 0
        }

        response = self.client.post("/api/v1/interact/mcq", json=payload)
        self.assertEqual(response.status_code, 200)
        data = response.json()

        self.assertEqual(data["diagnosis"]["diagnosis_type"], "SYSTEMATIC_MISCONCEPTION")
        self.assertEqual(data["intervention"]["strategy"], "SOCRATIC_COUNTEREXAMPLE")
        self.assertIn("electrons", data["coach_message"].lower())
        self.assertFalse(data["intervention"]["allow_direct_answer"])

    def test_04_simulation_interaction_mna(self):
        """Tests interactive simulation endpoint running MNA solver and updating Brain."""
        payload = {
            "student_id": 303,
            "session_id": "sess_api_03",
            "concept_id": "EC_07",
            "task_id": "SIM_API_01",
            "circuit_components": [
                {"id": "B1", "type": "Battery", "value": 12.0, "node_pos": "1", "node_neg": "0"},
                {"id": "R1", "type": "Resistor", "value": 6.0, "node_pos": "1", "node_neg": "0"},
                {"id": "R2", "type": "Resistor", "value": 6.0, "node_pos": "1", "node_neg": "0"}
            ],
            "target_current": 4.0
        }

        response = self.client.post("/api/v1/interact/simulation", json=payload)
        self.assertEqual(response.status_code, 200)
        data = response.json()

        self.assertIn("observation", data)
        solver_out = data["observation"]["solver_output"]
        self.assertTrue(solver_out["kcl_verified"])
        self.assertTrue(solver_out["is_target_met"])
        self.assertAlmostEqual(solver_out["equivalent_resistance"], 3.005, places=1)
        self.assertEqual(data["evidence"]["signal_type"], "SIMULATION_TARGET_REACHED")
        self.assertGreater(data["state_after"]["experimental_mastery"], 0.0)

    def test_05_coach_sse_streaming(self):
        """Tests Server-Sent Events (SSE) streaming of Coach dialogue."""
        params = {
            "concept_id": "EC_05",
            "strategy": "SOCRATIC_COUNTEREXAMPLE",
            "target_concept": "EC_05"
        }

        with self.client.stream("GET", "/api/v1/coach/stream", params=params) as stream_resp:
            self.assertEqual(stream_resp.status_code, 200)
            self.assertIn("text/event-stream", stream_resp.headers["content-type"])

            tokens = []
            done_seen = False
            for line in stream_resp.iter_lines():
                if line.startswith("data: "):
                    content = line[len("data: "):]
                    if content == "[DONE]":
                        done_seen = True
                        break
                    chunk = json.loads(content)
                    tokens.append(chunk["token"])

            self.assertTrue(done_seen)
            self.assertGreater(len(tokens), 3)
            full_text = "".join(tokens)
            self.assertIn("?", full_text) # Socratic questions contain question marks

    def test_06_brain_state_query(self):
        """Tests retrieving student cognitive twin across all concepts."""
        student_id = 301
        response = self.client.get(f"/api/v1/brain/{student_id}")
        self.assertEqual(response.status_code, 200)
        data = response.json()

        self.assertEqual(data["student_id"], student_id)
        self.assertIn("EC_05", data["concepts"])
        ec05 = data["concepts"]["EC_05"]
        self.assertIn("mastery_score", ec05)
        self.assertIn("p_learned", ec05)
        self.assertIn("memory_stability", ec05)
        self.assertIn("micro_skills", ec05)

    def test_07_graph_topology_unlocks(self):
        """Tests serialization of Knowledge Graph DAG and dynamic unlock states."""
        response = self.client.get("/api/v1/graph/topology?student_id=301")
        self.assertEqual(response.status_code, 200)
        data = response.json()

        self.assertGreaterEqual(len(data["nodes"]), 10)
        self.assertGreaterEqual(len(data["edges"]), 10)
        self.assertIn("EC_01", data["unlocked_concepts"]) # Root node unconditionally unlocked

    def test_08_socratic_shield_invariance(self):
        """Verifies that direct answers are NEVER supplied in coach responses."""
        forbidden_answers = ["10 amperes", "24 volts", "4 ohms", "5.5 amperes"]

        # Run an interaction where student requests help or is stuck
        payload = {
            "student_id": 304,
            "session_id": "sess_api_04",
            "concept_id": "EC_05",
            "question_id": "q_stuck",
            "selected_answer_text": "I don't know the answer",
            "is_correct": False,
            "response_time_seconds": 35.0,
            "hints_requested": 2
        }

        response = self.client.post("/api/v1/interact/mcq", json=payload)
        self.assertEqual(response.status_code, 200)
        data = response.json()

        self.assertFalse(data["intervention"]["allow_direct_answer"])
        coach_msg = data["coach_message"].lower()

        for forbidden in forbidden_answers:
            self.assertNotIn(forbidden, coach_msg)


if __name__ == "__main__":
    unittest.main()
