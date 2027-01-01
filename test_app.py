import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
import app


class ConsoleTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.addCleanup(setattr, app, "DB", app.DB)
        app.DB = str(Path(folder.name) / "test.sqlite")
        self.client = TestClient(app.app)
        self.station = dict(event="Festival", zone="Hall", camera="East")

    def login(self, role):
        app.create_user("test", "example-only-pass", role)
        response = self.client.post("/api/login", json=dict(name="test", password="example-only-pass"))
        self.assertEqual(response.status_code, 200)

    def test_anonymous(self):
        self.assertEqual(self.client.get("/api/workspace").status_code, 401)

    def test_viewer(self):
        self.login("viewer")
        self.assertEqual(self.client.post("/api/stations", json=self.station).status_code, 403)

    def test_station(self):
        self.login("operator")
        for expected in (201, 409):
            self.assertEqual(self.client.post("/api/stations", json=self.station).status_code, expected)
        self.assertEqual(self.client.get("/api/workspace").json()["stations"][0]["camera"], "East")
        self.assertEqual(self.client.post("/api/stations", json=dict(self.station, zone=" ")).status_code, 422)
        self.client.post("/api/logout")
        self.assertEqual(self.client.get("/api/workspace").status_code, 401)
