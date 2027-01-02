"""Check Firebase project pairing without printing key material."""
import argparse
import json
import os
from pathlib import Path
import re
from urllib.parse import urlsplit

PACKAGE = "com.sentriq.sentriq_citizen"
APP_ID = "1:142058862027:android:8bc112818cdeba1c9e724e"
CLIENT = Path(__file__).resolve().parent / "citizen_app/android/app/google-services.json"


def validate(client, topic, api, server=None):
    if not isinstance(client, dict) or "private_key" in client or "type" in client:
        raise ValueError("Expected Android google-services.json only")
    project = client.get("project_info", {}).get("project_id")
    if project != "sentriq-ai":
        raise ValueError("Use the registered sentriq-ai Firebase project")
    if not project or not any(
        c.get("client_info", {}).get("android_client_info", {}).get("package_name") == PACKAGE
        and c.get("client_info", {}).get("mobilesdk_app_id") == APP_ID
        and any(k.get("current_key") for k in c.get("api_key", []))
        for c in client.get("client", [])
    ):
        raise ValueError("Register the Android package " + PACKAGE + " and download its client JSON")
    if not re.fullmatch(r"[A-Za-z0-9_-]{8,80}", topic):
        raise ValueError("Set DRILL_PUSH_TOPIC to 8-80 letters, numbers, underscores or hyphens")
    u = urlsplit(api)
    if api != "http://127.0.0.1:8000" and (
        u.scheme != "https" or not u.hostname or u.username is not None
        or u.path not in ("", "/") or u.query or u.fragment or u.port == 0
        or any(c.isspace() for c in api)
    ):
        raise ValueError("Use an HTTPS origin or http://127.0.0.1:8000 for USB")
    if server is not None and (
        server.get("type") != "service_account" or server.get("project_id") != project
        or not server.get("private_key") or not server.get("client_email")
    ):
        raise ValueError("Server credentials must belong to the same Firebase project")


def verify_sender(key, topic):
    """Validate FCM authorization without delivering a notification."""
    import firebase_admin
    from firebase_admin import credentials, messaging

    app = firebase_admin.initialize_app(
        credentials.Certificate(str(key)), {"httpTimeout": 10}, name="sender-check"
    )
    try:
        message = messaging.Message(topic=topic, data={"kind": "drill_refresh"})
        messaging.send(message, dry_run=True, app=app)
    finally:
        firebase_admin.delete_app(app)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--ci", action="store_true")
    mode.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        if args.ci:
            client = json.loads(os.environ["CLIENT_CONFIG"])
            validate(client, os.environ["TOPIC"], os.environ["API"])
            CLIENT.write_text(json.dumps(client), encoding="utf8")
        else:
            key = Path(os.environ["DRILL_PUSH_CREDENTIALS"]).resolve()
            if key.is_relative_to(CLIENT.parents[3]):
                raise ValueError("Move the Admin key outside the repository")
            validate(json.loads(CLIENT.read_text(encoding="utf-8-sig")),
                     os.environ["DRILL_PUSH_TOPIC"],
                     os.getenv("SENTRIQ_API", "http://127.0.0.1:8000"),
                     json.loads(key.read_text(encoding="utf-8-sig")))
    except (KeyError, OSError, ValueError, TypeError, AttributeError) as exc:
        raise SystemExit(f"Configuration check failed: {exc}") from None
    if args.dry_run:
        try:
            verify_sender(key, os.environ["DRILL_PUSH_TOPIC"])
        except Exception:
            raise SystemExit("FCM validation failed. Check Admin SDK, key, permissions and connectivity.") from None
        print("FCM accepted the validation request. No notification was sent.")
    print("Configuration structure OK. Delivery still requires a phone test.")
