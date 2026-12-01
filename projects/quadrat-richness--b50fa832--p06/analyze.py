"""Compute map-paired contrasts and design-by-estimator summaries from survey records."""
import argparse
import csv
import gzip
from collections import defaultdict
from pathlib import Path

import numpy as np

from experiment import ESTIMATORS


def save(path, records):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def mean(values):
    return float(np.mean(values))


def interval(draws):
    return dict(zip(("lo95", "hi95"), np.quantile(draws, [.025, .975]).tolist()))


def analyze(raw, directory):
    summaries = defaultdict(list)
    paired = defaultdict(dict)
    with gzip.open(raw, "rt", newline="") as f:
        for row in csv.DictReader(f):
            regime = (row["boundary"], row["pattern"], row["margin"], int(row["plots"]))
            design = row["design"]
            summaries[(*regime, design)].append(row)
            if design in ("nearest", "stratified"):
                surveys = paired[regime].setdefault(int(row["map_id"]), defaultdict(dict))
                rep = int(row["rep"])
                if rep in surveys[design]:
                    raise ValueError("duplicate record in paired designs")
                surveys[design][rep] = (float(row["observed_ae"]), float(row["chao2_ae"]))
    labels = ("boundary", "pattern", "margin", "plots", "design")
    summary = []
    for group, records in sorted(summaries.items()):
        for estimator in ESTIMATORS:
            summary.append(dict(
                zip(labels, group), estimator=estimator,
                maps=len({r["map_id"] for r in records}), surveys=len(records),
                bias=mean([float(r[estimator + "_error"]) for r in records]),
                mae=mean([float(r[estimator + "_ae"]) for r in records]),
                mare=mean([float(r[estimator + "_are"]) for r in records]),
                overshoot_rate=mean([float(r[estimator + "_error"]) > 0 for r in records]),
                zero_q2_rate=mean([int(r["q2"]) == 0 for r in records]),
                species_fraction=mean([float(r["species_fraction"]) for r in records]),
                incidence_coverage=mean([float(r["incidence_coverage"]) for r in records]),
                diameter=mean([float(r["diameter"]) for r in records]),
                route=mean([float(r["route"]) for r in records])))
    directory.mkdir(parents=True, exist_ok=True)
    save(directory / "summaries.csv", summary)

    rng = np.random.default_rng(28321)
    primary_draws, primary_stats, map_records, contrasts = [], [], [], []
    for regime, maps in sorted(paired.items()):
        key = dict(zip(labels[:4], regime))
        map_scores = []
        for map_id, by_design in sorted(maps.items()):
            if not by_design["nearest"] or by_design["nearest"].keys() != by_design["stratified"].keys():
                raise ValueError(f"incomplete survey pairs for {key}, map {map_id}")
            n = np.asarray(list(by_design["nearest"].values()))
            strat = np.asarray(list(by_design["stratified"].values()))
            gain_layout = float(n[:, 0].mean() - strat[:, 0].mean())
            gain_chao2 = float(n[:, 0].mean() - n[:, 1].mean())
            map_scores.append([gain_layout, gain_chao2, gain_layout - gain_chao2])
            map_records.append(dict(**key, map_id=map_id, gain_layout=gain_layout,
                                    gain_chao2=gain_chao2, difference=gain_layout - gain_chao2))
        scores = np.array(map_scores)
        means = scores.mean(axis=0)
        draws = rng.choice(scores[:, 2], size=(2000, len(scores)), replace=True).mean(axis=1)
        if regime[0] == "torus" and regime[1] in ("patch3", "patch5") and regime[3] == 16:
            primary_draws.append(draws)
            primary_stats.append(means)
        contrasts.append(dict(**key, maps=len(scores), gain_layout=means[0], gain_chao2=means[1],
                              difference=means[2], **interval(draws)))
    if len(primary_draws) != 4:
        raise ValueError("missing one or more primary strata")
    pooled = np.mean(primary_stats, axis=0)
    primary = dict(gain_layout=pooled[0], gain_chao2=pooled[1], difference=pooled[2],
                   **interval(np.mean(primary_draws, axis=0)))
    save(directory / "map_contrasts.csv", map_records)
    save(directory / "contrasts.csv", contrasts)
    save(directory / "primary.csv", [primary])
    print(f"{len(summary)} design-by-estimator summaries, {len(map_records)} map contrasts")
    print("Pooled toroidal patch-3/5 contrast, 16 plots:", primary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=Path("evidence/surveys.csv.gz"))
    parser.add_argument("--out", type=Path, default=Path("evidence"))
    args = parser.parse_args()
    analyze(args.raw, args.out)
