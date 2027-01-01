import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
import app


class ConsoleTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        from alembic import command, config
        import os
        from unittest.mock import patch

        url = "sqlite:///" + str(Path(folder.name) / "test.sqlite")
        with patch.dict(os.environ, DATABASE_URL=url):
            command.upgrade(config.Config("alembic.ini"), "head")
        self.addCleanup(setattr, app, "engine", app.engine)
        app.engine = app.create_engine(url)
        self.addCleanup(app.engine.dispose)
        self.client = TestClient(app.app)
        self.station = dict(event="Festival", zone="Hall", camera="East")

    def login(self, role):
        app.create_user("test", "example-only-pass", role)
        response = self.client.post(
            "/api/login", json=dict(name="test", password="example-only-pass")
        )
        self.assertEqual(response.status_code, 200)

    def test_anonymous(self):
        self.assertEqual(self.client.get("/api/workspace").status_code, 401)

    def test_viewer(self):
        self.login("viewer")
        self.assertEqual(
            self.client.post("/api/stations", json=self.station).status_code, 403
        )

    def test_station(self):
        self.login("operator")
        for expected in (201, 409):
            self.assertEqual(
                self.client.post("/api/stations", json=self.station).status_code,
                expected,
            )
        self.assertEqual(
            self.client.get("/api/workspace").json()["stations"][0]["camera"], "East"
        )
        self.assertEqual(
            self.client.post(
                "/api/stations", json=dict(self.station, zone=" ")
            ).status_code,
            422,
        )
        self.client.post("/api/logout")
        self.assertEqual(self.client.get("/api/workspace").status_code, 401)

    def test_boundaries(self):
        self.login("admin")
        self.client.post("/api/stations", json=self.station)
        app.create_user("other", "example-only-pass", "admin", "Other")
        self.client.post(
            "/api/login", json=dict(name="other", password="example-only-pass")
        )
        self.assertEqual(self.client.get("/api/workspace").json()["stations"], [])
        self.assertEqual(self.client.delete("/api/stations/1").status_code, 404)
        self.assertEqual(self.client.patch("/api/members/test/viewer").status_code, 404)
        self.assertEqual(
            self.client.put("/api/stations/1", json=self.station).status_code, 404
        )

    def test_revocation(self):
        self.login("admin")
        app.create_user("second", "example-only-pass", "operator")
        second = TestClient(app.app)
        second.post(
            "/api/login", json=dict(name="second", password="example-only-pass")
        )
        self.assertEqual(
            self.client.patch("/api/members/second/viewer").status_code, 200
        )
        self.assertEqual(second.get("/api/workspace").status_code, 401)

    def test_update_and_remove(self):
        self.login("operator")
        self.client.post("/api/stations", json=self.station)
        self.assertEqual(
            self.client.put(
                "/api/stations/1", json=dict(self.station, zone="West")
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.get("/api/workspace").json()["stations"][0]["zone"], "West"
        )
        self.assertEqual(self.client.delete("/api/stations/1").status_code, 200)
        self.assertEqual(self.client.get("/api/workspace").json()["stations"], [])

    def test_worker(self):
        from worker import preflight
        from unittest.mock import patch
        import os

        with patch.dict(os.environ, DATABASE_URL=str(app.engine.url)):
            self.assertEqual(preflight.run()["migration"], "001")
