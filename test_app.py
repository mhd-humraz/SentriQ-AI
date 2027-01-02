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
            self.assertEqual(preflight.run()["migration"], "004")

    def test_geography(self):
        self.login("operator")
        zone = dict(event="Festival", zone="Gate", lat=10, lon=76, radius=50)
        self.assertEqual(self.client.put("/api/zones", json=zone).status_code, 200)
        self.assertEqual(
            self.client.put("/api/zones", json=dict(zone, lat=91)).status_code, 422
        )
        self.assertEqual(
            self.client.get("/api/workspace").json()["zones"][0]["radius"], 50
        )
        self.assertEqual(self.client.delete("/api/zones/1").status_code, 200)

    def test_media(self):
        import media, subprocess
        from unittest.mock import patch

        self.login("operator")
        with tempfile.TemporaryDirectory() as folder, patch.object(
            media, "ROOT", Path(folder)
        ):
            movie = Path(folder) / "source.mp4"
            subprocess.run(
                [
                    "ffmpeg",
                    "-loglevel",
                    "error",
                    "-f",
                    "lavfi",
                    "-i",
                    "testsrc2=s=320x240:d=1",
                    str(movie),
                ],
                check=True,
            )

            def send(content):
                return self.client.post(
                    "/api/media?title=Test",
                    content=content,
                    headers={"content-type": "application/octet-stream"},
                )

            self.assertEqual(send(b"invalid").status_code, 422)
            with patch.object(media, "LIMIT", 1):
                self.assertEqual(send(b"too large").status_code, 413)
            key = send(movie.read_bytes()).json()["id"]
            url = "/api/media/" + key
            samples = self.client.post(url + "/samples").json()
            self.assertEqual(samples[0]["seconds"], 0)
            self.assertGreaterEqual(samples[0]["detections"], 0)
            self.assertEqual(
                self.client.get(url, headers={"Range": "bytes=0-127"}).status_code, 206
            )
            app.create_user("peer", "example-only-pass", "operator", "Different")
            self.client.post(
                "/api/login", json=dict(name="peer", password="example-only-pass")
            )
            self.assertEqual(self.client.get(url).status_code, 404)
            self.assertEqual(self.client.post(url + "/samples").status_code, 404)
            self.assertEqual(self.client.delete(url).status_code, 404)
            with patch.object(media, "TTL", -1):
                self.client.get("/api/media")
                self.assertFalse(media.path(key).exists())

    def test_frames(self):
        self.login("operator")

        def send(payload):
            return self.client.post(
                "/api/frames?width=160&height=128",
                content=payload,
                headers={"Content-Type": "application/octet-stream"},
            )

        self.assertEqual(send(b"bad").status_code, 422)
        self.assertEqual(send(bytes(160 * 128 * 3)).status_code, 422)
        self.assertEqual(send(bytes(160 * 128 * 7)).status_code, 413)
        self.assertEqual(send(bytes(range(256)) * 240).status_code, 200)

    def test_history(self):
        from unittest.mock import patch
        from history import record, purge
        import history, time

        self.login("operator")
        key = self.client.post(
            "/api/runs", json={"label": "Gate", "kind": "live"}
        ).json()["id"]
        user = dict(org="Default", name="test", role="operator")
        sample = dict(
            model="HOG",
            count=3,
            per_m2=1,
            motion=dict(
                speed=5, growth=1, conflict=False, rapid=False, bottleneck=True
            ),
            hazards=[dict(label="fire", repeat=True)],
            review=dict(
                combined=True, reasons=["Repeated fire", "Possible bottleneck"]
            ),
            repeated_presence=True,
        )
        record(app.engine, user, key, sample, True)
        with patch.object(history.time, "time", return_value=time.time() + 2):
            record(app.engine, user, key, sample, True)
        result = self.client.get("/api/runs/" + key).json()
        self.assertEqual(len(result["points"]), 2)
        self.assertEqual(len(result["incidents"]), 3)
        self.assertNotIn("heat", result["points"][0]["payload"])
        i = result["incidents"][0]
        route = "/api/incidents/" + i["id"]
        decision = dict(status="confirmed", note="Test observation", version=1)
        self.assertEqual(self.client.patch(route, json=decision).status_code, 200)
        self.assertEqual(self.client.patch(route, json=decision).status_code, 409)
        app.create_user("peer", "example-only-pass", "operator", "Other")
        self.client.post(
            "/api/login", json=dict(name="peer", password="example-only-pass")
        )
        self.assertEqual(self.client.get("/api/runs").json(), [])
        self.assertEqual(self.client.get("/api/runs/" + key).status_code, 404)
        self.assertEqual(self.client.patch(route, json=decision).status_code, 404)
        with patch.object(history, "TTL", -1):
            purge(app.engine)
        with app.engine.connect() as db:
            for table in ("runs", "observations", "incidents"):
                self.assertEqual(
                    db.execute(app.text("SELECT count(*) FROM " + table)).scalar(), 0
                )

    def test_history_frame_endpoint(self):
        self.login("operator")
        run = self.client.post(
            "/api/runs", json=dict(label="Demo", kind="replay")
        ).json()["id"]
        payload = bytes(range(256)) * 240
        result = self.client.post(
            "/api/frames?width=160&height=128&run=" + run,
            content=payload,
            headers={"Content-Type": "application/octet-stream"},
        )
        self.assertEqual(result.status_code, 200)
        detail = self.client.get("/api/runs/" + run).json()
        self.assertEqual(len(detail["points"]), 1)
        self.assertEqual(detail["forecast"], [])
        self.assertIsNone(detail["points"][0]["score"])

    def test_operations_alerts(self):
        self.login("admin")
        self.client.post("/api/stations", json=self.station)
        self.client.put(
            "/api/zones",
            json=dict(event="Festival", zone="Hall", lat=10, lon=76, radius=50),
        )
        current = self.client.get("/api/operations").json()
        self.assertFalse(current["stations"][0]["fresh"])
        zone = current["zones"][0]["id"]
        data = dict(
            zone_id=zone,
            duration=5,
            messages=dict(en="Test drill", ml="പരിശീലനം", hi="अभ्यास"),
        )
        alert = self.client.post("/api/alerts", json=data)
        self.assertEqual(alert.status_code, 201)
        key = alert.json()["id"]
        url = "/api/alerts/" + key
        self.assertEqual(
            self.client.patch(url, json=dict(action="publish", version=1)).status_code,
            200,
        )
        self.assertEqual(
            self.client.patch(url, json=dict(action="publish", version=1)).status_code,
            409,
        )
        self.assertEqual(
            self.client.get("/api/operations").json()["alerts"][0]["status"],
            "published",
        )
        self.assertEqual(
            self.client.patch(url, json=dict(action="cancel", version=2)).status_code,
            200,
        )
        app.create_user("peer", "example-only-pass", "operator", "Different")
        self.client.post(
            "/api/login", json=dict(name="peer", password="example-only-pass")
        )
        self.assertEqual(self.client.get("/api/operations").json()["alerts"], [])
        self.assertEqual(
            self.client.patch(url, json=dict(action="publish", version=3)).status_code,
            403,
        )
        self.assertEqual(self.client.post("/api/alerts", json=data).status_code, 422)

    def test_station_history(self):
        from history import record
        from unittest.mock import patch

        self.login("operator")
        self.client.post("/api/stations", json=self.station)
        station = self.client.get("/api/workspace").json()["stations"][0]["id"]
        self.assertEqual(
            self.client.post(
                "/api/runs", json=dict(label="invalid", kind="live", station_id=999)
            ).status_code,
            404,
        )
        run = self.client.post(
            "/api/runs", json=dict(label="Gate", kind="live", station_id=station)
        ).json()["id"]
        user = dict(org="Default", name="test", role="operator")
        sample = dict(
            model="HOG",
            count=3,
            per_m2=None,
            motion=None,
            hazards=None,
            review=dict(combined=False, reasons=[]),
            repeated_presence=False,
        )
        record(app.engine, user, run, sample)
        self.assertTrue(
            self.client.get("/api/operations").json()["stations"][0]["fresh"]
        )
        import operations, time

        with patch.object(operations.time, "time", return_value=time.time() + 10):
            row = self.client.get("/api/operations").json()["stations"][0]
            self.assertFalse(row["fresh"])
            self.assertIsNone(row["count"])
        self.assertEqual(
            self.client.get("/api/runs/" + run + "/evaluation").status_code, 200
        )
        self.client.put(f"/api/stations/{station}", json=dict(self.station, zone="West"))
        moved = self.client.get("/api/operations").json()["stations"][0]
        self.assertIsNone(moved["run"])
        self.assertFalse(moved["fresh"])
