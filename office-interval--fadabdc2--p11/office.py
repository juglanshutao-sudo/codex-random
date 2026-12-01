"""Offline, longitudinal office occupancy classification and audit."""
import argparse
import csv
from dataclasses import dataclass
from datetime import datetime
import hashlib
import io
import json
import math
from pathlib import Path
import shutil
import sys
import tempfile
import zipfile

import numpy as np
from scipy.special import expit
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data/occupancy.zip"
DIGEST = "4ae3f46aa98eedff564a9f6924d1635173e2fd2c816004342a9be93076d3a81a"
FEATURES = ["Temperature", "Humidity", "Light", "CO2", "HumidityRatio"]
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


@dataclass
class Reading:
    date: str
    x: list
    y: int


def corpus():
    if hashlib.sha256(DATA.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("public archive checksum mismatch")
    groups = {name: [] for name in ["fit", "gap", "cal", "test"]}
    seen = set()
    with zipfile.ZipFile(DATA) as archive:
        for name in ["datatest.txt", "datatraining.txt", "datatest2.txt"]:
            with io.TextIOWrapper(archive.open(name)) as stream:
                reader = csv.reader(stream)
                if next(reader) != ["date", *FEATURES, "Occupancy"]:
                    raise ValueError("unexpected source columns")
                for _, date, *values, y in reader:
                    if date in seen:
                        raise ValueError("duplicate source timestamp")
                    seen.add(date)
                    if name == "datatest2.txt":
                        group = "test"
                    elif date[:10] < "2015-02-08":
                        group = "fit"
                    elif date[:10] == "2015-02-08":
                        group = "gap"
                    else:
                        group = "cal"
                    groups[group].append(Reading(date, list(map(float, values)), int(y)))
    for rows in groups.values():
        rows.sort(key=lambda r: r.date)
    assert groups["fit"][-1].date < groups["cal"][0].date < groups["cal"][-1].date < groups["test"][0].date
    return groups


def apply_feedback(fit_rows, path):
    if path is None:
        return []
    by_date = {row.date: row for row in fit_rows}
    seen = set()
    applied = []
    with path.open(newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ["date", "original", "replacement"]:
            raise ValueError("feedback columns must be date,original,replacement")
        for line, patch in enumerate(reader, 2):
            if None in patch or None in patch.values():
                raise ValueError(f"wrong feedback field count at line {line}")
            date = patch["date"]
            row = by_date.get(date)
            if row is None or date in seen:
                raise ValueError(f"unknown, duplicated, or outside fit period: {date}")
            if patch["original"] != str(row.y) or patch["replacement"] != str(1-row.y):
                raise ValueError(f"feedback needs the matching original and a changed binary label: {date}")
            seen.add(date)
            row.y = int(patch["replacement"])
            applied.append(patch)
    return applied


def arrays(rows):
    return np.asarray([r.x for r in rows]), np.asarray([r.y for r in rows])


def fit_model(x, y, cx, cy, columns):
    scaler = StandardScaler().fit(x[:, columns])
    classifier = LogisticRegression(C=1, max_iter=1000, tol=1e-9).fit(scaler.transform(x[:, columns]), y)
    logits = classifier.decision_function(scaler.transform(cx[:, columns]))
    sigmoid = LogisticRegression(C=1, max_iter=1000, tol=1e-9).fit(logits[:, None], cy)
    return {"features": [FEATURES[i] for i in columns], "mean": scaler.mean_.tolist(),
            "scale": scaler.scale_.tolist(), "coef": classifier.coef_[0].tolist(),
            "intercept": classifier.intercept_[0], "slope": sigmoid.coef_[0, 0],
            "offset": sigmoid.intercept_[0]}


def infer(model, x):
    columns = [FEATURES.index(f) for f in model["features"]]
    scaled = (x[:, columns] - model["mean"]) / model["scale"]
    terms = scaled * model["coef"] * model["slope"]
    bias = model["intercept"] * model["slope"] + model["offset"]
    return expit(bias + terms.sum(axis=1)), terms, bias


def choose_light(light, y):
    # Candidate cuts at each distinct value, plus the always-vacant rule.
    values, groups = np.unique(light, return_inverse=True)
    occupied = np.bincount(groups, weights=y)
    vacant = np.bincount(groups, weights=1-y)
    fn = np.r_[0, occupied.cumsum()] / occupied.sum()
    fp = 1 - np.r_[0, vacant.cumsum()] / vacant.sum()
    thresholds = np.r_[values, np.nextafter(values[-1], np.inf)]
    return thresholds[np.argmin(fn + fp)]


def describe(y, predictions):
    tn = int(np.sum((y == 0) & (predictions == 0)))
    fp = int(np.sum((y == 0) & (predictions == 1)))
    fn = int(np.sum((y == 1) & (predictions == 0)))
    tp = int(np.sum((y == 1) & (predictions == 1)))
    fpr = fp/(fp+tn) if fp+tn else None
    fnr = fn/(fn+tp) if fn+tp else None
    balanced = 1-(fpr+fnr)/2 if fpr is not None and fnr is not None else None
    return {"tn": tn, "fp": fp, "fn": fn, "tp": tp, "fpr": fpr, "fnr": fnr,
            "balanced_accuracy": balanced, "n": len(y)}


def confidence_bins(y, p):
    bins = []
    for i in range(10):
        mask = np.minimum((p*10).astype(int), 9) == i
        bins.append({"bin_lower": i/10, "n": int(mask.sum()),
                     "mean_p": float(p[mask].mean()) if mask.any() else None,
                     "observed": float(y[mask].mean()) if mask.any() else None})
    return bins


def episodes(rows, y, predicted, p):
    records = []
    previous = None
    for row, truth, decision, probability in zip(rows, y, predicted, p):
        if truth == decision:
            previous = None
            continue
        label = "false_occupied" if decision else "missed_occupancy"
        timestamp = datetime.strptime(row.date, DATE_FORMAT)
        if previous is None or records[-1]["type"] != label or (timestamp-previous).total_seconds() > 90:
            records.append({"start": row.date, "end": row.date, "type": label, "observations": 0,
                            "peak_wrong_confidence": 0.0})
        record = records[-1]
        record["end"] = row.date
        record["observations"] += 1
        confidence = probability if decision else 1-probability
        record["peak_wrong_confidence"] = max(record["peak_wrong_confidence"], confidence)
        previous = timestamp
    return records


def save_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def write_table(path, fields, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def experiment(dest, feedback):
    groups = corpus()
    applied = apply_feedback(groups["fit"], feedback)
    x, y = arrays(groups["fit"])
    cx, cy = arrays(groups["cal"])
    tx, ty = arrays(groups["test"])
    model = fit_model(x, y, cx, cy, list(range(len(FEATURES))))
    model.update({"format": "office-interval-v1", "data_sha256": DIGEST, "feedback": applied})
    lux_model = fit_model(x, y, cx, cy, [2])
    threshold = choose_light(x[:, 2], y)
    p = infer(model, tx)[0]
    lp = infer(lux_model, tx)[0]
    predictions = p >= 0.5
    runs = episodes(groups["test"], ty, predictions, p)
    summary = {"source_sha256": DIGEST, "periods": {
        name: {"n": len(rows), "first": rows[0].date, "last": rows[-1].date}
        for name, rows in groups.items()}, "applied_feedback": len(applied),
        "light_threshold_lux": threshold, "all_sensors": describe(ty, predictions),
        "light_rule": describe(ty, tx[:, 2] >= threshold), "light_logistic": describe(ty, lp >= 0.5),
        "all_brier": float(np.mean((ty-p)**2)), "light_logistic_brier": float(np.mean((ty-lp)**2)),
        "calibration_bins": confidence_bins(ty, p), "episode_count": len(runs)}
    save_json(dest/"model.json", model)
    save_json(dest/"report.json", summary)
    fields = ["start", "end", "type", "observations", "peak_wrong_confidence"]
    write_table(dest/"episodes.csv", fields, runs)
    dates = np.asarray([row.date[:10] for row in groups["test"]])
    daily = [dict(date=d, **describe(ty[dates == d], predictions[dates == d])) for d in np.unique(dates)]
    write_table(dest/"daily.csv", list(daily[0]), daily)
    return summary


def load_readings(path):
    with path.open(newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ["date", *FEATURES]:
            raise ValueError(f"prediction CSV requires columns {','.join(['date', *FEATURES])}")
        for line, row in enumerate(reader, 2):
            if None in row or None in row.values():
                raise ValueError(f"wrong field count at line {line}")
            datetime.strptime(row["date"], DATE_FORMAT)
            x = np.array([float(row[f]) for f in FEATURES])
            if not np.isfinite(x).all():
                raise ValueError(f"nonfinite sensor value at line {line}")
            yield row["date"], x


def predict(path, model_path):
    model = json.loads(model_path.read_text())
    if not isinstance(model, dict) or model.get("format") != "office-interval-v1":
        raise ValueError("unrecognized model format")
    features = model.get("features")
    if not isinstance(features, list) or not features or any(f not in FEATURES for f in features):
        raise ValueError("model must declare a nonempty list of recognized features")
    if len(set(features)) != len(features):
        raise ValueError("model contains duplicate features")

    def finite_number(value):
        return type(value) in (int, float) and abs(value) <= sys.float_info.max

    for name in ("mean", "scale", "coef"):
        vector = model.get(name)
        if not isinstance(vector, list) or len(vector) != len(features) or not all(map(finite_number, vector)):
            raise ValueError(f"model {name} must contain one finite number per declared feature")
    if any(scale <= 0 for scale in model["scale"]):
        raise ValueError("model scales must be positive")
    for name in ("intercept", "slope", "offset"):
        if not finite_number(model.get(name)):
            raise ValueError(f"model {name} must be a finite number")
    for date, x in load_readings(path):
        p, terms, bias = infer(model, x[None, :])
        probability = float(p[0])
        print(json.dumps({"date": date, "occupied": int(probability >= 0.5), "p_occupied": probability,
                          "base_log_odds": bias, "log_odds_contributions": dict(zip(model["features"], terms[0]))},
                         allow_nan=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    train = commands.add_parser("run", help="fit, calibrate and evaluate the archived time blocks")
    train.add_argument("--out", type=Path, required=True, help="new output directory")
    train.add_argument("--feedback", type=Path, help="verified fit-label patch CSV")
    score = commands.add_parser("predict", help="one JSON prediction per CSV sensor row")
    score.add_argument("--model", type=Path, required=True)
    score.add_argument("readings", type=Path)
    args = parser.parse_args()
    if args.command == "predict":
        predict(args.readings, args.model)
        return
    out = args.out
    if out.exists():
        raise ValueError(f"choose a new output directory: {out}")
    out.parent.mkdir(parents=True, exist_ok=True)
    temp = Path(tempfile.mkdtemp(dir=out.parent))
    try:
        summary = experiment(temp, args.feedback)
        temp.rename(out)
    finally:
        if temp.exists():
            shutil.rmtree(temp)
    print(json.dumps({k: summary[k] for k in ("all_sensors", "light_rule", "all_brier", "episode_count")}, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError) as exc:
        sys.exit(f"office: {exc}")
