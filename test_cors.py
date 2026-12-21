import os
import tempfile
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from main import app


class CorsTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, WORLD_DB=os.path.join(folder, "test.db")))
        self.client = self.enterContext(TestClient(app))

    def test_allowed_sites(self):
        for origin in ("https://emoserega.github.io", "http://localhost:5173", "http://127.0.0.1:5173"):
            for method in ("GET", "POST", "PUT", "DELETE"):
                result = self.client.options("/worlds", headers={
                    "Origin": origin,
                    "Access-Control-Request-Method": method,
                    "Access-Control-Request-Headers": "content-type",
                    "Access-Control-Request-Private-Network": "true",
                })
                self.assertEqual(result.status_code, 200)
                self.assertEqual(result.headers["access-control-allow-origin"], origin)
                self.assertEqual(result.headers["access-control-allow-private-network"], "true")
            result = self.client.get("/worlds", headers={"Origin": origin})
            self.assertEqual(result.headers["access-control-allow-origin"], origin)

    def test_other_site(self):
        result = self.client.options("/worlds", headers={
            "Origin": "https://other.example", "Access-Control-Request-Method": "POST"})
        self.assertEqual(result.status_code, 400)
        self.assertNotIn("access-control-allow-origin", result.headers)
