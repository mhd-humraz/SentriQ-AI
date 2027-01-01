"""Experimental evidence index and local trend extrapolation; no safety probabilities."""

import numpy as np

# Five crowd indicators from the project blueprint. All thresholds are research assumptions.
WEIGHTS = {"density": 35, "motion": 25, "bottleneck": 20, "growth": 10, "conflict": 10}


def index(observation):
    m = observation["motion"]
    density = observation["per_m2"]
    inputs = {
        "density": None if density is None else min(1, max(0, density / 5)),
        "motion": None if m is None else min(1, max(0, m["speed"] / 45)),
        "bottleneck": None if m is None else float(m["bottleneck"]),
        "growth": None if m is None else min(1, max(0, m["growth"] / 3)),
        "conflict": None if m is None else float(m["conflict"]),
    }
    coverage = sum(WEIGHTS[k] for k, v in inputs.items() if v is not None)
    parts = {
        k: None if v is None else round(v * WEIGHTS[k], 2) for k, v in inputs.items()
    }
    # Do not interpret partial observations as a low score.
    score = round(sum(parts.values()), 2) if coverage == 100 else None
    return dict(score=score, coverage=coverage, parts=parts, method="crowd-index-v1")


def forecast(points, now):
    """Only contiguous, fully measured, same-model historical samples are comparable."""
    if not points or now - points[-1]["created"] > 8:
        return []
    latest = points[-1]
    recent = []
    for row in reversed(points):
        if row["score"] is None or row["model"] != latest["model"]:
            break
        if recent and recent[-1]["created"] - row["created"] > 8:
            break
        recent.append(row)
    recent.reverse()
    if len(recent) < 12 or recent[-1]["created"] - recent[0]["created"] < 60:
        return []
    x = np.array([p["created"] - recent[-1]["created"] for p in recent])
    y = np.array([p["score"] for p in recent])
    slope, intercept = np.polyfit(x, y, 1)
    residual = float(np.sqrt(np.mean((y - (slope * x + intercept)) ** 2)))
    return [
        dict(
            seconds=h,
            linear=round(float(np.clip(intercept + slope * h, 0, 100)), 2),
            persistence=round(float(y[-1]), 2),
            residual_rmse=round(residual, 2),
        )
        for h in (60, 180, 300)
    ]


def evaluate(points):
    """Rolling-origin error comparison. Never train on the target observation."""
    results = {}
    for horizon in (60, 180, 300):
        errors = []
        for i, p in enumerate(points):
            f = forecast(points[: i + 1], p["created"])
            if not f:
                continue
            target = next(
                (q for q in points[i + 1 :] if q["created"] >= p["created"] + horizon),
                None,
            )
            if (
                not target
                or target["created"] - p["created"] - horizon > 8
                or target["score"] is None
                or target["model"] != p["model"]
            ):
                continue
            segment = [q for q in points[i:] if q["created"] <= target["created"]]
            if any(
                q["score"] is None or q["model"] != p["model"] for q in segment
            ) or any(
                b["created"] - a["created"] > 8 for a, b in zip(segment, segment[1:])
            ):
                continue
            pred = next(q for q in f if q["seconds"] == horizon)
            errors.append(
                [
                    pred["linear"] - target["score"],
                    pred["persistence"] - target["score"],
                ]
            )
        results[horizon] = dict(
            n=len(errors),
            linear_mae=(
                round(float(np.abs(errors).mean(axis=0)[0]), 2) if errors else None
            ),
            persistence_mae=(
                round(float(np.abs(errors).mean(axis=0)[1]), 2) if errors else None
            ),
        )
    return results
