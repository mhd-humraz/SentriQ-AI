"""Local reviewed route cards and optional, content-free Firebase drill updates."""
import datetime
import json
import logging
import os
from pathlib import Path
import re
from threading import Lock

lock = Lock()
log = logging.getLogger(__name__)


def route_for(row, language, now):
    path = os.getenv("DRILL_ROUTE_FILE")
    if not path:
        return None
    try:
        plans = json.loads(Path(path).read_text(encoding="utf8"))
        for plan in plans:
            if (plan["org"] != os.environ["CITIZEN_DRILL_ORG"].strip()
                    or plan["event"] != row["event"] or plan["zone"] != row["zone"]
                    or plan["alert_id"] != row["id"] or plan["approved"] is not True
                    or plan["open"] is not True
                    or not now < plan["valid_until"] <= row["expires"]):
                continue
            steps = plan["steps"][language]
            if (isinstance(steps, list) and 2 <= len(steps) <= 12
                    and all(isinstance(s, str) and s.strip() and len(s) <= 140 for s in steps)):
                return dict(steps=steps, until=plan["valid_until"])
    except (TypeError, ValueError, KeyError, OSError):
        log.warning("Drill route configuration unavailable")
    return None


def deliver(alert, status):
    topic = os.getenv("DRILL_PUSH_TOPIC", "")
    credentials = os.getenv("DRILL_PUSH_CREDENTIALS", "")
    if (not credentials or not re.fullmatch(r"[a-zA-Z0-9_-]{8,80}", topic)
            or not alert["org"] or not alert["event"]
            or alert["org"] != os.getenv("CITIZEN_DRILL_ORG", "").strip()
            or alert["event"] != os.getenv("CITIZEN_DRILL_EVENT", "").strip()
            or (status == "cancelled" and alert["status"] != "published")):
        return "disabled"
    try:
        import firebase_admin as firebase
        from firebase_admin import credentials as certs, messaging
        with lock:
            try:
                client = firebase.get_app("drills")
            except ValueError:
                client = firebase.initialize_app(
                    certs.Certificate(credentials),
                    {"httpTimeout": 5}, name="drills")
        message = messaging.Message(
            topic=topic, data={"kind": "drill_refresh"},
            android=messaging.AndroidConfig(
                ttl=datetime.timedelta(seconds=30), collapse_key="drill_refresh"))
        messaging.send(message, app=client)
        return "accepted"
    except Exception:
        log.warning("Drill push failed. Check Firebase credentials and connectivity.")
        return "failed"
