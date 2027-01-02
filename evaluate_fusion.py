"""Evaluate review rules on independently labeled observation JSONL.

Each row has an observation (the API frame response without heat), and a boolean
human-reviewed positive label for the chosen task. No personal imagery needed.
"""

import json, sys, math, statistics
from intelligence import index, evaluate
from fusion import assess


def predict(obs, threshold):
    score = index(obs)["score"]
    review = assess(obs)
    hazards = obs["hazards"]
    return {
        "threshold": None if score is None else score >= threshold,
        "independent": (
            None
            if hazards is None
            else any(h["repeat"] or h["label"] == "possible fall" for h in hazards)
        ),
        "correlated": (
            None if hazards is None or obs["motion"] is None else review["combined"]
        ),
    }


def episodes(clips, threshold=50):
    """Evaluate one independent, fully annotated recording per row."""
    stats = {name: [0, 0, [], 0, 0] for name in ("threshold", "independent", "correlated")}
    for clip in clips:
        duration = float(clip["duration"])
        onset = clip["onset"]
        if not math.isfinite(duration) or duration <= 0 or (
            onset is not None and not 0 <= onset < duration
        ):
            raise ValueError("Invalid duration or onset in seconds")
        active = set()
        detected = set()
        previous = -1
        for sample in clip["samples"]:
            at = sample["at"]
            if not 0 <= at < duration or at <= previous:
                raise ValueError("Samples must be ordered and within the clip")
            previous = at
            for name, flag in predict(sample["observation"], threshold).items():
                stat = stats[name]
                if flag is None:
                    stat[4] += 1
                    continue
                if not flag:
                    active.discard(name)
                elif name not in active:
                    active.add(name)
                    if onset is None:
                        stat[0] += 1
                    elif name not in detected:
                        detected.add(name)
                        stat[2].append(onset - at)
        for name, stat in stats.items():
            if onset is None:
                stat[1] += duration
            elif name not in detected:
                stat[3] += 1
    return {
        name: dict(false_alarms=fp, negative_seconds=seconds,
                   false_alarms_per_hour=fp * 3600 / seconds if seconds else None,
                   detected=len(leads), missed=missed, unknown_samples=unknown,
                   median_lead_seconds=statistics.median(leads) if leads else None)
        for name, (fp, seconds, leads, missed, unknown) in stats.items()
    }


def compare(rows, threshold=50):
    counts = {k: [0, 0, 0, 0, 0] for k in ("threshold", "independent", "correlated")}
    for row in rows:
        obs = row["observation"]
        actual = row["positive"]
        if type(actual) is not bool:
            raise ValueError("positive must be a boolean")
        predictions = predict(obs, threshold)
        for name, value in predictions.items():
            slot = (
                4
                if value is None
                else (0 if actual else 1) if value else (2 if actual else 3)
            )
            counts[name][slot] += 1
    out = {}
    for name, (tp, fp, fn, tn, unknown) in counts.items():
        out[name] = dict(
            tp=tp,
            fp=fp,
            fn=fn,
            tn=tn,
            unknown=unknown,
            precision=tp / (tp + fp) if tp + fp else None,
            recall=tp / (tp + fn) if tp + fn else None,
            f1=2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None,
        )
    return out


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf8") as f:
        rows = [json.loads(line) for line in f if line.strip()]
    print(
        json.dumps(
            evaluate(rows) if "--forecast" in sys.argv else episodes(rows) if "--episodes" in sys.argv else compare(rows), indent=2
        )
    )
