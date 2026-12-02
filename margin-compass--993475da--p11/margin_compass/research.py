"""Train exclusively on development layouts; evaluate a frozen model separately."""
import json
from pathlib import Path
import numpy as np

from .corpus import SPLITS, corpus
from .estimate import FEATURE_VERSION, NAMES, digest, load_model


def dump(path, obj):
    Path(path).write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n")


def train(output, root):
    from sklearn import __version__
    from sklearn.linear_model import Ridge
    rows = list(corpus("train", root))
    usable = [row for row in rows if row["features"] is not None]
    fit = Ridge(alpha=0.001).fit([row["features"] for row in usable],
                                [row["truth_deg"] for row in usable])
    fonts, layouts, start, count = SPLITS["train"]
    model = {"schema": 1, "feature_version": FEATURE_VERSION, "feature_names": NAMES,
             "algorithm": "sklearn.linear_model.Ridge", "alpha": fit.alpha,
             "sklearn_version": __version__, "coefficients": fit.coef_.tolist(),
             "intercept": float(fit.intercept_), "fonts": list(fonts), "layouts": list(layouts),
             "seed_range": [start, start + count - 1], "training_rows": len(usable)}
    dump(output, model)
    return model


def metrics(errors):
    a = np.abs(errors)
    return {"count": len(a), "mae_deg": round(float(a.mean()), 4),
            "p95_abs_deg": round(float(np.percentile(a, 95)), 4),
            "max_abs_deg": round(float(a.max()), 4)} if len(a) else {"count": 0}


def evaluate(output, model_path, root):
    model = load_model(model_path)
    fonts, layouts, start, count = SPLITS["holdout"]
    if (set(fonts) & set(model["fonts"]) or set(layouts) & set(model["layouts"])
            or not (model["seed_range"][1] < start or model["seed_range"][0] >= start + count)):
        raise ValueError("Evaluation groups overlap the training corpus")
    records = []
    for row in corpus("holdout", root):
        vector = row.pop("features")
        estimate = None if vector is None else float(np.dot(vector, model["coefficients"]) + model["intercept"])
        reasons = list(row["reasons"])
        if estimate is not None and abs(estimate) > 6 and "range_limit" not in reasons:
            reasons.append("range_limit")
        row.update(reasons=reasons, learned_deg=None if estimate is None else round(estimate, 4),
                   coarse_deg=None if vector is None else vector[0],
                   centroid_deg=None if vector is None else float(vector[1]),
                   parabola_deg=None if vector is None else float(vector[2]))
        records.append(row)
    def err(key, rows):
        return metrics([r[key] - r["truth_deg"] for r in rows if r[key] is not None])
    accepted = [r for r in records if not r["reasons"]]
    result = {"schema": 1, "model_sha256": digest(model_path), "test_fonts": list(fonts),
              "test_layouts": list(layouts), "seed_range": [start, start + count - 1],
              "total": len(records), "suggested": len(accepted),
              "zero_correction": metrics([r["truth_deg"] for r in records]),
              "unfitted_centroid": err("centroid_deg", records),
              "unfitted_parabola": err("parabola_deg", records),
              "v0_coarse": err("coarse_deg", records), "v1_learned_all_estimable": err("learned_deg", records),
              "v1_suggested": err("learned_deg", accepted),
              "by_layout": {k: err("learned_deg", [r for r in records if r["layout"] == k]) for k in layouts},
              "rows": records}
    dump(output, result)
    return {k: v for k, v in result.items() if k != "rows"}
