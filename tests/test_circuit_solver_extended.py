"""
OneBuk / IAECLS — Phase 5.3 Extended Circuit Solver Unit Tests
============================================================
Validates extended MNA solver capabilities:
- Switch states (open high-Z vs closed ideal conductor)
- LED forward bias, lighting threshold (5mA), and overcurrent (>50mA)
- Multimeter measurement probes across arbitrary node pairs
- Continuity, short circuit, and KCL verification
"""

import unittest
from backend.core.circuit_solver import MNACircuitSolver


class TestExtendedCircuitSolver(unittest.TestCase):

    def setUp(self):
        self.solver = MNACircuitSolver()

    def test_switch_open_prevents_current(self):
        """Open switch should act as high-impedance barrier with negligible current."""
        components = [
            {"id": "B1", "type": "Battery", "value": 9.0, "node_pos": "1", "node_neg": "0"},
            {"id": "SW1", "type": "Switch", "is_closed": False, "node_pos": "1", "node_neg": "2"},
            {"id": "R1", "type": "Resistor", "value": 100.0, "node_pos": "2", "node_neg": "0"}
        ]
        res = self.solver.solve(components)
        self.assertIn("switch_states", res)
        self.assertEqual(res["switch_states"]["SW1"], "open")
        self.assertAlmostEqual(res["total_current"], 0.0, places=4)
        # Node 1 should be at battery potential, Node 2 should be at GND
        self.assertAlmostEqual(res["node_voltages"]["1"], 9.0, places=1)
        self.assertAlmostEqual(res["node_voltages"]["2"], 0.0, places=4)

    def test_switch_closed_conducts_normally(self):
        """Closed switch should act as near-zero resistance conductor."""
        components = [
            {"id": "B1", "type": "Battery", "value": 9.0, "node_pos": "1", "node_neg": "0"},
            {"id": "SW1", "type": "Switch", "is_closed": True, "node_pos": "1", "node_neg": "2"},
            {"id": "R1", "type": "Resistor", "value": 100.0, "node_pos": "2", "node_neg": "0"}
        ]
        res = self.solver.solve(components)
        self.assertTrue(res["is_valid"])
        self.assertEqual(res["switch_states"]["SW1"], "closed")
        # I = 9V / 100 Ohm = 0.09 A
        self.assertAlmostEqual(res["total_current"], 0.09, places=2)
        self.assertTrue(res["kcl_verified"])

    def test_led_lit_under_safe_forward_current(self):
        """LED should report 'LIT' status when forward biased with I >= 5mA and <= 50mA."""
        components = [
            {"id": "B1", "type": "Battery", "value": 9.0, "node_pos": "1", "node_neg": "0"},
            {"id": "SW1", "type": "Switch", "is_closed": True, "node_pos": "1", "node_neg": "2"},
            {"id": "R1", "type": "Resistor", "value": 400.0, "node_pos": "2", "node_neg": "3"},
            {"id": "LED1", "type": "LED", "value": 50.0, "node_pos": "3", "node_neg": "0"}
        ]
        res = self.solver.solve(components)
        self.assertTrue(res["is_valid"])
        self.assertIn("led_states", res)
        led_info = res["led_states"]["LED1"]
        self.assertEqual(led_info["status"], "LIT")
        self.assertTrue(led_info["forward_biased"])
        # Total R = 450 Ohm -> I = 9 / 450 = 0.020 A (20mA) -> nominal 100% brightness
        self.assertAlmostEqual(led_info["current_ma"], 20.0, places=1)
        self.assertAlmostEqual(led_info["brightness"], 1.0, places=2)

    def test_led_overcurrent_warning(self):
        """LED should report 'OVERCURRENT' warning when current exceeds 50mA."""
        # 12V directly across a 50 Ohm LED -> I = 12/50 = 240mA > 50mA
        components = [
            {"id": "B1", "type": "Battery", "value": 12.0, "node_pos": "1", "node_neg": "0"},
            {"id": "LED1", "type": "LED", "value": 50.0, "node_pos": "1", "node_neg": "0"}
        ]
        res = self.solver.solve(components)
        self.assertTrue(res["is_valid"])
        led_info = res["led_states"]["LED1"]
        self.assertEqual(led_info["status"], "OVERCURRENT")
        self.assertGreater(led_info["current_ma"], 50.0)

    def test_led_unlit_when_switch_is_open(self):
        """LED should remain 'UNLIT' when circuit loop is broken by an open switch."""
        components = [
            {"id": "B1", "type": "Battery", "value": 9.0, "node_pos": "1", "node_neg": "0"},
            {"id": "SW1", "type": "Switch", "is_closed": False, "node_pos": "1", "node_neg": "2"},
            {"id": "LED1", "type": "LED", "value": 50.0, "node_pos": "2", "node_neg": "0"}
        ]
        res = self.solver.solve(components)
        led_info = res["led_states"]["LED1"]
        self.assertEqual(led_info["status"], "UNLIT")
        self.assertAlmostEqual(led_info["current_ma"], 0.0, places=2)

    def test_multimeter_probes_measure_exact_voltages(self):
        """Multimeter probes should return exact differential voltages across specified nodes."""
        components = [
            {"id": "B1", "type": "Battery", "value": 10.0, "node_pos": "1", "node_neg": "0"},
            {"id": "R1", "type": "Resistor", "value": 40.0, "node_pos": "1", "node_neg": "2"},
            {"id": "R2", "type": "Resistor", "value": 60.0, "node_pos": "2", "node_neg": "0"}
        ]
        probes = [
            {"id": "P_Source", "mode": "voltage", "node_pos": "1", "node_neg": "0"},
            {"id": "P_R1", "mode": "voltage", "node_pos": "1", "node_neg": "2"},
            {"id": "P_R2", "mode": "voltage", "node_pos": "2", "node_neg": "0"}
        ]
        res = self.solver.solve(components, probes=probes)
        self.assertTrue(res["is_valid"])
        measurements = res["measurements"]
        # Total I = 10V / 100 Ohm = 0.1A
        # V_R1 = 0.1A * 40 Ohm = 4.0V
        # V_R2 = 0.1A * 60 Ohm = 6.0V
        self.assertAlmostEqual(measurements["P_Source"]["value"], 10.0, places=2)
        self.assertAlmostEqual(measurements["P_R1"]["value"], 4.0, places=2)
        self.assertAlmostEqual(measurements["P_R2"]["value"], 6.0, places=2)


if __name__ == "__main__":
    unittest.main()
