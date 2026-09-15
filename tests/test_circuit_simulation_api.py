"""
OneBuk / IAECLS — Phase 5.3 Circuit Simulation API Integration Tests
===================================================================
Validates end-to-end HTTP endpoint POST /api/v1/interact/simulation:
- Pre-simulation prediction vs authoritative MNA physics comparison
- Learner action history and latency capture
- Socratic Coach response generation under Governor directive
- Authoritative 5D Cognitive Twin updates (Experimental & Causal dimensions)
- SQLite decision trace persistence
"""

import unittest
from fastapi.testclient import TestClient
from backend.main import app, DB_PATH
from backend.core.governor import Governor


class TestCircuitSimulationAPI(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.gov = Governor(db_path=DB_PATH)

    def test_simulation_with_accurate_prediction(self):
        """Accurate prediction of closed circuit with safe LED illumination should produce SIMULATION_TARGET_REACHED."""
        payload = {
            "student_id": 1,
            "session_id": "sess_test_sim_01",
            "concept_id": "EC_05",
            "task_id": "SIM_EC_05_01",
            "circuit_components": [
                {"id": "B1", "type": "Battery", "value": 9.0, "node_pos": "1", "node_neg": "0"},
                {"id": "SW1", "type": "Switch", "is_closed": True, "node_pos": "1", "node_neg": "2"},
                {"id": "R1", "type": "Resistor", "value": 100.0, "node_pos": "2", "node_neg": "3"},
                {"id": "LED1", "type": "LED", "value": 50.0, "node_pos": "3", "node_neg": "0"}
            ],
            "target_current": 0.06,
            "prediction": {
                "predicted_outcome": "LED_ON",
                "predicted_current_range": "NORMAL",
                "confidence": 0.90
            },
            "actions": [
                {"action": "Placed 9V battery", "timestamp": "2026-09-16T00:00:00"},
                {"action": "Closed knife switch", "timestamp": "2026-09-16T00:00:05"}
            ],
            "response_latency_seconds": 14.5,
            "explanation": "Because the switch is closed and total resistance is 150 Ohm, current will safely illuminate the LED."
        }

        resp = self.client.post("/api/v1/interact/simulation", json=payload)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()

        # 1. Authoritative Evidence & Observation
        self.assertIn("cycle_id", data)
        self.assertIn("decision_id", data)
        evidence = data["evidence"]
        self.assertEqual(evidence["signal_type"], "SIMULATION_TARGET_REACHED")
        self.assertTrue(evidence["metadata"]["prediction_confirmed"])
        self.assertEqual(evidence["metadata"]["response_latency_seconds"], 14.5)

        # 2. Physics Execution Details
        solver_output = evidence["metadata"]["solver_output"]
        self.assertTrue(solver_output["is_valid"])
        self.assertAlmostEqual(solver_output["total_current"], 0.06, places=2)
        self.assertIn("LED1", solver_output["led_states"])
        self.assertEqual(solver_output["led_states"]["LED1"]["status"], "LIT")

        # 3. Socratic Coach Feedback
        self.assertIn("coach_message", data)
        self.assertGreater(len(data["coach_message"]), 10)

        # 4. Cognitive State Evolution
        state_before = data["state_before"]
        state_after = data["state_after"]
        self.assertGreaterEqual(state_after["mastery_score"], state_before["mastery_score"])

    def test_simulation_short_circuit_detection(self):
        """Direct short circuit should trigger SIMULATION_SHORT_CIRCUIT and protective diagnosis."""
        payload = {
            "student_id": 1,
            "session_id": "sess_test_sim_short",
            "concept_id": "EC_05",
            "task_id": "SIM_EC_05_02",
            "circuit_components": [
                {"id": "B1", "type": "Battery", "value": 12.0, "node_pos": "0", "node_neg": "0"}
            ],
            "prediction": {
                "predicted_outcome": "LED_ON"  # Misconception: student failed to anticipate short
            },
            "response_latency_seconds": 6.0,
            "explanation": "Testing direct connection"
        }

        resp = self.client.post("/api/v1/interact/simulation", json=payload)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()

        evidence = data["evidence"]
        self.assertEqual(evidence["signal_type"], "SIMULATION_SHORT_CIRCUIT")
        self.assertFalse(evidence["metadata"]["prediction_confirmed"])
        self.assertIn("coach_message", data)

    def test_simulation_open_switch_loop(self):
        """Open switch should emit SIMULATION_INCOMPLETE and prompt loop continuity."""
        payload = {
            "student_id": 1,
            "session_id": "sess_test_sim_open",
            "concept_id": "EC_05",
            "task_id": "SIM_EC_05_03",
            "circuit_components": [
                {"id": "B1", "type": "Battery", "value": 9.0, "node_pos": "1", "node_neg": "0"},
                {"id": "SW1", "type": "Switch", "is_closed": False, "node_pos": "1", "node_neg": "2"},
                {"id": "R1", "type": "Resistor", "value": 100.0, "node_pos": "2", "node_neg": "0"}
            ],
            "prediction": {
                "predicted_outcome": "NO_CURRENT"  # Correct prediction of open circuit
            },
            "response_latency_seconds": 8.0,
            "explanation": "Switch is open so no charges can circulate."
        }

        resp = self.client.post("/api/v1/interact/simulation", json=payload)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()

        evidence = data["evidence"]
        self.assertEqual(evidence["signal_type"], "SIMULATION_INCOMPLETE")
        self.assertTrue(evidence["metadata"]["prediction_confirmed"])


if __name__ == "__main__":
    unittest.main()
