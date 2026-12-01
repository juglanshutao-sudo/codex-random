"""Post-hoc, out-of-family conditional increment and order-range diagnostics."""
from contextlib import contextmanager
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

from experiment import PENALTIES, SPECS, bootstrap, fit, predict
from pitch import (ATTENUATIONS, FAMILIES, FREQUENCIES, HOP, RATE, SNRS, WINDOW,
                   _contrast, analyze, cents_and_events, synth)

MIXED_ORDERS = (1, 2, 6, 7)
ODD_ORDERS = (1, 3, 5, 7)


@contextmanager
def new_directory(path):
    if path.exists():
        raise ValueError(f"output already exists: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        stage = Path(tmp)/"study"
        stage.mkdir()
        yield stage
        os.rename(stage, path)


@contextmanager
def compressed_csv(path):
    with path.open("wb") as raw, gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as gz:
        with io.TextIOWrapper(gz) as fh:
            yield csv.writer(fh, lineterminator="\n")


def equal_support(fhat):
    return 2*fhat*(max(ODD_ORDERS)+0.33) < RATE/2


def extended_design():
    metadata, design, labels, supported = [], [], [], []
    for factors in itertools.product(FAMILIES, FREQUENCIES, SNRS, ATTENUATIONS, range(8)):
        wave = synth(*factors)
        _, fhat, features, _ = analyze(wave)
        frames = np.lib.stride_tricks.sliding_window_view(wave, WINDOW)[::HOP]
        frames = frames - frames.mean(axis=1, keepdims=True)
        power = np.abs(np.fft.rfft(frames*np.hanning(WINDOW), n=2048))**2
        mixed = [_contrast(power, fhat, fhat*factor, np.array(MIXED_ORDERS)) for factor in (0.5,2)]
        design.append(np.column_stack([features, *mixed]))
        labels.append(cents_and_events(fhat, factors[1])[1])
        supported.append(equal_support(fhat))
        metadata.append(factors)
    return metadata, np.array(design), np.array(labels, dtype=float), np.array(supported)


def clip_means(values, mask):
    counts = mask.sum(axis=1)
    return np.divide(np.where(mask, values, 0).sum(axis=1), counts,
                     where=counts>0, out=np.full(len(values), np.nan))


def tune(X, y, train, dev, cols):
    trials = {}
    for reg in PENALTIES:
        model = fit(X[train], y[train], cols, reg)
        errors = np.zeros(y.shape)
        errors[dev] = (predict(model, X[dev])-y[dev])**2
        trials[reg] = float(np.nanmean(clip_means(errors,dev)))
    reg = min(trials, key=trials.get)
    return fit(X[train | dev], y[train | dev], cols, reg), trials


def run(out):
    meta, X, y, support = extended_design()
    family = np.array([m[0] for m in meta])
    repeat = np.array([m[4] for m in meta])
    full = np.ones_like(support)
    plans = {"ordinary": (SPECS["all"], full), "joint": (tuple(range(8)), full),
             "matched_mixed": ((0,1,2,3,8,9), support), "matched_odd": (SPECS["odd"], support)}
    probabilities, choice = {}, {}
    for name, (cols, eligible) in plans.items():
        probs = np.full(y.shape, np.nan)
        choice[name] = {}
        for held in FAMILIES:
            train_families = family != held
            train = eligible & (train_families & (repeat < 6))[:, None]
            dev = eligible & (train_families & (repeat >= 6))[:, None]
            test = eligible & (~train_families)[:, None]
            model, scores = tune(X, y, train, dev, cols)
            probs[test] = predict(model, X[test])
            choice[name][held] = {"regularization": model["penalty"], "dev_brier": scores}
        probabilities[name] = probs
    result = {}
    for label, a, b, mask in (("joint_increment","ordinary","joint",full),
                              ("matched_orders","matched_mixed","matched_odd",support)):
        left = clip_means((probabilities[a]-y)**2, mask)
        right = clip_means((probabilities[b]-y)**2, mask)
        present = mask.any(axis=1)
        delta = (left-right)[present]
        result[label] = {"reference": a, "challenger": b, "clips": int(present.sum()),
                         "excluded_clips": int((~present).sum()), "frames": int(mask.sum()),
                         "events": int(y[mask].sum()), "reference_brier": float(left[present].mean()),
                         "challenger_brier": float(right[present].mean()), "improvement": float(delta.mean()),
                         "bootstrap_95": bootstrap(delta, family[present]),
                         "clipped_frames": int((~mask).sum())}
    with compressed_csv(out/"diagnostic-frames.csv.gz") as w:
        w.writerow(["clip_id","family","end_ms","event","support_1_to_7",*("p_"+n for n in plans)])
        for i, group in enumerate(meta):
            for j in range(y.shape[1]):
                vals = [p[i,j] for p in probabilities.values()]
                w.writerow([i,group[0],64+10*j,int(y[i,j]),int(support[i,j]),
                            *(f"{v:.9g}" if np.isfinite(v) else "" for v in vals)])
    (out/"diagnostics.json").write_text(json.dumps({"comparisons":result,"folds":choice},indent=2)+"\n")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        with new_directory(args.out) as target:
            print(json.dumps(run(target)))
    except ValueError as err:
        parser.error(str(err))
