"""Secondary split-sensitivity study on the same fixed, held-out photon maps."""
import argparse
import csv
import gzip
import json
from pathlib import Path

import numpy as np

from experiment import intervals, write_csv
from model import Operator, STEPS, split_counts, validation_curve
from scenes import FACTORS, FAMILIES, LIGHT, SHAPE, SIGMA


def run(source, out, splits):
    if splits < 2:
        raise ValueError("at least two splits are needed")
    if json.loads((source / "summary.json").read_text())["mode"] != "periodic":
        raise ValueError("split stability requires a periodic-boundary primary experiment")
    with gzip.open(source/"curves.csv.gz", "rt", encoding="utf8") as f:
        original = {}
        for r in csv.DictReader(f):
            if r["partition"] == "holdout":
                key = (r["family"], float(r["exposure"]), int(r["sample"]), float(r["kernel_factor"]))
                original.setdefault(key, []).append((float(r["sensor_nll"]), float(r["object_nmse"])))
    rows, arrays = [], {}
    out.mkdir(parents=True, exist_ok=True)
    with np.load(source/"acquisitions.npz") as data:
        for fi, family in enumerate(FAMILIES):
            for li, light in enumerate(LIGHT):
                counts = data[f"holdout_{family}_{light:g}_counts"]
                # Share each split across kernel assumptions, as in the primary design.
                extra = [split_counts(counts, np.random.default_rng(np.random.SeedSequence([55387, fi, li, s])))
                         for s in range(1, splits)]
                for factor in FACTORS:
                    op = Operator.gaussian(SHAPE, SIGMA * factor)
                    curves = np.array([original[(family, light, i, factor)] for i in range(len(counts))])
                    all_nll = np.stack([curves[:, :, 0], *[validation_curve(fit, valid, op) for fit, valid in extra]])
                    arrays[f"{family}_{light:g}_{factor:g}"] = all_nll
                    individual = np.argmin(all_nll, axis=2)
                    pooled = np.argmin(all_nll.mean(axis=0), axis=1)
                    for i in range(len(counts)):
                        errors = curves[i, :, 1]
                        ds = individual[:, i]
                        rows.append(dict(family=family, exposure=light, sample=i, factor=factor,
                                         single_step=STEPS[ds[0]], pooled_step=STEPS[pooled[i]],
                                         unique_steps=len(set(ds.tolist())), min_step=STEPS[min(ds)],
                                         max_step=STEPS[max(ds)], single_nmse=errors[ds[0]],
                                         pooled_nmse=errors[pooled[i]], mean_split_nmse=float(errors[ds].mean()),
                                         individual_steps=" ".join(str(STEPS[j]) for j in ds)))
    write_csv(out/"split-trials.csv", rows)
    np.savez_compressed(out/"split-nll.npz", **arrays)
    answer = dict(splits=splits, factors=[])
    for factor in FACTORS:
        group = [r for r in rows if r["factor"] == factor]
        paired = [dict(**r, selected_nmse=r["pooled_nmse"], tuned_nmse=r["single_nmse"]) for r in group]
        change, ci = intervals(paired)
        answer["factors"].append(dict(factor=factor, n=len(group),
                                      distinct_stops_fraction=float(np.mean([r["unique_steps"]>1 for r in group])),
                                      pooled_vs_primary_percent=change, ci95=ci,
                                      mean_pooled_nmse=float(np.mean([r["pooled_nmse"] for r in group])),
                                      mean_primary_nmse=float(np.mean([r["single_nmse"] for r in group]))))
    (out/"summary.json").write_text(json.dumps(answer, indent=2)+"\n", encoding="utf8")
    print(json.dumps(answer, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--main", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--splits", type=int, default=5)
    args = parser.parse_args()
    try:
        run(args.main, args.out, args.splits)
    except (ValueError, OSError, KeyError) as exc:
        parser.error(str(exc))
