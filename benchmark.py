"""Local reproduction of small diagnostic samples. Requires pyarrow for Parquet."""

import argparse
from pathlib import Path
import numpy as np
import cv2
import crowd, detectors


def resize(image):
    scale = min(640 / image.shape[1], 480 / image.shape[0], 1)
    return cv2.resize(image, None, fx=scale, fy=scale)


def report(actual, estimates):
    e = np.array(estimates) - np.array(actual)
    return dict(
        n=len(e), mae=float(np.mean(abs(e))), rmse=float(np.sqrt(np.mean(e**2)))
    )


def coco(root):
    labels = []
    hog = []
    pose = []
    for file in sorted((root / "images/train2017").glob("*.jpg")):
        txt = root / "labels/train2017" / file.with_suffix(".txt").name
        if not txt.exists():
            continue
        image = resize(cv2.imread(str(file)))
        if image.shape[0] < 128 or image.shape[1] < 64:
            continue
        labels.append(
            sum(line.startswith("0 ") for line in txt.read_text().splitlines())
        )
        hog.append(len(crowd.people(image)))
        pose.append(len(detectors.detect(image)))
    for name, values in [("HOG", hog), ("pose", pose)]:
        print(
            name,
            report(labels, values),
            "false boxes on negative images",
            sum(v for v, k in zip(values, labels) if k == 0),
        )


def records(path):
    import pyarrow.parquet as pq

    for batch in pq.ParquetFile(path).iter_batches(batch_size=24):
        yield from batch.to_pylist()


def image(row):
    return resize(cv2.imdecode(np.frombuffer(row["image"]["bytes"], np.uint8), 1))


def dense(train, test):
    from itertools import islice

    def collect(path):
        return np.array(
            [
                (r["count"], round(float(crowd.density(image(r)).sum()), 1))
                for r in islice(records(path), 20)
            ]
        )

    y, x = collect(train).T
    slope, offset = np.polyfit(x, y, 1)
    actual, raw = collect(test).T
    print(
        "slope and offset",
        slope,
        offset,
        "raw",
        report(actual, raw),
        "adjusted",
        report(actual, np.maximum(0, raw * slope + offset)),
    )


def fire(path):
    groups = {-1: [], 0: [], 1: []}
    for r in records(path):
        labels = {int(s.split()[0]) for s in r["label"].splitlines() if s.strip()}
        if len(labels) > 1:
            continue
        group = groups[next(iter(labels), -1)]
        if len(group) >= 12:
            continue
        group.append({v["label"] for v in detectors.detect(image(r), "fire")})
        if min(map(len, groups.values())) == 12:
            break
    for key, group in groups.items():
        print(
            key,
            len(group),
            {k: sum(k in pred for pred in group) for k in ("smoke", "fire")},
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--coco", type=Path)
    parser.add_argument("--dense", nargs=2, type=Path)
    parser.add_argument("--fire", type=Path)
    args = parser.parse_args()
    cv2.setNumThreads(1)
    if args.coco:
        coco(args.coco)
    if args.dense:
        dense(*args.dense)
    if args.fire:
        fire(args.fire)
