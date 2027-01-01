"""Experimental co-occurrence review. No probability, dispatch or routing."""


def assess(observation):
    motion = observation["motion"]
    signals = observation["hazards"]
    missing = []
    reasons = []
    if signals is None:
        missing.append("Hazard detector disabled")
    else:
        for candidate in signals:
            if candidate["label"] == "possible fall":
                reasons.append("Possible posture change")
            elif candidate["repeat"]:
                reasons.append("Repeated " + candidate["label"])
            else:
                reasons.append("Single-frame " + candidate["label"])
    if motion is None:
        missing.append("No comparable frame pair")
    else:
        for flag, explanation in (
            ("conflict", "Opposing motion"),
            ("rapid", "Rapid motion"),
            ("bottleneck", "Possible bottleneck"),
        ):
            if motion[flag]:
                reasons.append(explanation)
    if observation["per_m2"] is None:
        missing.append("Area uncalibrated")
    reasons = list(dict.fromkeys(reasons))
    movement = motion is not None and any(
        motion[k] for k in ("rapid", "conflict", "bottleneck")
    )
    sustained = any(c["repeat"] or c["label"] == "possible fall" for c in signals or [])
    # Co-location in one crop and sample pair does not prove causality.
    combined = bool(movement and sustained)
    return {
        "combined": combined,
        "reasons": reasons,
        "missing": missing,
        "rule": "review-v1",
    }
