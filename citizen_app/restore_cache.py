"""Restore missing hosted packages from a trusted app lockfile using system TLS."""
import concurrent.futures
import hashlib
import os
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile
import yaml


def restore(item):
    name, package = item
    if package["source"] != "hosted":
        return
    source = package["description"]
    key = name + "-" + package["version"]
    if (source["url"] != "https://pub.dev" or source["name"] != name
            or not re.fullmatch(r"[A-Za-z0-9_.+-]+", key)):
        raise ValueError("Unexpected package source")
    root = Path(os.environ.get("PUB_CACHE") or (
        Path(os.environ["LOCALAPPDATA"]) / "Pub" / "Cache"
        if os.name == "nt" else Path.home() / ".pub-cache"))
    dest = root / "hosted" / "pub.dev" / key
    stamp = root / "hosted-hashes" / "pub.dev" / (key + ".sha256")
    if dest.exists():
        if not stamp.exists() or stamp.read_text().strip() != source["sha256"]:
            raise ValueError(f"Existing cache entry needs review: {key}")
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as temp:
        archive = Path(temp) / "archive.tar.gz"
        subprocess.run(["curl", "--proto", "=https", "--proto-redir", "=https",
                        "-fsSL", "--retry", "2", "--max-time", "90",
                        f"https://pub.dev/api/archives/{key}.tar.gz", "-o", str(archive)],
                       check=True)
        if hashlib.sha256(archive.read_bytes()).hexdigest() != source["sha256"]:
            raise ValueError(f"Digest mismatch for {key}")
        with tarfile.open(archive) as contents:
            contents.extractall(Path(temp) / "package", filter="data")
        (Path(temp) / "package").rename(dest)
        stamp.parent.mkdir(parents=True, exist_ok=True)
        stamp.write_text(source["sha256"])


if __name__ == "__main__":
    lock = yaml.safe_load(Path(__file__).with_name("pubspec.lock").read_text())
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        list(pool.map(restore, lock["packages"].items()))
    print("App package cache ready. Run flutter pub get --offline.")
