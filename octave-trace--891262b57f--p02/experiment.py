"""Rebuild the frozen tracker calibration experiment, retaining all held-out rows."""
from __future__ import annotations

import argparse
import csv
import gzip
import io
import itertools
import json
import os
from pathlib import Path
import tempfile
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit
from pitch import (FAMILIES, FREQUENCIES, SNRS, ATTENUATIONS, NFRAMES, FEATURES,
                   synth, analyze, cents_and_events)

PENALTIES = (0.0001, 0.001, 0.01, 0.1)
SPECS = {"prevalence": (), "acf": (0, 1, 2), "yin": (0, 1, 2, 3),
         "all": (0, 1, 2, 3, 4, 5), "odd": (0, 1, 2, 3, 6, 7),
         "shuffled": (0, 1, 2, 3, 6, 7)}
COMPARATORS = ("prevalence", "acf", "yin", "all")


def fit(X, y, cols, penalty):
    avg = np.clip(y.mean(), 1e-8, 1-1e-8)
    start = np.log(avg/(1-avg))
    z = X[:, cols]
    mu = z.mean(0)
    scale = np.maximum(z.std(0), 1e-9)
    z = (z-mu)/scale
    weights = np.r_[start, np.zeros(len(cols))]
    if cols and y.min() != y.max():
        def objective(w):
            logits = w[0] + z @ w[1:]
            error = expit(logits) - y
            loss = np.mean(np.logaddexp(0, logits) - y*logits)
            return (loss + penalty*np.dot(w[1:], w[1:])/2,
                    np.r_[error.mean(), (error @ z)/len(y) + penalty*w[1:]])
        result = minimize(objective, weights, jac=True, method="L-BFGS-B",
                          options={"maxiter": 400, "ftol": 1e-12, "gtol": 1e-8})
        if not result.success:
            raise RuntimeError(result.message)
        weights = result.x
    return {"cols": list(cols), "mean": mu.tolist(), "scale": scale.tolist(),
            "weights": weights.tolist(), "penalty": penalty}


def predict(model, X):
    cols = model["cols"]
    X = (X[:, cols] - np.array(model["mean"]))/np.array(model["scale"])
    return expit(model["weights"][0] + X @ model["weights"][1:])


def make_data():
    meta, fhat, X, cents, y = [], [], [], [], []
    for family, f0, snr, odd, seed in itertools.product(
            FAMILIES, FREQUENCIES, SNRS, ATTENUATIONS, range(8)):
        _, f, features, valid = analyze(synth(family, f0, snr, odd, seed))
        if not valid.all():
            raise RuntimeError("unexpected silent synthetic frame")
        c, event = cents_and_events(f, f0)
        meta.append((family, f0, snr, odd, seed))
        fhat.append(f)
        X.append(features)
        cents.append(c)
        y.append(event)
    return meta, np.array(fhat), np.array(X), np.array(cents), np.array(y, dtype=float)


def permute_pairs(X, seed):
    order = np.random.default_rng(seed).permutation(len(X))
    scrambled = X.copy()
    scrambled[:, :, -2:] = X[order, :, -2:]
    return scrambled


def score_family(X, y, train, dev, test, fold):
    predictions, scores, selected, final_models = {}, {}, {}, {}
    for name, cols in SPECS.items():
        parts = [X[mask] for mask in (train, dev, test)]
        if name == "shuffled":
            parts = [permute_pairs(part, 8827 + fold*10+i) for i, part in enumerate(parts)]
        xt, xd, xv = [part.reshape(-1, X.shape[-1]) for part in parts]
        yt, yd = y[train].ravel(), y[dev].ravel()
        trials = {}
        for penalty in PENALTIES if cols else (0.0,):
            m = fit(xt, yt, cols, penalty)
            trials[penalty] = float(np.mean((predict(m, xd)-yd)**2))
        best = min(trials, key=trials.get)
        m = fit(np.vstack([xt, xd]), np.r_[yt, yd], cols, best)
        final_models[name] = m
        scores[name] = trials
        selected[name] = trials[best]
        predictions[name] = predict(m, xv).reshape(-1, NFRAMES)
    winner = min(COMPARATORS, key=selected.get)
    predictions["selected"] = predictions[winner]
    return predictions, {"selected_comparator": winner, "dev_brier": scores,
                         "selected_penalty": {k: v["penalty"] for k, v in final_models.items()}}, final_models


def bootstrap(delta, families):
    rng = np.random.default_rng(12345)
    total = np.zeros(2000)
    for family in FAMILIES:
        subset = delta[families == family]
        total += rng.choice(subset, (len(total), len(subset)), replace=True).sum(axis=1)
    return np.quantile(total/len(delta), [0.025, 0.975]).tolist()


