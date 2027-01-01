"""Experimental, camera-relative measurements for fixed-view video."""

import base64, hashlib, os
from pathlib import Path
from functools import lru_cache
import cv2
import numpy as np

SHA = "accca83ce1d9e669af2f0ece57b4c934caf6b650452e252adf7db270990f9be8"
MODEL = Path(os.getenv("CSR_MODEL", "models/CSRNet_lite.onnx"))


@lru_cache(maxsize=1)
def session():
    if not MODEL.is_file() or hashlib.sha256(MODEL.read_bytes()).hexdigest() != SHA:
        raise ValueError("Install the verified CSRNet Lite weights first")
    import onnxruntime as ort

    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    return ort.InferenceSession(str(MODEL), options, providers=["CPUExecutionProvider"])


def density(frame):
    image = cv2.resize(frame, (1024, 768))[:, :, ::-1].astype(np.float32) / 255
    image = (image - np.array([0.485, 0.456, 0.406], np.float32)) / np.array(
        [0.229, 0.224, 0.225], np.float32
    )
    result = session().run(None, {"input": image.transpose(2, 0, 1)[None]})[0][0, 0]
    if not np.isfinite(result).all():
        raise ValueError("Invalid model output")
    return np.maximum(result, 0)


def people(frame):
    detector = cv2.HOGDescriptor()
    detector.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())
    boxes, _ = detector.detectMultiScale(
        frame, winStride=(8, 8), padding=(8, 8), scale=1.08
    )
    return [(int(x + w / 2), int(y + h / 2)) for x, y, w, h in boxes]


def crossings(before, after, line):
    pairs = sorted(
        (np.hypot(x - a, y - b), i, j)
        for i, (x, y) in enumerate(before)
        for j, (a, b) in enumerate(after)
    )
    used = set()
    matched = set()
    incoming = outgoing = 0
    for distance, i, j in pairs:
        if distance > 60 or i in used or j in matched:
            continue
        used.add(i)
        matched.add(j)
        x = before[i][0]
        a = after[j][0]
        incoming += int(x < line <= a)
        outgoing += int(a < line <= x)
    return incoming, outgoing


def motion(a, b, dt):
    flow = cv2.calcOpticalFlowFarneback(a, b, None, 0.5, 3, 21, 3, 5, 1.2, 0)
    x, y = flow[:, :, 0], flow[:, :, 1]
    speed = np.hypot(x, y) / dt
    active = speed > 2
    dx, dy = (float(np.median(v[active])) if active.any() else 0 for v in (x, y))
    direction = (
        "still"
        if active.mean() < 0.01
        else (
            ("right" if dx > 0 else "left")
            if abs(dx) > abs(dy)
            else ("down" if dy > 0 else "up")
        )
    )
    conflict = any(min((v > 1).mean(), (v < -1).mean()) > 0.08 for v in (x, y))
    return dict(
        speed=round(float(np.percentile(speed, 90)), 1),
        direction=direction,
        conflict=bool(conflict),
        rapid=bool((speed > 45).mean() > 0.15),
    )


def inspect_frame(frame, previous=None, dt=1, area=None, dense=False):
    h, w = frame.shape[:2]
    if h < 128 or w < 64:
        raise ValueError("Use a larger region")
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    if gray.std() < 8 or gray.mean() < 18 or gray.mean() > 240:
        raise ValueError("Insufficient contrast or lighting. Count unavailable.")
    points = people(frame)
    heat = np.zeros((h, w), np.float32)
    for x, y in points:
        heat[y, x] += 1
    heat = cv2.GaussianBlur(heat, (0, 0), max(5, w / 32))
    count = len(points)
    if dense:
        heat = density(frame)
        count = round(float(heat.sum()), 1)
        heat = cv2.resize(heat, (w, h))
    intensity = (heat / max(float(heat.max()), 1e-8) * 255).astype(np.uint8)
    overlay = cv2.applyColorMap(intensity, cv2.COLORMAP_TURBO)
    canvas = cv2.addWeighted(frame, 0.48, overlay, 0.52, 0)
    canvas[intensity < 15] = frame[intensity < 15]
    cv2.line(canvas, (w // 2, 0), (w // 2, h - 1), (220, 240, 240), 1)
    jpg = cv2.imencode(".jpg", canvas, [cv2.IMWRITE_JPEG_QUALITY, 76])[1]
    result = dict(
        count=count,
        per_m2=round(count / area, 3) if area else None,
        heat=base64.b64encode(jpg).decode(),
        model="CSRNet Lite" if dense else "HOG",
        motion=None,
        repeated_presence=None,
    )
    if previous is not None and previous.shape == frame.shape and 0.02 <= dt <= 3:
        stats = motion(cv2.cvtColor(previous, cv2.COLOR_BGR2GRAY), gray, dt)
        prior = people(previous)
        result["repeated_presence"] = any(
            np.hypot(x - a, y - b) <= 60 for x, y in points for a, b in prior
        )
        stats["incoming"], stats["outgoing"] = crossings(prior, points, w / 2)
        stats["growth"] = round((len(points) - len(prior)) / dt, 2)
        stats["bottleneck"] = bool(
            len(points) >= 3
            and len(prior) >= 3
            and stats["speed"] < 3
            and sum(abs(x - w / 2) < w * 0.2 for x, y in points) >= 3
        )
        result["motion"] = stats
    return result


if __name__ == "__main__":
    import subprocess, tempfile

    MODEL.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=MODEL.parent) as tmp:
        target = Path(tmp) / "weights"
        subprocess.run(
            [
                "curl",
                "-fL",
                "https://huggingface.co/muasifk/CSRNet_lite/resolve/58be59cbf614a58bc83b4e06eb65dcfc99719cbb/CSRNet_lite.onnx",
                "-o",
                str(target),
            ],
            check=True,
        )
        if hashlib.sha256(target.read_bytes()).hexdigest() != SHA:
            raise ValueError("Unexpected weights")
        target.replace(MODEL)
    print("CSRNet Lite installed", MODEL)
