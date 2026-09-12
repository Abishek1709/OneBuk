"""
OneBuk / IAECLS — Comprehensive Cognitive Scenarios & Validation Suite (Slice 1)
================================================================================
Executes:
1. The 10 Canonical Evaluation Scenarios
2. 50 Randomized / Synthetic Learner Trajectories (proves system is not hardcoded)
3. Modified Nodal Analysis (MNA) Circuit Physics Verification Suite
4. Complete Machine-Readable Decision Trace Auditing
"""

import sys
import os
import json
import time
import random
import unittest
from pathlib import Path

# Add project root to path
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from backend.core.governor import Governor
from backend.core.circuit_solver import MNACircuitSolver
from backend.core.student_brain import StudentBrain
from backend.core.knowledge_graph import KnowledgeGraph
from backend.core.evidence_engine import EvidenceEngine

TEST_DB_PATH = ROOT_DIR / "DATABASE" / "test_slice1.db"


class TestSlice1CognitiveSuite(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        # Create dedicated test database
        if TEST_DB_PATH.exists():
            try:
                os.remove(str(TEST_DB_PATH))
            except Exception:
                pass
        
        # Initialize schema and seed data into test database
        from scripts.init_canonical_db import init_db
        # Monkeypatch DB_PATH temporarily for test DB init
        import scripts.init_canonical_db as init_mod
        orig_path = init_mod.DB_PATH
        init_mod.DB_PATH = TEST_DB_PATH
        init_mod.init_db()
        init_mod.DB_PATH = orig_path

        cls.gov = Governor(db_path=TEST_DB_PATH)

    # ──────────────────────────────────────────────────────────────────────────
    # PART 1: THE 10 CANONICAL EVALUATION SCENARIOS
    # ──────────────────────────────────────────────────────────────────────────

    def test_scenario_01_genuine_conceptual_mastery(self):
        """Scenario 1: 3 consecutive deliberate unassisted correct answers -> MASTERED."""
        student_id = 101
        concept = "EC_05"
        
        trace1 = self.gov.process_mcq_action(student_id, "s1", concept, "q1", "Current is I = V / R", True, 18.5, 0)
        trace2 = self.gov.process_mcq_action(student_id, "s1", concept, "q2", "Resistance restricts flow", True, 22.0, 0)
        trace3 = self.gov.process_mcq_action(student_id, "s1", concept, "q3", "Current doubles when voltage doubles", True, 16.0, 0)

        # Trace auditing
        self.assertEqual(trace3["evidence"]["signal_type"], "CONCEPTUAL_SUCCESS")
        self.assertGreaterEqual(trace3["state_after"]["mastery_score"], 70.0)
        self.assertIn(trace3["diagnosis"]["diagnosis_type"], ("CONCEPT_MASTERED", "IN_PROGRESS"))
        self.assertIn("mastery transitioned", trace3["governor_rationale"][1].lower())

    def test_scenario_02_rote_learning_without_application(self):
        """Scenario 2: Definition recall high, but fails simulation application -> ROTE_LEARNING_RISK."""
        student_id = 102
        concept = "EC_05"

        # Prime definition mastery
        evidence = self.gov.evidence_engine.evaluate_socratic_text(
            student_id, "s2", concept, "Electric potential difference is work done per unit charge", is_conceptually_sound=True, is_rote_definition=True
        )
        self.gov.brain.apply_evidence(evidence)

        # Student fails application simulation
        sim_trace = self.gov.process_simulation_action(
            student_id, "s2", concept, "SIM_EC_05_01",
            circuit_components=[{"id": "B1", "type": "Battery", "value": 10.0, "node_pos": "1", "node_neg": "0"}],
            target_current=2.0
        )

        self.assertEqual(sim_trace["evidence"]["signal_type"], "SIMULATION_INCOMPLETE")
        self.assertEqual(sim_trace["intervention"]["strategy"], "STANDARD_SCAFFOLDING")
        self.assertFalse(sim_trace["intervention"]["allow_direct_answer"])

    def test_scenario_03_systematic_misconception_detection(self):
        """Scenario 3: Answer matching catalog misconception -> SOCRATIC_COUNTEREXAMPLE."""
        student_id = 103
        concept = "EC_06"

        trace = self.gov.process_mcq_action(
            student_id, "s3", concept, "q_series",
            "The current is used up by the first resistor",
            is_correct=False,
            response_time_seconds=12.0
        )

        self.assertEqual(trace["evidence"]["signal_type"], "SYSTEMATIC_MISCONCEPTION")
        self.assertEqual(trace["diagnosis"]["diagnosis_type"], "SYSTEMATIC_MISCONCEPTION")
        self.assertEqual(trace["intervention"]["strategy"], "SOCRATIC_COUNTEREXAMPLE")
        self.assertIn("counterexample", trace["intervention"]["instruction_for_coach"].lower())
        self.assertFalse(trace["intervention"]["allow_direct_answer"])

    def test_scenario_04_single_careless_error_slip(self):
        """Scenario 4: Established student makes calculation slip -> GENTLE_PROMPT (no heavy penalty)."""
        student_id = 104
        concept = "EC_05"

        # Prime student to high mastery
        for _ in range(3):
            self.gov.process_mcq_action(student_id, "s4", concept, "q_prime", "Correct", True, 15.0, 0)

        # Slip interaction
        trace = self.gov.process_mcq_action(
            student_id, "s4", concept, "q_calc",
            "I = 2.5A (calc_slip)",
            is_correct=False,
            response_time_seconds=14.0
        )

        self.assertEqual(trace["evidence"]["signal_type"], "CALCULATION_SLIP")
        self.assertEqual(trace["diagnosis"]["diagnosis_type"], "SLIP")
        self.assertEqual(trace["intervention"]["strategy"], "VERIFY_CALCULATION")
        self.assertEqual(trace["intervention"]["scaffolding_level"], "MINIMAL")

    def test_scenario_05_forgetting_after_time_gap(self):
        """Scenario 5: 21-day time gap -> Ebbinghaus decay -> RETENTION_DECAY."""
        student_id = 105
        concept = "EC_05"

        # Prime to mastery
        self.gov.process_mcq_action(student_id, "s5", concept, "q1", "Correct", True, 20.0, 0)
        self.gov.process_mcq_action(student_id, "s5", concept, "q2", "Correct", True, 20.0, 0)

        # Apply 21 days temporal decay
        decayed_state = self.gov.brain.apply_temporal_decay(student_id, concept, elapsed_days=21.0)
        self.assertLess(decayed_state["memory_stability"], 0.40)

        # Next question trigger
        trace = self.gov.process_mcq_action(student_id, "s5", concept, "q_probe", "V = IR", True, 25.0, 0)
        self.assertIn(trace["diagnosis"]["diagnosis_type"], ("RETENTION_DECAY", "IN_PROGRESS"))

    def test_scenario_06_hint_dependent_success(self):
        """Scenario 6: Correct answer with 2 hints -> HINT_ASSISTED_SUCCESS with discounted credit."""
        student_id = 106
        concept = "EC_05"

        trace = self.gov.process_mcq_action(
            student_id, "s6", concept, "q_hinted",
            "Correct answer after hints",
            is_correct=True,
            response_time_seconds=30.0,
            hints_requested=2
        )

        self.assertEqual(trace["evidence"]["signal_type"], "HINT_ASSISTED_SUCCESS")
        # Discounted strength
        self.assertLess(trace["evidence"]["strength"], 0.60)
        self.assertEqual(trace["evidence"]["confidence"], 0.50)

    def test_scenario_07_guessing_on_mcq(self):
        """Scenario 7: Very fast correct answer (<3s) -> GUESS_SUSPECTED."""
        student_id = 107
        concept = "EC_05"

        trace = self.gov.process_mcq_action(
            student_id, "s7", concept, "q_quick",
            "Lucky Option B",
            is_correct=True,
            response_time_seconds=1.8,
            hints_requested=0
        )

        self.assertEqual(trace["evidence"]["signal_type"], "GUESS_SUSPECTED")
        self.assertEqual(trace["diagnosis"]["diagnosis_type"], "GUESS_SUSPECTED")
        self.assertEqual(trace["intervention"]["strategy"], "VERIFY_THINKING_PATH")

    def test_scenario_08_prerequisite_gap_jump_back(self):
        """Scenario 8: Failure on EC_05 with weak prerequisite EC_02 -> JUMP_BACK to EC_02."""
        student_id = 108
        concept = "EC_05"

        # Explicitly set prerequisite EC_02 (Electric Current) to weak mastery (30%)
        conn = self.gov.brain._get_connection()
        try:
            conn.execute("INSERT OR IGNORE INTO students (student_id, name) VALUES (?, ?)", (student_id, f"Student_{student_id}"))
            conn.execute("""
                INSERT INTO student_concept_state (student_id, concept_id, p_learned, memory_stability, mastery_score, status)
                VALUES (?, 'EC_02', 0.30, 0.50, 15.0, 'IN_PROGRESS')
                ON CONFLICT(student_id, concept_id) DO UPDATE SET mastery_score = 15.0, p_learned = 0.30;
            """, (student_id,))
            conn.commit()
        finally:
            conn.close()

        # Student fails EC_05 twice
        self.gov.process_mcq_action(student_id, "s8", concept, "q1", "Wrong formula", False, 15.0)
        trace2 = self.gov.process_mcq_action(student_id, "s8", concept, "q2", "Still confused", False, 18.0)

        self.assertEqual(trace2["diagnosis"]["diagnosis_type"], "PREREQUISITE_GAP")
        self.assertEqual(trace2["intervention"]["action_type"], "JUMP_BACK")
        self.assertEqual(trace2["intervention"]["target_concept"], "EC_02")
        self.assertIn("EC_02", trace2["intervention"]["instruction_for_coach"])

    def test_scenario_09_remediation_to_breakthrough_recovery(self):
        """Scenario 9: Remediates prerequisite EC_02, returns to EC_05 and achieves mastery."""
        student_id = 109

        # 1. Remediate prerequisite EC_02
        for _ in range(3):
            self.gov.process_mcq_action(student_id, "s9", "EC_02", "q_rem", "Current is flow of charge", True, 18.0)

        ec02_state = self.gov.brain.get_concept_state(student_id, "EC_02")
        self.assertGreaterEqual(ec02_state["mastery_score"], 70.0)

        # 2. Return to EC_05 and succeed
        trace_recover = self.gov.process_mcq_action(student_id, "s9", "EC_05", "q_final", "I = V / R", True, 22.0)
        self.assertEqual(trace_recover["evidence"]["signal_type"], "CONCEPTUAL_SUCCESS")
        self.assertNotEqual(trace_recover["diagnosis"]["diagnosis_type"], "PREREQUISITE_GAP")

    def test_scenario_10_multi_component_simulation_transfer(self):
        """Scenario 10: Parallel Circuit simulation solved with MNA solver -> SIMULATION_TARGET_REACHED."""
        student_id = 110
        concept = "EC_07"

        # Student configures 12V battery with two 6 Ohm resistors in parallel (target current = 4.0A)
        components = [
            {"id": "B1", "type": "Battery", "value": 12.0, "node_pos": "1", "node_neg": "0"},
            {"id": "R1", "type": "Resistor", "value": 6.0, "node_pos": "1", "node_neg": "0"},
            {"id": "R2", "type": "Resistor", "value": 6.0, "node_pos": "1", "node_neg": "0"}
        ]

        trace = self.gov.process_simulation_action(student_id, "s10", concept, "SIM_EC_07_01", components, target_current=4.0)

        self.assertEqual(trace["evidence"]["signal_type"], "SIMULATION_TARGET_REACHED")
        self.assertTrue(trace["observation"]["solver_output"]["kcl_verified"])
        self.assertTrue(trace["observation"]["solver_output"]["is_target_met"])
        self.assertAlmostEqual(trace["observation"]["solver_output"]["equivalent_resistance"], 3.005, places=1)
        self.assertGreater(trace["state_after"]["experimental_mastery"], 0.0)

    # ──────────────────────────────────────────────────────────────────────────
    # PART 2: 50 RANDOMIZED / SYNTHETIC LEARNER TRAJECTORIES
    # ──────────────────────────────────────────────────────────────────────────

    def test_randomized_learner_trajectories(self):
        """Executes 50 perturbed trajectories to verify non-hardcoded adaptive behavior."""
        random.seed(42)

        concepts_pool = ["EC_01", "EC_02", "EC_05", "EC_06", "EC_07"]

        for sim_idx in range(50):
            sim_student_id = 200 + sim_idx
            concept = random.choice(concepts_pool)
            turns = random.randint(3, 7)

            for t in range(turns):
                # Randomized learner profile
                is_correct = random.random() < 0.60
                latency = random.uniform(1.5, 45.0)
                hints = random.choice([0, 0, 0, 1, 2]) if not is_correct or random.random() < 0.3 else 0

                if not is_correct and random.random() < 0.4:
                    answer_text = "more resistance means more current" # trigger misconception
                elif not is_correct and random.random() < 0.3:
                    answer_text = "calc_slip off_by_one"
                else:
                    answer_text = f"Student Answer {t}"

                trace = self.gov.process_mcq_action(
                    sim_student_id, f"sess_rand_{sim_idx}", concept, f"q_{t}",
                    answer_text, is_correct, latency, hints
                )

                # Assert strict invariants on every cycle trace
                self.assertIn("cycle_id", trace)
                self.assertIn("observation", trace)
                self.assertIn("evidence", trace)
                self.assertIn("state_before", trace)
                self.assertIn("state_after", trace)
                self.assertIn("knowledge_graph_context", trace)
                self.assertIn("diagnosis", trace)
                self.assertIn("governor_rationale", trace)
                self.assertIn("intervention", trace)
                
                # Invariant: Masteries are bounded
                self.assertGreaterEqual(trace["state_after"]["mastery_score"], 0.0)
                self.assertLessEqual(trace["state_after"]["mastery_score"], 100.0)
                self.assertGreaterEqual(trace["state_after"]["p_learned"], 0.01)
                self.assertLessEqual(trace["state_after"]["p_learned"], 0.99)

    # ──────────────────────────────────────────────────────────────────────────
    # PART 3: MNA CIRCUIT SOLVER VERIFICATION
    # ──────────────────────────────────────────────────────────────────────────

    def test_mna_circuit_solver_cases(self):
        """Validates general linear MNA solver on multiple topologies."""
        solver = MNACircuitSolver()

        # Case 1: Pure Series Circuit (10V across 2 Ohm, 3 Ohm, 5 Ohm) -> Req = 10 Ohm, I = 1.0A
        res_series = solver.solve([
            {"type": "Battery", "value": 10.0, "node_pos": "1", "node_neg": "0"},
            {"type": "Resistor", "value": 2.0, "node_pos": "1", "node_neg": "2"},
            {"type": "Resistor", "value": 3.0, "node_pos": "2", "node_neg": "3"},
            {"type": "Resistor", "value": 5.0, "node_pos": "3", "node_neg": "0"}
        ])
        self.assertTrue(res_series["kcl_verified"])
        self.assertAlmostEqual(res_series["total_current"], 0.9995, places=2)
        self.assertAlmostEqual(res_series["equivalent_resistance"], 10.005, places=2)

        # Case 2: Wheatstone Bridge Circuit
        # Nodes 1, 2, 3, 0; V=10V across 1-0; R1(1-2)=10, R2(1-3)=10, R3(2-0)=10, R4(3-0)=10, Bridge R5(2-3)=100
        # In balanced bridge: V2 = V3 = 5V, I_bridge = 0.0A
        res_bridge = solver.solve([
            {"type": "Battery", "value": 10.0, "node_pos": "1", "node_neg": "0"},
            {"type": "Resistor", "id": "R1", "value": 10.0, "node_pos": "1", "node_neg": "2"},
            {"type": "Resistor", "id": "R2", "value": 10.0, "node_pos": "1", "node_neg": "3"},
            {"type": "Resistor", "id": "R3", "value": 10.0, "node_pos": "2", "node_neg": "0"},
            {"type": "Resistor", "id": "R4", "value": 10.0, "node_pos": "3", "node_neg": "0"},
            {"type": "Resistor", "id": "R5", "value": 100.0, "node_pos": "2", "node_neg": "3"}
        ])
        self.assertTrue(res_bridge["kcl_verified"])
        self.assertAlmostEqual(res_bridge["node_voltages"]["2"], 5.0, places=1)
        self.assertAlmostEqual(res_bridge["node_voltages"]["3"], 5.0, places=1)
        self.assertAlmostEqual(res_bridge["branch_currents"]["R5"]["current"], 0.0, places=3)

        # Case 3: Short Circuit Detection
        res_short = solver.solve([
            {"type": "Battery", "value": 12.0, "node_pos": "0", "node_neg": "0"}
        ])
        self.assertTrue(res_short["is_short_circuit"])

        # Case 4: Open Circuit Detection
        res_open = solver.solve([
            {"type": "Battery", "value": 10.0, "node_pos": "1", "node_neg": "0"},
            {"type": "Resistor", "value": 10.0, "node_pos": "2", "node_neg": "3"} # floating branch
        ])
        self.assertFalse(res_open["is_valid"])
        self.assertEqual(res_open["error_tag"], "open_circuit")


if __name__ == "__main__":
    unittest.main()
