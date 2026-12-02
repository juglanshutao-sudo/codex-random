"""Compare saved-model solutions to independent LP and constrained optimization."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.optimize import LinearConstraint, linprog, minimize

from boundary import FEATURES, MARGIN, Model, alternative, load_json, raw_input, save_json
from wine_data import data


def reference(A, b):
    if not A.shape[1]:
        return 0. if np.all(b <= 0) else None
    feasible = linprog(np.zeros(A.shape[1]), A_ub=-A, b_ub=-b,
                       bounds=(None, None), method="highs")
    if feasible.status == 2:
        return None
    if not feasible.success:
        raise RuntimeError(feasible.message)
    # Variable scaling avoids poor conditioning on long extrapolations.
    scale = max(1., float(np.linalg.norm(feasible.x)))
    opt = minimize(lambda d: .5 * (d @ d), feasible.x / scale, jac=lambda d: d,
                   constraints=LinearConstraint(A, b / scale, np.inf),
                   method="SLSQP", options=dict(ftol=1e-12, maxiter=200))
    if not opt.success:
        raise RuntimeError(opt.message)
    return float(np.linalg.norm(opt.x) * scale)


def run(state, out):
    model = Model(state)
    x, y = data()
    counts = Counter()
    max_error = 0.
    cases = []
    menus = [("all", list(range(13))), ("none", [])] + [(f, [i]) for i, f in enumerate(FEATURES)]
    for row in state["split"]["holdout_rows"]:
        raw = x[row-1]
        scores = model.scores(raw)
        source = model.predict(raw)
        counts["correct_original_rows"] += int(source == y[row-1])
        for target in [t for t in (1, 2, 3) if t != source]:
            others = [k for k in range(3) if k != target-1]
            for group, ids in menus:
                ans = alternative(model, raw, target, ids)
                A = (model.weights[target-1] - model.weights[others])[:, ids]
                b = MARGIN + scores[others] - scores[target-1]
                optimum = reference(A, b)
                reached = ans["status"] == "verified"
                if (optimum is not None) != reached:
                    raise AssertionError((row, group, target, ans["status"], optimum))
                counts[ans["status"]] += 1
                pair = ans["pair_prediction"]
                if pair is not None and pair != target:
                    counts["pair_intercepted"] += 1
                    if reached:
                        counts["interceptions_recovered"] += 1
                if reached:
                    point = raw_input(ans["candidate"])
                    frozen = [k for k in range(13) if k not in ids]
                    d = float(np.linalg.norm((point-raw)/model.scale))
                    assert np.array_equal(point[frozen], raw[frozen])
                    assert model.predict(point) == target
                    assert abs(d - ans["distance"]) < 1e-8
                    assert d + 1e-8 >= ans["pair_lower_bound"]
                    assert np.all(A @ ((point-raw)/model.scale)[ids] >= b-1e-9)
                    assert np.isclose(d, optimum, atol=2e-5, rtol=2e-5)
                    max_error = max(max_error, abs(d-optimum))
                    counts["verified_out_of_range"] += int(bool(ans["outside_training_range"]))
                cases.append(dict(row=row, observed=int(y[row-1]), source=source, target=target,
                                  allowed=group, status=ans["status"], pair_pred=pair,
                                  pair_bound=ans["pair_lower_bound"], l2=ans.get("distance"),
                                  reference_l2=optimum, final_pred=ans.get("prediction")))
    assert len(cases) == len(state["split"]["holdout_rows"])*30
    report = dict(cases=len(cases), **counts, max_reference_distance_error=max_error)
    if out:
        out.mkdir(parents=True, exist_ok=True)
        with (out / "cases.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cases[0].keys())
            w.writeheader()
            w.writerows(cases)
        save_json(out / "sweep.json", report)
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--model", type=Path, required=True)
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    print(json.dumps(run(load_json(args.model), args.out), indent=2))
