import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from main import app

sample = dict(name="Аркадия", genre="Фэнтези", description="Город над облаками", max_players=32)


class CatalogTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, WORLD_DB=str(Path(folder) / "test.db")))
        self.api = self.enterContext(TestClient(app))

    def add(self, **fields):
        response = self.api.post("/worlds", json=sample | fields)
        self.assertEqual(response.status_code, 201)
        return response.json()["id"]

    def test_health(self):
        self.assertEqual(self.api.get("/health").json(), {"status": "ok"})

    def test_empty(self):
        self.assertEqual(self.api.get("/worlds").json(), [])

    def test_create_read(self):
        key = self.add(name=" Аркадия ")
        self.assertEqual(self.api.get(f"/worlds/{key}").json(), sample | {"id": key})

    def test_filters(self):
        key = self.add()
        self.add(name="Аркадия II", genre="Космос")
        self.add(name="Север")
        result = self.api.get("/worlds", params={"q": "АРК", "genre": "фэнтези"})
        self.assertEqual([x["id"] for x in result.json()], [key])

    def test_duplicate(self):
        self.add()
        self.assertEqual(self.api.post("/worlds", json=sample | {"name": " аркадия "}).status_code, 409)

    def test_update(self):
        url = f"/worlds/{self.add()}"
        self.assertEqual(self.api.put(url, json=sample | {"max_players": 10000}).status_code, 200)
        self.assertEqual(self.api.get(url).json()["max_players"], 10000)

    def test_update_conflict(self):
        self.add()
        url = f"/worlds/{self.add(name='Океан')}"
        self.assertEqual(self.api.put(url, json=sample).status_code, 409)
        self.assertEqual(self.api.get(url).json()["name"], "Океан")

    def test_delete(self):
        url = f"/worlds/{self.add(max_players=1)}"
        result = self.api.delete(url)
        self.assertEqual((result.status_code, result.content), (204, b""))
        self.assertEqual(self.api.get(url).status_code, 404)

    def test_missing(self):
        self.assertEqual(self.api.put("/worlds/99", json=sample).status_code, 404)
        self.assertEqual(self.api.delete("/worlds/99").status_code, 404)

    def test_validation(self):
        for bad in [{"name":" "}, {"genre":""}, {"description":"x"*501}, {"extra":1},
                    {"max_players":0}, {"max_players":10001}, {"max_players":True}]:
            with self.subTest(bad=bad):
                self.assertEqual(self.api.post("/worlds", json=sample | bad).status_code, 422)
        self.assertEqual(self.api.post("/worlds", json={}).status_code, 422)
        self.assertEqual(self.api.get("/worlds").json(), [])

    def test_schema(self):
        saved = json.loads(Path("docs/openapi.json").read_text(encoding="utf-8"))
        self.assertEqual(saved, self.api.get("/openapi.json").json())
