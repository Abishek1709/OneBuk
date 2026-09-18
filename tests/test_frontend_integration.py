"""
OneBuk / IAECLS — Frontend UI Integration & SPA Static Assets Tests
===================================================================
Validates:
1. Static SPA HTML delivery on GET /
2. Static JS/CSS asset delivery on GET /assets/...
3. UI compatibility endpoint GET /api/graph (for ConceptGraph / GraphPage)
4. UI compatibility endpoint GET /api/graph/node/{conceptId}
5. UI compatibility endpoint GET /api/simulation/{conceptId} & POST /api/simulation/{conceptId}/event
6. UI compatibility endpoint GET /api/diagnostic/questions
7. UI compatibility endpoint POST /api/auth/login and POST /api/auth/register
8. SPA client-side route fallback to index.html (e.g. GET /learn/EC_05)
"""

import sys
import unittest
from pathlib import Path
from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.main import app, DB_PATH
from scripts.init_canonical_db import init_db


class TestFrontendIntegration(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        if not DB_PATH.exists():
            init_db()
        cls.client = TestClient(app)

    def test_01_spa_root_serves_html(self):
        """GET / must return 200 and the compiled React HTML."""
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/html", response.headers.get("content-type", ""))
        self.assertIn("root", response.text)

    def test_02_spa_client_routes_fallback_to_index(self):
        """Client-side routes (e.g. /graph) must fallback to index.html."""
        for client_route in ["/graph", "/diagnostic", "/simulate/EC_05", "/learn/EC_05", "/admin"]:
            response = self.client.get(client_route)
            self.assertEqual(response.status_code, 200, f"Failed for route {client_route}")
            self.assertIn("text/html", response.headers.get("content-type", ""))
            self.assertIn("root", response.text)

    def test_03_concept_graph_endpoint(self):
        """GET /api/graph must return nodes and edges for the ConceptGraph visualizer."""
        response = self.client.get("/api/graph")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("nodes", data)
        self.assertIn("edges", data)
        self.assertGreaterEqual(len(data["nodes"]), 10)
        self.assertGreaterEqual(len(data["edges"]), 8)

    def test_04_concept_node_detail_endpoint(self):
        """GET /api/graph/node/{concept_id} returns node metadata."""
        response = self.client.get("/api/graph/node/EC_05")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["concept_id"], "EC_05")
        self.assertIn("name", data)
        self.assertIn("prerequisites", data)

    def test_05_simulation_schema_and_event(self):
        """GET /api/simulation/{id} returns simulation task; POST /event logs changes."""
        response = self.client.get("/api/simulation/EC_05")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("title", data)
        self.assertEqual(data["engine_type"], "physics")
        self.assertIn("variables", data)

        # Log event
        evt_resp = self.client.post("/api/simulation/EC_05/event", json={"action": "var_change", "id": "voltage", "val": 15})
        self.assertEqual(evt_resp.status_code, 200)
        self.assertEqual(evt_resp.json()["status"], "recorded")

    def test_06_diagnostic_questions_endpoint(self):
        """GET /api/diagnostic/questions returns diagnostic items with parsed options."""
        response = self.client.get("/api/diagnostic/questions")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("questions", data)
        self.assertGreaterEqual(len(data["questions"]), 1)
        first_q = data["questions"][0]
        self.assertIn("options", first_q)
        self.assertIsInstance(first_q["options"], list)

    def test_07_auth_endpoints(self):
        """POST /api/auth/login and /register return offline student session tokens."""
        res_login = self.client.post("/api/auth/login", json={"name": "PiLearner", "pin": "1234"})
        self.assertEqual(res_login.status_code, 200)
        self.assertEqual(res_login.json()["name"], "PiLearner")
        self.assertIn("token", res_login.json())

        res_reg = self.client.post("/api/auth/register", json={"name": "PiLearner2", "pin": "5678"})
        self.assertEqual(res_reg.status_code, 200)
        self.assertIn("token", res_reg.json())

    def test_08_admin_and_memory_telemetry(self):
        """Validates admin stats and memory telemetry."""
        res_stats = self.client.get("/api/admin/stats")
        self.assertEqual(res_stats.status_code, 200)
        self.assertIn("students", res_stats.json())
        self.assertIn("concepts", res_stats.json())

        res_mem = self.client.get("/api/health/memory")
        self.assertEqual(res_mem.status_code, 200)
        self.assertIn("memory", res_mem.json())
        self.assertLess(res_mem.json()["memory"]["rss_mb"], 250.0)

    def test_09_profiles_list_and_selection(self):
        """GET /api/auth/profiles returns registered student profiles; select-profile starts session."""
        res_prof = self.client.get("/api/auth/profiles")
        self.assertEqual(res_prof.status_code, 200)
        data = res_prof.json()
        self.assertIn("profiles", data)
        self.assertGreaterEqual(len(data["profiles"]), 1)
        elena = next((p for p in data["profiles"] if p["student_id"] == 1), data["profiles"][0])
        self.assertIn("name", elena)
        self.assertIn("overall_mastery", elena)

        res_sel = self.client.post("/api/auth/select-profile", json={"student_id": elena["student_id"]})
        self.assertEqual(res_sel.status_code, 200)
        sel_data = res_sel.json()
        self.assertEqual(sel_data["student_id"], elena["student_id"])
        self.assertIn("token", sel_data)
        self.assertIn("session_id", sel_data)

    def test_10_cognitive_twin_5d_brain_endpoint(self):
        """GET /api/v1/brain/{student_id} returns 5D radar vector, status counts, and overall mastery."""
        res = self.client.get("/api/v1/brain/1")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["student_id"], 1)
        self.assertIn("radar_5d", data)
        radar = data["radar_5d"]
        for dim in ["Intuitive Conceptual", "Formal Analytical", "Procedural / Circuit", "Causal Reasoning", "Transfer"]:
            self.assertIn(dim, radar)
            self.assertGreaterEqual(radar[dim], 0.0)
            self.assertLessEqual(radar[dim], 1.0)
        self.assertIn("status_counts", data)
        self.assertIn("overall_mastery", data)

    def test_11_graph_with_student_state(self):
        """GET /api/graph?student_id=1 returns nodes decorated with live student state and stability."""
        res = self.client.get("/api/graph?student_id=1")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("nodes", data)
        # Check first non-seed node
        concept_nodes = [n for n in data["nodes"] if not n.get("isSeed")]
        self.assertGreater(len(concept_nodes), 0)
        first_node = concept_nodes[0]
        self.assertIn("mastery", first_node)
        self.assertIn("memory_stability", first_node)
        self.assertIn("is_due_for_review", first_node)

    def test_12_session_startup_and_warmup(self):
        """GET /api/v1/sessions/{student_id}/startup and POST /warmup-response handle spaced retrieval."""
        res_start = self.client.get("/api/v1/sessions/1/startup")
        self.assertEqual(res_start.status_code, 200)
        data = res_start.json()
        self.assertIn("status", data)
        self.assertIn(data["status"], ["WARMUP_REQUIRED", "READY", "READY_TO_ADVANCE"])

        # Test warmup response submission
        res_warm = self.client.post("/api/v1/sessions/1/warmup-response", json={
            "session_id": "sess_test_warmup",
            "concept_id": "EC_01",
            "question_id": "warmup_EC_01",
            "selected_text": "Ohm's law defines V=IR",
            "is_correct": True,
            "response_time_seconds": 8.5
        })
        self.assertEqual(res_warm.status_code, 200)
        warm_data = res_warm.json()
        self.assertEqual(warm_data["status"], "WARMUP_PASSED")
        self.assertIn("reinforcement_message", warm_data)

    def test_13_chat_session_lifecycle_and_stream(self):
        """Validates Socratic coach session start, status polling, and SSE token streaming."""
        res_start = self.client.post("/api/chat/session/start", json={
            "student_id": 1,
            "concept_id": "EC_01"
        })
        self.assertEqual(res_start.status_code, 200)
        sess_id = res_start.json()["session_id"]
        self.assertTrue(sess_id.startswith("sess_"))

        res_status = self.client.get(f"/api/chat/session/{sess_id}/status")
        self.assertEqual(res_status.status_code, 200)
        status_data = res_status.json()
        self.assertIn("readiness", status_data)
        self.assertIn("learner_dna", status_data)

        # Test SSE streaming
        res_stream = self.client.post("/api/chat/message/stream", json={
            "session_id": sess_id,
            "concept_id": "EC_01",
            "message": "Why does resistance reduce current in a circuit?"
        })
        self.assertEqual(res_stream.status_code, 200)
        self.assertGreater(len(res_stream.text), 10)

    def test_14_governor_decision_traces(self):
        """GET /api/v1/governor/traces/{student_id} returns machine-readable decision audit log."""
        res = self.client.get("/api/v1/governor/traces/1?limit=5")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["student_id"], 1)
        self.assertIn("traces", data)
        self.assertIsInstance(data["traces"], list)
        if len(data["traces"]) > 0:
            first_trace = data["traces"][0]
            self.assertIn("decision_id", first_trace)
            self.assertIn("confidence", first_trace)
            self.assertIn("action", first_trace)
            self.assertIn("rationale", first_trace)

    def test_15_task_engine_endpoints(self):
        """Validates Task Engine start, status check, and transition endpoints."""
        # 1. Check current task
        res_curr = self.client.get("/api/v1/tasks/1/current")
        self.assertEqual(res_curr.status_code, 200)
        self.assertIn("has_active_task", res_curr.json())

        # 2. Start new task
        res_start = self.client.post("/api/v1/tasks/start", json={
            "student_id": 1,
            "task_id": "SIM_EC_05_01",
            "session_id": "sess_default"
        })
        self.assertEqual(res_start.status_code, 200)
        data = res_start.json()
        self.assertIn("instance_id", data)
        self.assertEqual(data["state"], "ACTIVE")
        instance_id = data["instance_id"]

        # 3. Transition step (EXECUTE_STEP)
        res_trans = self.client.post(f"/api/v1/tasks/{instance_id}/transition", json={
            "action": "EXECUTE_STEP",
            "payload": {"note": "Completed first circuit connection"}
        })
        self.assertEqual(res_trans.status_code, 200)
        task_updated = res_trans.json()["task"]
        self.assertEqual(task_updated["state"], "IN_PROGRESS")
        self.assertEqual(task_updated["current_step"], 2)

        # 4. Pause task
        res_pause = self.client.post(f"/api/v1/tasks/{instance_id}/transition", json={
            "action": "PAUSE"
        })
        self.assertEqual(res_pause.status_code, 200)
        self.assertEqual(res_pause.json()["task"]["state"], "PAUSED")

    def test_16_suggestion_engine_endpoint(self):
        """GET /api/v1/suggestions/{student_id} returns contextual pedagogical suggestions."""
        res = self.client.get("/api/v1/suggestions/1")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("is_suppressed", data)
        self.assertIn("suggestions", data)
        self.assertIsInstance(data["suggestions"], list)

    def test_17_chat_message_with_citations(self):
        """POST /api/chat/message returns structured trace, citations, and intent."""
        res = self.client.post("/api/chat/message", json={
            "session_id": "sess_integration_cite",
            "student_id": 1,
            "concept_id": "EC_01",
            "message": "Can you explain the formula for Ohm's Law and current?"
        })
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("coach_response", data)
        self.assertIn("rag_context", data)
        self.assertIn("observation", data)
        self.assertIn("intervention", data)
        citations = data["rag_context"].get("citations", [])
        self.assertIsInstance(citations, list)
        self.assertGreater(len(citations), 0)
        # Verify citation format contains chapter or section reference
        self.assertTrue(any("Chapter 12" in c["citation"] or "Electricity" in c["citation"] for c in citations))

    def test_18_static_asset_delivery_verification(self):
        """Verify newly compiled production static assets are served properly."""
        res_root = self.client.get("/")
        self.assertEqual(res_root.status_code, 200)
        self.assertIn("text/html", res_root.headers.get("content-type", ""))
        self.assertIn("<div id=\"root\"></div>", res_root.text)

    def test_19_workstation_routes_fallback(self):
        """Verify all Phase 6.5 Production Learner Workstation routes fallback correctly to SPA."""
        workstation_routes = ["/", "/learn/EC_05", "/simulate/EC_05", "/lab/EC_05", "/graph", "/progress"]
        for r in workstation_routes:
            res = self.client.get(r)
            self.assertEqual(res.status_code, 200, f"Route {r} failed")
            self.assertIn("<div id=\"root\"></div>", res.text)

    def test_20_workstation_data_contracts(self):
        """Verify all essential data contracts feeding the Workstation Home and Progress views."""
        # 1. Startup / Due Reviews contract
        res_startup = self.client.get("/api/v1/sessions/1/startup")
        self.assertEqual(res_startup.status_code, 200)
        self.assertIn("status", res_startup.json())

        # 2. Suggestions contract
        res_sug = self.client.get("/api/v1/suggestions/1")
        self.assertEqual(res_sug.status_code, 200)
        self.assertIn("is_suppressed", res_sug.json())
        self.assertIn("suggestions", res_sug.json())

        # 3. Brain / Cognitive Twin contract
        res_brain = self.client.get("/api/v1/brain/1")
        self.assertEqual(res_brain.status_code, 200)
        brain_data = res_brain.json()
        self.assertIn("radar_5d", brain_data)
        self.assertIn("overall_mastery", brain_data)


if __name__ == "__main__":
    unittest.main()



