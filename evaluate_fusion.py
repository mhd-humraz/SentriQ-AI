"""Evaluate review rules on independently labeled observation JSONL.

Each row has an observation (the API frame response without heat), and a boolean
human-reviewed positive label for the chosen task. No personal imagery needed.
"""

import json, sys
from intelligence import index, evaluate
from fusion import assess


def compare(rows, threshold=50):
    counts = {k: [0, 0, 0, 0, 0] for k in ("threshold", "independent", "correlated")}
    for row in rows:
        obs = row["observation"]
        actual = row["positive"]
        if type(actual) is not bool:
            raise ValueError("positive must be a boolean")
        score = index(obs)["score"]
        review = assess(obs)
        hazards = obs["hazards"]
        predictions = {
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
            evaluate(rows) if "--forecast" in sys.argv else compare(rows), indent=2
        )
    )
