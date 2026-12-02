"""Fit and serialize the Wine teaching model, score rows, and audit held-out sets."""
import hashlib
import json
import math

import numpy as np


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True, allow_nan=False)


def digest(value):
    return hashlib.sha256(encode(value).encode("utf-8")).hexdigest()


def probabilities(model, x):
    # Use the same arithmetic at calibration and at inference, including ties.
    with np.errstate(over="raise", invalid="raise", under="ignore"):
        z = (np.asarray(x, dtype=float) - model["mean"]) / model["scale"]
        logits = np.asarray(model["coef"]) @ z + model["intercept"]
        numerators = np.exp(logits - logits.max())
    return z, numerators / numerators.sum()


def prediction(model, x):
    z, probs = probabilities(model, x)
    p_values = {}
    for label, prob in zip(model["labels"], probs):
        scores = model["calibration_scores"][label]
        p_values[label] = (1 + sum(s >= 1 - prob for s in scores)) / (1 + len(scores))
    candidates = [label for label, p in p_values.items() if p > model["alpha"]]
    distances = []
    for ref in model["reference_rows"]:
        # hypot scales internally to avoid overflow when squaring large measurements.
        distance = math.dist(z, ref["z"])
        if not math.isfinite(distance):
            raise ValueError("standardized distance exceeds numeric range")
        distances.append((distance, ref["row"], ref["label"]))
    low, high = model["min"], model["max"]
    return {
        "top_label": model["labels"][int(probs.argmax())],
        "probabilities": dict(zip(model["labels"], probs.tolist())),
        "p_values": p_values, "set": candidates, "width": len(candidates),
        "outside_train_range": [f for f, v, a, b in zip(model["features"], x, low, high) if v < a or v > b],
        "nearest_train": [{"row": i, "label": label, "distance_z": dist} for dist, i, label in sorted(distances)[:3]],
    }


def summarize(rows):
    n = len(rows)
    covered = sum(r["true_label"] in r["set"] for r in rows)
    counts = [sum(r["width"] == size for r in rows) for size in range(4)]
    return {"n": n, "covered": covered, "coverage": covered / n,
            "width_histogram_0_to_3": counts, "mean_width": sum(r["width"] for r in rows) / n,
            "top1_correct": sum(r["true_label"] == r["top_label"] for r in rows)}


def train(seed, alpha):
    import sklearn
    from sklearn.datasets import load_wine
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import train_test_split
    from sklearn.preprocessing import StandardScaler

    if not 0 < alpha < 1:
        raise ValueError("alpha must be strictly between zero and one")
    wine = load_wine()
    x, y = wine.data, wine.target
    labels = list(map(str, wine.target_names))
    ids = np.arange(len(y))
    dev, test = train_test_split(ids, test_size=0.20, random_state=seed, stratify=y)
    train_ids, cal = train_test_split(dev, test_size=0.25, random_state=seed, stratify=y[dev])
    scaler = StandardScaler().fit(x[train_ids])
    reg = LogisticRegression(C=1.0, solver="lbfgs", max_iter=1000, tol=1e-8).fit(scaler.transform(x[train_ids]), y[train_ids])
    model = {
        "format": "cultivar-desk/1", "data": "Aeberhard & Forina, UCI Wine (1992), CC BY 4.0",
        "dataset_doi": "https://doi.org/10.24432/C5PC7J",
        "dataset_sha256": digest({"x": x.tolist(), "y": y.tolist(), "features": wine.feature_names}),
        "model_type": "train-only StandardScaler and multinomial LogisticRegression",
        "params": {"solver": "lbfgs", "C": 1.0, "max_iter": 1000, "tol": 1e-8},
        "sklearn": sklearn.__version__, "numpy": np.__version__, "seed": seed, "alpha": alpha,
        "features": list(wine.feature_names), "labels": labels,
        "splits_zero_based": {"train": train_ids.tolist(), "calibration": cal.tolist(), "test": test.tolist()},
        "mean": scaler.mean_.tolist(), "scale": scaler.scale_.tolist(),
        "min": x[train_ids].min(axis=0).tolist(), "max": x[train_ids].max(axis=0).tolist(),
        "coef": reg.coef_.tolist(), "intercept": reg.intercept_.tolist(),
        "calibration_scores": {label: [] for label in labels}, "reference_rows": [],
    }
    for i in train_ids:
        z, _ = probabilities(model, x[i])
        model["reference_rows"].append({"row": int(i), "label": labels[y[i]], "z": z.tolist()})
    for i in cal:
        _, probs = probabilities(model, x[i])
        model["calibration_scores"][labels[y[i]]].append(float(1 - probs[y[i]]))
    rows = []
    for i in test:
        pred = prediction(model, x[i])
        rows.append({"row": int(i), "true_label": labels[y[i]], **pred})
    report = {"alpha": alpha, "fold_sizes": {k: len(v) for k, v in model["splits_zero_based"].items()},
              "overall": summarize(rows), "by_label": {}, "test_rows": rows}
    for label in labels:
        n = len(model["calibration_scores"][label])
        report["by_label"][label] = {
            "n_cal": n, "p_increment": 1 / (n + 1),
            **summarize([r for r in rows if r["true_label"] == label]),
        }
    return model, report
