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
