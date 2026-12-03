"""Exploratory 2 × 2 comparison on a stored PulseHold study."""
import argparse
import csv
import json
import math
import statistics
from collections import defaultdict
from dataclasses import asdict, replace
from pathlib import Path

from pulsehold import Controller, Pulse, Signal, T_975_DF31, ledger, write_csv

METHODS = ("global_point", "quality_point", "pooled_distribution", "quality_distribution")
CONTRASTS = ((3, 0), (3, 1), (3, 2), (2, 0), (1, 0))


def read_study(folder):
    manifest = json.loads((folder / "fit.json").read_text())
    splits = defaultdict(list)
    ids = set()
    with (folder / "inputs.csv").open(newline="") as f:
        for row in csv.DictReader(f):
            s = Signal(int(row["eta"]), row["quality"], int(row["transfers"]),
                       int(row["onboard"]), int(row["rate"]))
            p = Pulse(int(row["day"]), int(row["index"]), s, int(row["arrival"]))
            key = (row["split"], p.day, p.index)
            if key in ids:
                raise ValueError(f"duplicate pulse {key}")
            ids.add(key)
            splits[row["split"]].append(p)
    expected = {(split, d, i) for split, n in zip(("fit", "tune", "test"), manifest["days"])
                for d in range(n) for i in range(manifest["pulses_per_day"])}
    if ids != expected or manifest["days"][-1] != 32:
        raise ValueError("expected complete fit/tune/test splits with 32 holdout days")
    return manifest, splits


def pooled(p):
    return replace(p, signal=replace(p.signal, quality="pooled"))


class MatchedControls:
    def __init__(self, manifest, splits):
        cfg = manifest["parameters"]
        self.headway = cfg["headway"]
        config = self.headway, cfg["max_hold"]
        self.grouped = Controller(*config, splits["fit"])
        self.pooled = Controller(*config, [pooled(p) for p in splits["fit"]])
        scores = self.grouped.train(splits["tune"])
        self.comparator = min(scores, key=scores.get)
        self.by_quality = {}
        for q in sorted(self.grouped.hist):
            group = Controller(*config, [p for p in splits["fit"] if p.signal.quality == q])
            group.train([p for p in splits["tune"] if p.signal.quality == q])
            self.by_quality[q] = group

    def action(self, name, p):
        if name == "global_point":
            return self.grouped.action("adjusted", p)
        if name == "quality_point":
            return self.by_quality[p.signal.quality].action("adjusted", p)
        if name == "pooled_distribution":
            return self.pooled.action("distribution", pooled(p))
        if name == "quality_distribution":
            return self.grouped.action("distribution", p)
        return self.grouped.action(name, p)


def paired(days):
    if len(days) != 32:
        raise ValueError("32 paired days required for the t critical value")
    mean = statistics.mean(days)
    margin = T_975_DF31 * statistics.stdev(days) / math.sqrt(len(days))
    return mean, mean - margin, mean + margin


def run(folder, out):
    manifest, splits = read_study(folder)
    models = MatchedControls(manifest, splits)
    days = defaultdict(list)
    traces = []
    for p in splits["test"]:
        for method in METHODS:
            cap = models.action(method, p)
            c = ledger(p.signal, p.arrival, cap, models.headway)
            days[p.day, method].append(c.total)
            traces.append(dict(day=p.day, index=p.index, quality=p.signal.quality, method=method,
                               cap=cap, **asdict(c), total=c.total))
    means = {k: statistics.mean(v) for k, v in days.items()}
    comparisons = []
    for i, j in CONTRASTS:
        a, b = METHODS[i], METHODS[j]
        m, lo, hi = paired([means[d, a] - means[d, b] for d in range(32)])
        comparisons.append(dict(method=a, reference=b, delta=m, low=lo, high=hi))
        print(f"{a} - {b}: {m:+.3f} [{lo:+.3f}, {hi:+.3f}]")
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "ablation-pulses.csv", traces)
    write_csv(out / "ablation-days.csv", [dict(day=d, method=k, mean_cost=v) for (d, k), v in means.items()])
    write_csv(out / "ablation-contrasts.csv", comparisons)
    settings = dict(global_offset=models.grouped.offset,
                    quality_offsets={q: m.offset for q, m in models.by_quality.items()},
                    pooled_counts=models.pooled.hist["pooled"], quality_counts=models.grouped.hist,
                    exploratory=True, headway_s=models.headway, grid_s=models.grouped.grid)
    (out / "ablation-fit.json").write_text(json.dumps(settings, sort_keys=True, indent=2) + "\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--study", type=Path, default=Path("evidence/frozen"))
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    run(args.study, args.out)
