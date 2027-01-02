"""Fetch the registered Android client config locally and build a campus debug APK."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile

from firebase_check import APP_ID, CLIENT, validate

USB = "http://127.0.0.1:8000"
ROOT = Path(__file__).resolve().parent


def run(name, *args, cwd=ROOT):
    exe = shutil.which(name)
    if not exe:
        raise SystemExit(f"Install {name} and add it to PATH first.")
    subprocess.run([exe, *args], cwd=cwd, check=True)


def prepare(api, topic):
    with tempfile.TemporaryDirectory() as folder:
        source = CLIENT
        if not source.exists():
            source = Path(folder) / "google-services.json"
            run("firebase", "apps:sdkconfig", "ANDROID", APP_ID, "--project",
                "sentriq-ai", "--non-interactive", "--out", str(source), cwd=folder)
        config = json.loads(source.read_text(encoding="utf-8-sig"))
        validate(config, topic, api)
        if source != CLIENT:
            with CLIENT.open("x", encoding="utf8") as target:
                json.dump(config, target)
    print("Verified the SentriQ Android client configuration.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config-only", action="store_true")
    args = parser.parse_args()
    api = os.environ.get("SENTRIQ_API", USB)
    topic = os.environ.get("DRILL_PUSH_TOPIC", "festival_demo_2027")
    prepare(api, topic)
    if args.config_only:
        return
    app = ROOT / "citizen_app"
    run("flutter", "pub", "get", "--enforce-lockfile", cwd=app)
    run("flutter", "analyze", "--no-pub", cwd=app)
    run("flutter", "test", "--no-pub", cwd=app)
    flags = ["--dart-define=ALLOW_LOCAL_HTTP=true"] if api == USB else []
    run("flutter", "build", "apk", "--debug", f"--dart-define=SENTRIQ_API={api}",
        f"--dart-define=DRILL_PUSH_TOPIC={topic}", *flags, cwd=app)
    apk = app / "build/app/outputs/flutter-apk/app-debug.apk"
    with zipfile.ZipFile(apk) as archive:
        if archive.testzip() or "AndroidManifest.xml" not in archive.namelist():
            raise SystemExit("APK archive verification failed")
    print("Built", apk)


if __name__ == "__main__":
    main()
