"""Learn rhythm classes from labeled six-interval clips using group-balanced centroids."""
import csv
import math
from collections import Counter, defaultdict
from statistics import fmean

from phase import fitted_center, align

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


def distance(left, right):
    return math.dist(left, right) / math.sqrt(WIDTH)


def fit(samples, phase="cyclic"):
    if phase not in ("cyclic", "anchored"):
        raise ValueError("phase must be cyclic or anchored")
    cyclic = phase == "cyclic"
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
            center = fitted_center(vectors, cyclic)
            exemplars.extend({key: r[key] for key in ("id", "group", "intervals_ms")} for r in rows)
            centers.append(center)
        # Predict each base group from the others; no tempo sibling may calibrate itself.
        held_out = []
        for i, observed in enumerate(centers):
            reference = fitted_center(centers[:i]+centers[i+1:], cyclic)
            aligned, _ = align(reference, observed, cyclic)
            held_out.append(distance(observed, aligned))
        classes[label] = {"center": fitted_center(centers, cyclic), "radius": max(0.12, 1.5*max(held_out)),
                          "held_group_errors": held_out, "examples": exemplars}
    return {"format": "motif/2", "phase": phase, "example_scope": "all_training_rows", "min_gap": 0.035, "classes": classes}


def validate_model(model):
    """Validate on file load, including fields that could silently alter rejection."""
    def number(value):
        return type(value) in (int, float) and math.isfinite(value)

    def vector(value, size=None):
        return isinstance(value, list) and (size is None or len(value) == size) and all(number(v) for v in value)

    if not isinstance(model, dict) or model.get("format") not in ("motif/1", "motif/2"):
        raise ValueError("model: unsupported format")
    if model["format"] == "motif/2" and model.get("phase") not in ("anchored", "cyclic"):
        raise ValueError("model: phase must be anchored or cyclic")
    if not number(model.get("min_gap")) or model["min_gap"] < 0:
        raise ValueError("model: min_gap must be finite and nonnegative")
    classes = model.get("classes")
    if not isinstance(classes, dict) or len(classes) < 2:
        raise ValueError("model: expected two or more classes")
    seen = set()
    ownership = {}
    for label, row in classes.items():
        if not isinstance(label, str) or not label.strip() or label == "unknown" or not isinstance(row, dict):
            raise ValueError("model: invalid class name or record")
        if not vector(row.get("center"), WIDTH):
            raise ValueError(f"model: {label} center needs six finite coordinates")
        if not number(row.get("radius")) or row["radius"] < 0:
            raise ValueError(f"model: {label} radius must be finite and nonnegative")
        errors = row.get("held_group_errors")
        if not vector(errors) or any(v < 0 for v in errors):
            raise ValueError(f"model: invalid held_group_errors for {label}")
        examples = row.get("examples")
        if not isinstance(examples, list) or not examples:
            raise ValueError(f"model: {label} has no stored examples")
        groups = set()
        for item in examples:
            if not isinstance(item, dict) or not all(isinstance(item.get(k), str) and item[k].strip()
                                                     for k in ("id", "group")):
                raise ValueError(f"model: invalid example id or group in {label}")
            identifier, group = item["id"], item["group"]
            if identifier in seen or ownership.setdefault(group, label) != label:
                raise ValueError("model: duplicate id or group in different classes")
            seen.add(identifier)
            groups.add(group)
            values = item.get("intervals_ms")
            if not vector(values, WIDTH) or min(values) <= 0:
                raise ValueError(f"model: {identifier} needs six finite positive intervals")
        if len(groups) < 2 or len(errors) != len(groups):
            raise ValueError(f"model: {label} calibration must cover every training group")


def predict(model, intervals):
    cyclic = model["format"] == "motif/2" and model["phase"] == "cyclic"
    vector = features(intervals)
    ranked = []
    for label, row in model["classes"].items():
        aligned, shift = align(row["center"], vector, cyclic)
        ranked.append((distance(vector, aligned), label, aligned, shift))
    ranked.sort()
    best, label, aligned, shift = ranked[0]
    second, runner = ranked[1][:2]
    row = model["classes"][label]
    reasons = []
    if best > row["radius"]:
        reasons.append("outside_class_radius")
    if second-best < model["min_gap"]:
        reasons.append("competing_class_too_close")
    neighbors = []
    for example in row["examples"]:
        aligned_example, offset = align(features(example["intervals_ms"]), vector, cyclic)
        neighbors.append((distance(aligned_example, vector), example["id"], offset, example))
    nearest_distance, _, nearest_shift, nearest = min(neighbors)
    residuals = [x-y for x, y in zip(vector, aligned)]
    return {"prediction": "unknown" if reasons else label, "candidate": label, "reasons": reasons,
            "distance": best, "class_radius": row["radius"], "runner_up": runner,
            "runner_distance": second, "gap": second-best, "min_gap": model["min_gap"],
            "nearest_training_example": nearest, "nearest_example_distance": nearest_distance,
            "phase": "cyclic" if cyclic else "anchored", "center_left_shift": shift,
            "nearest_example_left_shift": nearest_shift,
            "example_scope": model.get("example_scope", "stored_group_representatives"),
            "log_ratio_residuals": residuals,
            "largest_mismatch_interval": 1 + max(range(WIDTH), key=lambda i: abs(residuals[i]))}


def evaluate(samples, phase="cyclic"):
    model = fit(samples, phase)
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