def run(out):
    meta, fhat, X, cents, y = make_data()
    family = np.array([m[0] for m in meta])
    seed = np.array([m[4] for m in meta])
    ps = {n: np.full(y.shape, np.nan) for n in (*SPECS, "selected")}
    folds = {}
    for i, held in enumerate(FAMILIES):
        test = family == held
        p, folds[held], _ = score_family(X, y, ~test & (seed<6), ~test & (seed>=6), test, i)
        for name in p:
            ps[name][test] = p[name]
    if any(not np.isfinite(p).all() for p in ps.values()):
        raise RuntimeError("incomplete out-of-family coverage")
    loss = {name: ((p-y)**2).mean(1) for name, p in ps.items()}
    delta = loss["selected"] - loss["odd"]
    ci = bootstrap(delta, family)
    conclusion = "supported" if ci[0] >= 0.010 else ("refuted" if ci[1] < 0.010 else "inconclusive")
    summary = {"protocol": 1, "clips": len(meta), "frames": int(y.size), "events": int(y.sum()),
               "octave_up": int((y.astype(bool) & (cents>0)).sum()),
               "octave_down": int((y.astype(bool) & (cents<0)).sum()),
               "brier": {n: float(v.mean()) for n, v in loss.items()},
               "improvement": float(delta.mean()), "bootstrap_95": ci, "decision": conclusion, "folds": folds}
    with (out/"summary.json").open("w") as fh:
        json.dump(summary, fh, indent=2, ensure_ascii=False, allow_nan=False)
        fh.write("\n")
    with (out/"strata.csv").open("w") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["factor", "level", "clips", "frames", "events", "brier_selected", "brier_odd", "improvement"])
        for idx, axis in enumerate(("family", "f0", "snr_db", "odd_db")):
            levels = np.array([m[idx] for m in meta])
            for val in np.unique(levels):
                mask = levels == val
                w.writerow([axis, val, mask.sum(), y[mask].size, int(y[mask].sum()),
                            loss["selected"][mask].mean(), loss["odd"][mask].mean(), delta[mask].mean()])
    with (out/"reliability.csv").open("w") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["model", "bin_lo", "bin_hi", "frames", "mean_prob", "event_rate"])
        for n in ("selected", "odd"):
            for idx in range(10):
                band = np.minimum((ps[n]*10).astype(int), 9) == idx
                w.writerow([n, idx/10, (idx+1)/10, band.sum(),
                            ps[n][band].mean() if band.any() else "",
                            y[band].mean() if band.any() else ""])
    # Deterministic gzip header and numeric formatting make rebuilds comparable.
    with (out/"frames.csv.gz").open("wb") as raw, gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as gz, io.TextIOWrapper(gz) as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["clip_id", "family", "f0", "snr_db", "odd_db", "repeat", "end_ms", "estimate_hz",
                    "cents", "event", *FEATURES, *("p_"+n for n in ps)])
        for i, factors in enumerate(meta):
            for j in range(NFRAMES):
                vals = [*X[i, j], *(p[i, j] for p in ps.values())]
                w.writerow([i, *factors, 64 + j*10, f"{fhat[i,j]:.8f}", f"{cents[i,j]:.8f}",
                            int(y[i,j]), *(f"{v:.9g}" for v in vals)])
    # Deployment model sees all families; never used to calculate test scores.
    flat = X.reshape(-1, X.shape[-1])
    tr = np.repeat(seed<6, NFRAMES)
    trials = {}
    for reg in PENALTIES:
        model = fit(flat[tr], y.ravel()[tr], SPECS["odd"], reg)
        trials[reg] = np.mean((predict(model, flat[~tr])-y.ravel()[~tr])**2)
    model = fit(flat, y.ravel(), SPECS["odd"], min(trials, key=trials.get))
    model.update({"schema": 1, "features": list(FEATURES), "tracker": "nccf-1024-160-v1"})
    (out/"model.json").write_text(json.dumps(model, indent=2)+"\n")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new output directory")
    args = parser.parse_args()
    if args.out.exists():
        parser.error("output already exists; choose a new directory")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as tmp:
        stage = Path(tmp)/"results"
        stage.mkdir()
        summary = run(stage)
        os.rename(stage, args.out)
    print(json.dumps({k: summary[k] for k in ("clips", "frames", "events", "improvement", "bootstrap_95", "decision")}))


if __name__ == "__main__":
    main()
