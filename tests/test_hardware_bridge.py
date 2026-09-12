"""
OneBuk / IAECLS — Hardware Bridge, Ambient Observer & Simulation Tasks Suite (Slice 3)
======================================================================================
Validates:
1. Hardware Bridge mode detection & virtual fallback
2. Virtual hardware continuity toggling & pin reading
3. Closed-loop hardware evidence ingestion into Student Brain
4. Hardware status & toggle REST APIs via TestClient
5. Simulation curriculum tasks retrieval API
6. Ambient Observer asynchronous polling & state change event triggering
"""

import sys
import asyncio
import unittest
from pathlib import Path
from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.core.hardware_bridge import HardwareBridge, AmbientObserver, default_bridge
from backend.core.governor import Governor
from backend.main import app, DB_PATH
from scripts.init_canonical_db import init_db


class TestHardwareBridgeSlice3(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        if not DB_PATH.exists():
            init_db()
        cls.client = TestClient(app)
        cls.gov = Governor(db_path=DB_PATH)

    def test_01_bridge_mode_detection(self):
        """Verifies virtual hardware fallback on non-Pi platforms."""
        bridge = HardwareBridge(force_mode="VIRTUAL")
        self.assertEqual(bridge.mode, "VIRTUAL")
        self.assertFalse(bridge.is_rpi)
        status = bridge.get_raw_status()
        self.assertEqual(status["mode"], "VIRTUAL")
        self.assertIn("pin17", status)
        self.assertIn("pin27", status)

    def test_02_virtual_continuity_toggle(self):
        """Verifies programmatically toggling the virtual hardware loop."""
        bridge = HardwareBridge(force_mode="VIRTUAL")
        
        bridge.toggle_virtual_state(True)
        self.assertTrue(bridge.validate_continuity(17, 27))
        self.assertTrue(bridge.get_raw_status()["continuity"])

        bridge.toggle_virtual_state(False)
        self.assertFalse(bridge.validate_continuity(17, 27))
        self.assertFalse(bridge.get_raw_status()["continuity"])

    def test_03_hardware_closed_loop_evidence(self):
        """Tests that physical circuit continuity reinforces experimental mastery in Student Brain."""
        student_id = 401
        concept_id = "EC_05"

        trace = self.gov.process_hardware_event(
            student_id=student_id,
            session_id="hw_s1",
            concept_id=concept_id,
            is_connected=True,
            pin_source=17,
            pin_detector=27
        )

        self.assertEqual(trace["evidence"]["signal_type"], "HARDWARE_CONTINUITY_VERIFIED")
        self.assertGreater(trace["state_after"]["experimental_mastery"], 0.0)
        self.assertGreater(trace["state_after"]["application_mastery"], 0.0)
        self.assertFalse(trace["intervention"]["allow_direct_answer"])
        self.assertIn("continuity verified", trace["governor_rationale"][1].lower())

    def test_04_hardware_open_loop_event(self):
        """Tests that an open circuit hardware event emits HARDWARE_CIRCUIT_OPEN."""
        student_id = 402
        concept_id = "EC_05"

        trace = self.gov.process_hardware_event(
            student_id=student_id,
            session_id="hw_s2",
            concept_id=concept_id,
            is_connected=False,
            pin_source=17,
            pin_detector=27
        )

        self.assertEqual(trace["evidence"]["signal_type"], "HARDWARE_CIRCUIT_OPEN")
        self.assertEqual(trace["evidence"]["strength"], 0.50)
        self.assertIn("open", trace["governor_rationale"][1].lower())

    def test_05_hardware_api_endpoints(self):
        """Tests GET /api/v1/hardware/status, POST toggle, and POST event."""
        # 1. Status
        res_status = self.client.get("/api/v1/hardware/status")
        self.assertEqual(res_status.status_code, 200)
        data_status = res_status.json()
        self.assertIn("mode", data_status)
        self.assertIn("continuity", data_status)

        # 2. Toggle
        res_toggle = self.client.post("/api/v1/hardware/toggle", json={"state": True})
        self.assertEqual(res_toggle.status_code, 200)
        self.assertTrue(res_toggle.json()["continuity"])

        # 3. Hardware Event
        payload = {
            "student_id": 403,
            "session_id": "sess_hw_api",
            "concept_id": "EC_05",
            "is_connected": True,
            "pin_source": 17,
            "pin_detector": 27
        }
        res_event = self.client.post("/api/v1/hardware/event", json=payload)
        self.assertEqual(res_event.status_code, 200)
        data_event = res_event.json()
        self.assertEqual(data_event["evidence"]["signal_type"], "HARDWARE_CONTINUITY_VERIFIED")
        self.assertIn("coach_message", data_event)

    def test_06_simulation_tasks_api(self):
        """Tests GET /api/v1/simulation/tasks returns seeded curriculum challenges."""
        response = self.client.get("/api/v1/simulation/tasks")
        self.assertEqual(response.status_code, 200)
        data = response.json()

        self.assertGreaterEqual(data["count"], 2)
        tasks = data["tasks"]
        task_ids = [t["task_id"] for t in tasks]
        self.assertIn("SIM_EC_05_01", task_ids)
        self.assertIn("SIM_EC_07_01", task_ids)

        task1 = next(t for t in tasks if t["task_id"] == "SIM_EC_05_01")
        self.assertEqual(task1["concept_id"], "EC_05")
        self.assertEqual(task1["target_value"], 2.0)
        self.assertGreater(len(task1["available_components"]), 0)

    def test_07_ambient_observer_poll(self):
        """Tests AmbientObserver state change notification."""
        bridge = HardwareBridge(force_mode="VIRTUAL")
        bridge.toggle_virtual_state(False)

        observer = AmbientObserver(bridge, poll_interval=0.01)
        events_received = []

        observer.add_listener(lambda s: events_received.append(s))

        async def run_observer_test():
            task = asyncio.create_task(observer.start())
            await asyncio.sleep(0.02)
            bridge.toggle_virtual_state(True)
            await asyncio.sleep(0.03)
            observer.stop()
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

        asyncio.run(run_observer_test())
        self.assertIn(True, events_received)


if __name__ == "__main__":
    unittest.main()
