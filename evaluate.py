"""Evaluate authorized held-out images with a CSV of image,count,scene."""

import csv, sys, json
from pathlib import Path
import cv2
import numpy as np
from crowd import inspect_frame


def evaluate(manifest, dense=False):
    errors = []
    rejected = 0
    scenes = set()
    with manifest.open(encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            path = manifest.parent / row["image"]
            actual = int(row["count"])
            if actual < 0 or not row["scene"].strip():
                raise ValueError("Invalid label")
            scenes.add(row["scene"])
            image = cv2.imread(str(path))
            if image is None:
                raise ValueError(str(path))
            scale = min(640 / image.shape[1], 480 / image.shape[0], 1)
            try:
                result = inspect_frame(
                    cv2.resize(image, None, fx=scale, fy=scale), dense=dense
                )
            except ValueError as exc:
                if "contrast" not in str(exc):
                    raise
                rejected += 1
                continue
            errors.append(result["count"] - actual)
    if not errors:
        raise ValueError("No usable test samples")
    return dict(
        model="CSRNet Lite with pose guard" if dense else result["model"],
        scenes=len(scenes),
        accepted=len(errors),
        rejected=rejected,
        mae=float(np.mean(np.abs(errors))),
        rmse=float(np.sqrt(np.mean(np.square(errors)))),
    )


if __name__ == "__main__":
    print(json.dumps(evaluate(Path(sys.argv[1]), "--dense" in sys.argv)))
