"""Phase 8 local checks. Missing tools count as failures."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent
CHECKS = [
    (".", [sys.executable, "-m", "unittest"]),
    (".", ["npm", "test", "--prefix", "portal"]),
    (".", ["npm", "run", "build", "--prefix", "portal"]),
    ("citizen_app", ["flutter", "pub", "get", "--enforce-lockfile"]),
    ("citizen_app", ["flutter", "analyze", "--no-pub"]),
    ("citizen_app", ["flutter", "test", "--no-pub"]),
    ("citizen_app", ["flutter", "build", "apk", "--debug", "--no-pub"]),
]


def run():
    results = []
    for folder, command in CHECKS:
        start = time.monotonic()
        executable = shutil.which(command[0])
        status = "missing"
        if executable:
            try:
                status = subprocess.run(
                    [executable, *command[1:]], cwd=ROOT / folder,
                    timeout=1200, stdout=sys.stderr
                ).returncode
            except subprocess.TimeoutExpired:
                status = "timeout"
        results.append(dict(check=command, status=status,
                            seconds=round(time.monotonic() - start, 2)))
    print(json.dumps(results, indent=2))
    return int(any(row["status"] != 0 for row in results))


if __name__ == "__main__":
    sys.exit(run())
