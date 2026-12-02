"""Learn rhythm classes from labeled six-interval clips using group-balanced centroids."""
import csv
import math
from collections import Counter, defaultdict
from statistics import fmean

FIELDS = ["id", "group", "split", "label", "source", "intervals_ms"]
WIDTH = 6


def features(intervals):
    if len(intervals) != WIDTH or any(not math.isfinite(v) or v <= 0 for v in intervals):
        raise ValueError("enter six finite positive inter-onset intervals in milliseconds")
    logs = [math.log(value) for value in intervals]
    mean = fmean(logs)
    return [value - mean for value in logs]


def read_data(path):
    samples = []
    identifiers = set()
    partitions = {}
    with open(path, newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != FIELDS:
            raise ValueError(f"CSV columns must be {', '.join(FIELDS)}")
        for line, row in enumerate(reader, 2):
            if any(not row.get(key) or not row[key].strip() for key in FIELDS) or None in row:
                raise ValueError(f"line {line}: missing or unexpected field")
            row = {key: row[key].strip() for key in FIELDS}
            if row["id"] in identifiers:
                raise ValueError(f"line {line}: duplicate sample id")
            identifiers.add(row["id"])
            split, label = row["split"], row["label"]
            if split not in {"train", "test"} or (split == "train" and label == "unknown"):
                raise ValueError(f"line {line}: expected train/test; unknown belongs only in test")
            group = row["group"]
            if partitions.setdefault(group, (split, label)) != (split, label):
                raise ValueError(f"line {line}: group {group} crosses splits or labels")
            try:
                row["intervals_ms"] = [float(value) for value in row["intervals_ms"].split()]
                features(row["intervals_ms"])
            except ValueError as exc:
                raise ValueError(f"line {line}: {exc}") from exc
            samples.append(row)
    return samples


def mean_vector(rows):
    return [fmean(column) for column in zip(*rows)]


def distance(left, right):
    return math.dist(left, right) / math.sqrt(WIDTH)


def fit(samples):
    grouped = defaultdict(lambda: defaultdict(list))
    for row in samples:
        if row["split"] == "train":
            grouped[row["label"]][row["group"]].append(row)
    if len(grouped) < 2:
        raise ValueError("training needs at least two labels")
    classes = {}
    for label, groups in sorted(grouped.items()):
        if len(groups) < 2:
            raise ValueError(f"{label}: need two distinct training groups for calibration")
        exemplars = []
        centers = []
        for group, rows in sorted(groups.items()):
            vectors = [features(row["intervals_ms"]) for row in rows]
            center = mean_vector(vectors)
            nearest = min(range(len(rows)), key=lambda i: distance(vectors[i], center))
            exemplar = rows[nearest]
            exemplars.append({key: exemplar[key] for key in ("id", "group", "intervals_ms")})
            centers.append(center)
        # Predict each base group from the others; no tempo sibling may calibrate itself.
        held_out = [distance(v, mean_vector(centers[:i]+centers[i+1:])) for i, v in enumerate(centers)]
        classes[label] = {"center": mean_vector(centers), "radius": max(0.12, 1.5*max(held_out)),
                          "held_group_errors": held_out, "examples": exemplars}
    return {"format": "motif/1", "min_gap": 0.035, "classes": classes}


def predict(model, intervals):
    if model["format"] != "motif/1":
        raise ValueError("unsupported model format")
    vector = features(intervals)
    ranked = sorted((distance(vector, row["center"]), label)
                    for label, row in model["classes"].items())
    best, label = ranked[0]
    second, runner = ranked[1]
    row = model["classes"][label]
    reasons = []
    if best > row["radius"]:
        reasons.append("outside_class_radius")
    if second-best < model["min_gap"]:
        reasons.append("competing_class_too_close")
    nearest = min(row["examples"], key=lambda e: distance(features(e["intervals_ms"]), vector))
    residuals = [x-y for x, y in zip(vector, row["center"])]
    return {"prediction": "unknown" if reasons else label, "candidate": label, "reasons": reasons,
            "distance": best, "class_radius": row["radius"], "runner_up": runner,
            "runner_distance": second, "gap": second-best, "min_gap": model["min_gap"],
            "nearest_training_example": nearest, "log_ratio_residuals": residuals,
            "largest_mismatch_interval": 1 + max(range(WIDTH), key=lambda i: abs(residuals[i]))}


def evaluate(samples):
    model = fit(samples)
    test = [row for row in samples if row["split"] == "test"]
    if not test:
        raise ValueError("need at least one held-out test group")
    rows = []
    counts = defaultdict(Counter)
    groups = defaultdict(list)
    for row in test:
        if row["label"] != "unknown" and row["label"] not in model["classes"]:
            raise ValueError(f"test label absent from training: {row['label']}")
        result = predict(model, row["intervals_ms"])
        label = row["label"]
        counts[label][result["prediction"]] += 1
        groups[row["group"]].append(result["prediction"] == label)
        rows.append({key: row[key] for key in ("id", "group", "label", "source")} |
                    {key: result[key] for key in ("prediction", "candidate", "distance", "reasons")})
    return {"train_groups": sorted({r["group"] for r in samples if r["split"] == "train"}),
            "test_groups": sorted(groups), "confusion_by_row": counts,
            "mean_within_group_accuracy": fmean(fmean(flags) for flags in groups.values()),
            "predictions": rows}
