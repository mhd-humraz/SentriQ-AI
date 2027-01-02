"""Measure local clip sampling throughput using a deterministic synthetic clip."""
import json
import platform
import statistics
import tempfile
import time
from pathlib import Path

import cv2
import numpy as np
from vision import sample


def run():
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "fixture.avi"
        writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"MJPG"), 10, (640, 480))
        try:
            if not writer.isOpened():
                raise RuntimeError("MJPG video writer unavailable")
            rng = np.random.default_rng(42)
            for _ in range(120):
                writer.write(rng.integers(0, 256, (480, 640, 3), dtype=np.uint8))
        finally:
            writer.release()
        sample(path)
        timings = []
        for _ in range(5):
            start = time.perf_counter()
            rows = sample(path)
            timings.append(time.perf_counter() - start)
            if len(rows) != 12:
                raise RuntimeError("Incomplete fixture")
        return dict(platform=platform.machine(), opencv=cv2.__version__,
                    model=rows[0]["model"], samples_per_pass=12,
                    seconds=timings, median_samples_per_second=12/statistics.median(timings))


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
