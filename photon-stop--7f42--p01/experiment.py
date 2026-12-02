"""Run the locked factorial experiment and write all candidate and trial values."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path

import numpy as np

from model import STEPS, Operator, relative_error, richardson_lucy, validation_curve
from scenes import FACTORS, FAMILIES, LIGHT, SHAPE, SIGMA, contrast, make_trial

FIELDS = ("partition", "family", "exposure", "sample", "kernel_factor", "iteration",
          "sensor_nll", "object_nmse", "line_contrast")


def measure(part, family, light, n, pad, archives):
    arrays = zip(*(make_trial(part, family, light, i, pad=pad) for i in range(n)))
    truth, counts, fit, valid, core, flank = map(np.stack, arrays)
    prefix = f"{part}_{family}_{light:g}"
    archives[prefix + "_counts"] = counts.astype(np.int32)
    archives[prefix + "_fit"] = fit.astype(np.int32)
    full_input, train_input, val_input = counts, fit, valid
    sensor_crop = (slice(None), slice(None))
    target_crop = sensor_crop
    if pad:
        pad_width = ((0, 0), (pad, pad), (pad, pad))
        full_input, train_input, val_input = (np.pad(x, pad_width, mode="reflect")
                                               for x in (counts, fit, valid))
        sensor_crop = (slice(pad, -pad), slice(pad, -pad))
        target_crop = (slice(6, -6), slice(6, -6))
    center = (Ellipsis, *target_crop)
    truth_center = truth[center]
    raw_errors = relative_error(counts[center]/light, truth_center)
    for factor in FACTORS:
        op = Operator.gaussian(full_input.shape[-2:], SIGMA * factor)
        nll = validation_curve(train_input, val_input, op, sensor_crop)
        errors, contrasts = [], []
        for _, estimate, _ in richardson_lucy(full_input, op):
            image = estimate[(Ellipsis, *sensor_crop)][center] / light
            errors.append(relative_error(image, truth_center))
            if family == "line":
                contrasts.append(contrast(image, core[center], flank[center]))
        errors = np.stack(errors, axis=-1)
        line = np.stack(contrasts, axis=-1) if contrasts else None
        truth_line = contrast(truth_center, core[center], flank[center]) if contrasts else None
        for i in range(n):
            base = dict(partition=part, family=family, exposure=light, sample=i, kernel_factor=factor)
            curves = [dict(**base, iteration=k, sensor_nll=nll[i, j], object_nmse=errors[i, j],
                           line_contrast=line[i, j] if line is not None else "")
                      for j, k in enumerate(STEPS)]
            stats = dict(**base, raw_nmse=raw_errors[i], total=int(counts[i].sum()),
                         fit=int(fit[i].sum()), valid=int(valid[i].sum()),
                         truth_contrast=truth_line[i] if truth_line is not None else "")
            yield stats, curves


def write_csv(path, rows):
    with path.open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def intervals(rows):
    grouped = {(family, light): [r for r in rows if r["family"] == family and r["exposure"] == light]
               for family in FAMILIES for light in LIGHT}
    by_group = []
    for records in grouped.values():
        by_group.append([[r["selected_nmse"], r["tuned_nmse"]] for r in records])
    scores = np.array(by_group)  # stratum × independent scene × paired methods
    rng = np.random.default_rng(862431)
    n_groups, n_per, _ = scores.shape
    sample = rng.integers(0, n_per, (2000, n_groups, n_per))
    bootstrap = scores[np.arange(n_groups)[None, :, None], sample].mean(axis=(1, 2))
    lo, hi = np.percentile(100*(bootstrap[:, 0]/bootstrap[:, 1]-1), [2.5, 97.5])
    means = scores.mean(axis=(0, 1))
    return float(100*(means[0]/means[1]-1)), [float(lo), float(hi)]


def summarize(rows, factor):
    change, interval = intervals(rows)
    limit = -5. if factor == 1. else 10.
    label = "supported" if interval[1] <= limit else ("refuted" if interval[0] > limit else "inconclusive")
    means = {key: float(np.mean([r[key] for r in rows]))
             for key in ("raw_nmse", "fixed10_nmse", "tuned_nmse", "selected_nmse", "oracle_nmse",
                         "oracle_gap")}
    return dict(factor=factor, n=len(rows), relative_change_percent=change, ci95=interval,
                criterion_percent=limit, decision=label, means=means)


def run(out, pad, ndev, ntest):
    out.mkdir(parents=True, exist_ok=True)
    selected_fixed, records, archives = {}, [], {}
    with (out/"curves.csv.gz").open("wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0, filename="") as bundle:
        with io.TextIOWrapper(bundle, encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=FIELDS)
            writer.writeheader()
            for part, n in (("development", ndev), ("holdout", ntest)):
                for light in LIGHT:
                    development = []
                    for family in FAMILIES:
                        for stats, curves in measure(part, family, light, n, pad, archives):
                            writer.writerows(curves)
                            errors = np.array([r["object_nmse"] for r in curves])
                            if part == "development":
                                development.append(errors)
                                continue
                            ci = int(np.argmin([r["sensor_nll"] for r in curves]))
                            oi = int(np.argmin(errors))
                            ti = selected_fixed[light]
                            for label, idx in (("selected", ci), ("oracle", oi), ("tuned", ti),
                                               ("fixed10", STEPS.index(10))):
                                stats[f"{label}_step"] = STEPS[idx]
                                stats[f"{label}_nmse"] = errors[idx]
                                stats[f"{label}_contrast"] = curves[idx]["line_contrast"]
                            stats["oracle_gap"] = errors[ci] - errors[oi]
                            records.append(stats)
                    if part == "development":
                        selected_fixed[light] = int(np.argmin(np.mean(development, axis=0)))
    np.savez_compressed(out/"acquisitions.npz", **archives)
    write_csv(out/"trials.csv", records)
    groups = []
    for family in FAMILIES:
        for light in LIGHT:
            for factor in FACTORS:
                subgroup = [r for r in records if (r["family"], r["exposure"], r["kernel_factor"]) ==
                            (family, light, factor)]
                groups.append(dict(family=family, exposure=light, factor=factor, n=len(subgroup),
                                   **{key: float(np.mean([r[key] for r in subgroup]))
                                      for key in ("selected_nmse","oracle_nmse","oracle_gap","tuned_nmse",
                                                  "fixed10_nmse","raw_nmse")},
                                   selected_median_step=float(np.median([r["selected_step"] for r in subgroup])),
                                   line_contrast=np.mean([r["selected_contrast"] for r in subgroup])
                                   if family == "line" else "",
                                   truth_contrast=np.mean([r["truth_contrast"] for r in subgroup])
                                   if family == "line" else ""))
    write_csv(out/"groups.csv", groups)
    summary = dict(mode="reflected-12-crop6" if pad else "periodic", shape=list(SHAPE),
                   ndev_per_family_light=ndev, ntest_per_family_light=ntest,
                   iterations=list(STEPS), tuned_by_exposure={k: STEPS[v] for k, v in selected_fixed.items()},
                   factors=[summarize([r for r in records if r["kernel_factor"] == f], f) for f in FACTORS])
    (out/"summary.json").write_text(json.dumps(summary, indent=2)+"\n", encoding="utf8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--boundary", choices=("periodic", "reflect"), default="periodic")
    parser.add_argument("--quick", action="store_true", help="2 development + 3 holdout images per stratum; smoke test only")
    a = parser.parse_args()
    run(a.out, 12 if a.boundary == "reflect" else 0, 2 if a.quick else 12, 3 if a.quick else 32)
