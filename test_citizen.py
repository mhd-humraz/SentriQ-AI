import os
import time
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import text

import app
from citizen import distance_m
import test_app


class CitizenTests(unittest.TestCase):
    def setUp(self):
        test_app.ConsoleTests.setUp(self)
        self.guest = TestClient(app.app)
        test_app.ConsoleTests.login(self, "admin")
        self.client.put(
            "/api/zones",
            json=dict(event="Festival", zone="Hall", lat=10, lon=76, radius=100),
        )
        zone = self.client.get("/api/operations").json()["zones"][0]["id"]
        self.key = self.client.post(
            "/api/alerts",
            json=dict(zone_id=zone, duration=5, messages=dict(en="Exercise", ml="പരിശീലനം", hi="अभ्यास")),
        ).json()["id"]
        self.endpoint = "/api/citizen/drills"
        self.check = dict(consent=True, lat=10, lon=76, language="ml")
        self.addCleanup(patch.stopall)
        patch.dict(os.environ, CITIZEN_DRILL_ORG="Default", CITIZEN_DRILL_EVENT="Festival").start()

    def read(self, **kwargs):
        return self.guest.post(self.endpoint, json=dict(self.check, **kwargs))

    def publish(self):
        self.assertEqual(self.client.patch("/api/alerts/" + self.key, json=dict(action="publish", version=1)).status_code, 200)

    def test_disabled_and_consent(self):
        with patch.dict(os.environ, CITIZEN_DRILL_ORG=""):
            self.assertEqual(self.read().status_code, 503)
        self.assertEqual(self.read(consent=False).status_code, 422)
        self.assertEqual(self.read(lat=91).status_code, 422)
        self.assertEqual(self.read(language="fr").status_code, 422)

    def test_target_lifecycle_and_privacy(self):
        self.assertEqual(self.read().json()["alerts"], [])
        self.publish()
        r = self.read()
        self.assertEqual(r.status_code, 200)
        alert = r.json()["alerts"][0]
        self.assertEqual(set(alert), {"id", "event", "zone", "message", "expires", "drill"})
        self.assertTrue(alert["drill"])
        self.assertEqual(alert["message"], "പരിശീലനം")
        self.assertEqual(self.read(language="hi").json()["alerts"][0]["message"], "अभ्यास")
        self.assertEqual(self.read(lat=10.01).json()["alerts"], [])
        self.assertEqual(r.headers["cache-control"], "no-store")
        with patch.dict(os.environ, CITIZEN_DRILL_ORG="Other"):
            self.assertEqual(self.read().json()["alerts"], [])
        with patch.dict(os.environ, CITIZEN_DRILL_EVENT="Other"):
            self.assertEqual(self.read().json()["alerts"], [])
        self.client.patch("/api/alerts/" + self.key, json=dict(action="cancel", version=2))
        self.assertEqual(self.read().json()["alerts"], [])

    def test_expiry(self):
        self.publish()
        with app.engine.begin() as db:
            db.execute(text("UPDATE alerts SET expires=:expiry WHERE id=:id"), dict(expiry=time.time()-1, id=self.key))
        self.assertEqual(self.read().json()["alerts"], [])

    def test_distance(self):
        self.assertEqual(distance_m(10, 76, 10, 76), 0)
        self.assertLess(distance_m(0, 179.9999, 0, -179.9999), 25)

    def test_reviewed_route(self):
        import tempfile, json
        from pathlib import Path
        self.publish()
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "routes.json"
            plan = dict(org="Default", event="Festival", zone="Hall", alert_id=self.key,
                        approved=True, open=True, valid_until=time.time()+120,
                        steps={"ml": ["A", "B"]})
            with patch.dict(os.environ, DRILL_ROUTE_FILE=str(file)):
                file.write_text(json.dumps([plan]))
                self.assertEqual(self.read().json()["alerts"][0]["route"]["steps"], ["A", "B"])
                for change in [dict(open=False), dict(approved=False), dict(alert_id="other"),
                               dict(valid_until=0), dict(zone="other"), dict(org="other")]:
                    file.write_text(json.dumps([dict(plan, **change)]))
                    self.assertNotIn("route", self.read().json()["alerts"][0])

    def test_push_scope(self):
        from drill_delivery import deliver
        from unittest.mock import MagicMock
        sdk = MagicMock()
        row = dict(org="Default", event="Festival", status="draft")
        with patch.dict("sys.modules", firebase_admin=sdk), patch.dict(
            os.environ, DRILL_PUSH_TOPIC="test_topic", DRILL_PUSH_CREDENTIALS="fixture"):
            self.assertEqual(deliver(row, "cancelled"), "disabled")
            self.assertEqual(deliver(dict(row, org="other"), "published"), "disabled")
            sdk.messaging.send.assert_not_called()
            self.assertEqual(deliver(row, "published"), "accepted")
            self.assertEqual(sdk.messaging.Message.call_args.kwargs["data"], {"kind":"drill_refresh"})
            sdk.messaging.send.side_effect = RuntimeError()
            self.assertEqual(deliver(row, "published"), "failed")
