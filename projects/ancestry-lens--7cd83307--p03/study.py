"""Paired comparison and interval construction with transparent CSV exports."""
import csv
import json
import math
from pathlib import Path
from statistics import fmean

from model import filter_series, metrics, simulate, stream


def write_csv(path, rows):
    with Path(path).open("w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def percentile(sorted_values, proportion):
    position = (len(sorted_values) - 1) * proportion
    lo, hi = math.floor(position), math.ceil(position)
    fraction = position - lo
    return sorted_values[lo] * (1 - fraction) + sorted_values[hi] * fraction


def compare(rows, regime, boots, margin):
    """One row per pair, with common indices for all three bootstrap metrics."""
    measures = ("rmse", "founders", "resamples")
    rng = stream(611, "bootstrap/" + regime)
    differences = {key: [r["adaptive_" + key] - r["always_" + key] for r in rows]
                   for key in measures}
    samples = {key: [] for key in measures}
    for _ in range(boots):
        indices = rng.choices(range(len(rows)), k=len(rows))
        for key in measures:
            samples[key].append(fmean(differences[key][i] for i in indices))
    result = {}
    for key in measures:
        ordered = sorted(samples[key])
        result[key] = dict(always=fmean(r["always_" + key] for r in rows),
                           adaptive=fmean(r["adaptive_" + key] for r in rows),
                           delta=fmean(differences[key]),
                           ci95=[percentile(ordered, p) for p in (0.025, 0.975)])
    result["meets_joint_criterion"] = (result["rmse"]["ci95"][1] < margin
                                       and result["founders"]["ci95"][0] > 0)
    return result


def run_study(out, seeds, start, particles, steps, threshold, boots, margin):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    pairs = []
    summary = dict(design=dict(seeds=seeds, start_seed=start, particles=particles, steps=steps,
                               threshold=threshold, bootstrap_replicates=boots,
                               rmse_margin=margin, baseline="always multinomial",
                               comparison="adaptive minus always"), regimes={})
    for regime in ("weak", "pulsed"):
        block = []
        for seed in range(start, start + seeds):
            seq = simulate(seed, regime, steps)
            row = dict(regime=regime, seed=seed, observations="".join(map(str, seq.observations)))
            for arm, trigger in (("always", None), ("adaptive", threshold)):
                trace = filter_series(seq, seed, particles, trigger)
                if seed == start:
                    write_csv(out / f"trace-{regime}-{arm}.csv", trace)
                row.update({arm + "_" + k: v for k, v in metrics(trace).items()})
            block.append(row)
        pairs.extend(block)
        summary["regimes"][regime] = compare(block, regime, boots, margin)
    write_csv(out / "pairs.csv", pairs)
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary
