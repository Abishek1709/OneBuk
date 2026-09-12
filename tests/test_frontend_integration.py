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


if __name__ == "__main__":
    unittest.main()
