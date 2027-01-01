"""Optional CPU ONNX detectors. Download only from the CLI."""

import hashlib, os, subprocess, tempfile
from functools import lru_cache
from pathlib import Path
import cv2, numpy as np

ROOT = Path(os.getenv("MODEL_DIR", "models"))
MODELS = {
    "pose": (
        "Xenova/yolov8n-pose/resolve/da4224085e2f6ce4c9ff9b670e28765194619db2/onnx/model.onnx",
        "04f6d2416266f2aba6c5ba8b26de33ed9eba3279f972ac02e33f9f1366547586",
    ),
    "fire": (
        "tanzfisch/fire-smoke-yolov8n-onnx/resolve/209a8de93ad707768a2ed86a90fe99593b562ab5/fire-smoke-yolov8n.onnx",
        "e0f424ebecedd80ba9be95e06d22a68015098762ceecade0eebfd3029a35f48c",
    ),
}


def available(name):
    return (ROOT / (name + ".onnx")).is_file()


@lru_cache(maxsize=2)
def model(name):
    import onnxruntime as ort

    file = ROOT / (name + ".onnx")
    if (
        not file.exists()
        or hashlib.sha256(file.read_bytes()).hexdigest() != MODELS[name][1]
    ):
        raise ValueError("Install verified weights with python detectors.py")
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    return ort.InferenceSession(str(file), opts, providers=["CPUExecutionProvider"])


def detect(image, name="pose"):
    h, w = image.shape[:2]
    scale = 640 / max(w, h)
    nw, nh = round(w * scale), round(h * scale)
    x, y = (640 - nw) // 2, (640 - nh) // 2
    canvas = np.full((640, 640, 3), 114, np.uint8)
    canvas[y : y + nh, x : x + nw] = cv2.resize(image, (nw, nh))
    tensor = cv2.dnn.blobFromImage(canvas, 1 / 255.0, swapRB=True)
    rows = model(name).run(None, {"images": tensor})[0][0].T
    objects = []
    for index, label in enumerate(["person"] if name == "pose" else ["smoke", "fire"]):
        threshold = 0.35 if name == "pose" else 0.5
        candidates = rows[rows[:, 4 + index] >= threshold]
        if not len(candidates):
            continue
        boxes = candidates[:, :4].copy()
        boxes[:, :2] -= boxes[:, 2:] / 2
        boxes[:, :2] -= [x, y]
        boxes /= scale
        for i in cv2.dnn.NMSBoxes(
            boxes.tolist(), candidates[:, 4 + index].tolist(), threshold, 0.45
        ):
            a, b, c, d = boxes[i]
            box = [
                max(0, int(a)),
                max(0, int(b)),
                min(w, int(a + c)),
                min(h, int(b + d)),
            ]
            if box[2] <= box[0] or box[3] <= box[1]:
                continue
            obj = dict(
                label=label, score=round(float(candidates[i, 4 + index]), 3), box=box
            )
            if name == "pose":
                points = candidates[i, 5:].reshape(17, 3)
                torso = points[[5, 6, 11, 12]]
                if torso[:, 2].min() > 0.45:
                    dx, dy = torso[:2, :2].mean(0) - torso[2:, :2].mean(0)
                    obj["posture"] = (
                        "horizontal"
                        if abs(dx) > abs(dy) * 1.3 and c > d
                        else (
                            "upright"
                            if abs(dy) > abs(dx) * 1.3 and d > c
                            else "unclear"
                        )
                    )
            objects.append(obj)
    return objects


if __name__ == "__main__":
    ROOT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        for name, (url, expected) in MODELS.items():
            f = Path(tmp) / (name + ".onnx")
            subprocess.run(
                ["curl", "-fL", "https://huggingface.co/" + url, "-o", str(f)],
                check=True,
            )
            if hashlib.sha256(f.read_bytes()).hexdigest() != expected:
                raise ValueError(name)
            f.replace(ROOT / f.name)


def center(obj):
    x, y, r, b = obj["box"]
    return ((x + r) // 2, (y + b) // 2)


def overlap(first, second):
    a, b, c, d = first["box"]
    x, y, r, s = second["box"]
    intersection = max(0, min(c, r) - max(a, x)) * max(0, min(d, s) - max(b, y))
    return intersection / max(1, (c - a) * (d - b) + (r - x) * (s - y) - intersection)


def review(current, prior):
    """Two-frame candidate rules. No identity association or public alerts."""
    signals = []
    for obj in current:
        label = obj["label"]
        if label == "person":
            if obj.get("posture") != "horizontal":
                continue
            matched = any(
                old.get("posture") == "upright"
                and overlap(old, obj) > 0.08
                and center(obj)[1] > center(old)[1]
                for old in prior
            )
            if not matched:
                continue
            label = "possible fall"
        else:
            matched = any(
                old["label"] == label and overlap(old, obj) > 0.15 for old in prior
            )
        signals.append(
            dict(
                label=label,
                score=obj["score"],
                box=obj["box"],
                repeat=matched and label != "possible fall",
            )
        )
    return signals
