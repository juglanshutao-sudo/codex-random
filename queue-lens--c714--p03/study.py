"""Run the preregistered comparison and export its raw traces and observations."""
import argparse
import csv
import json
import math
import statistics
import zipfile
from pathlib import Path

from queue_lens import CONDITIONS, measure, trace_csv, trajectory

START, END = 400, 2400
SEEDS = range(3100, 3120)


def mean_ci(values):
    center = statistics.mean(values)
    half = 2.093 * statistics.stdev(values) / math.sqrt(len(values))
    return [center - half, center + half]


def write_table(path, items):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(items[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(items)


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ValueError("select an empty output directory")
    results = []
    states = []
    summaries = {}
    with zipfile.ZipFile(out / "traces.zip", "w") as archive:
        for condition in CONDITIONS:
            runs = []
            for seed in SEEDS:
                jobs = list(trajectory(condition, END, seed))
                entry = zipfile.ZipInfo(f"{condition}-{seed}.csv")
                archive.writestr(entry, trace_csv(jobs), compress_type=zipfile.ZIP_DEFLATED)
                for window, end in (("primary", END), ("short", START + 20)):
                    measured = measure(jobs, START, end)
                    row = dict(condition=condition, seed=seed, window=window, start=START, end=end,
                               **{k: measured[k] for k in ("arrival_count", "arrival_busy", "time_busy", "paired_gap")})
                    results.append(row)
                    for point in measured["histogram"]:
                        states.append(dict(condition=condition, seed=seed, window=window, **point))
                    if window == "primary":
                        runs.append(row)
            gaps = [r["paired_gap"] for r in runs]
            ci = mean_ci(gaps)
            arrival = statistics.mean(r["arrival_busy"] for r in runs)
            clock = statistics.mean(r["time_busy"] for r in runs)
            passed = {
                "poisson": ci[0] >= -0.025 and ci[1] <= 0.025 and
                           max(abs(clock - 0.65), abs(arrival - 0.65)) <= 0.035,
                "renewal": all(r["arrival_busy"] == 0 for r in runs) and abs(clock - 0.70) <= 0.015,
                "alternating": ci[0] > 0.07,
            }[condition]
            worst = max(runs, key=lambda r: abs(r["paired_gap"]))
            shorts = [r for r in results if r["condition"] == condition and r["window"] == "short"]
            short_gaps = [r["paired_gap"] for r in shorts if r["paired_gap"] is not None]
            summaries[condition] = dict(
                replicates=len(runs), mean_arrival_busy=arrival, mean_time_busy=clock,
                mean_paired_gap=statistics.mean(gaps), paired_95_ci=ci,
                prediction_met=passed, largest_absolute_gap_seed=worst["seed"],
                corresponding_signed_gap=worst["paired_gap"],
                short_gap_range=[min(short_gaps), max(short_gaps)] if short_gaps else None,
                short_observed_runs=len(short_gaps),
            )
    write_table(out / "replicates.csv", results)
    write_table(out / "histograms.csv", states)
    poisson = [s for s in states if s["condition"] == "poisson" and s["window"] == "primary"]
    comparison = []
    # Pool the unbounded tail so the finite table still sums to one.
    for base in range(9):
        selected = [s for s in poisson if min(8, s["occupancy"]) == base]
        theoretical = 0.65 ** base * (1 if base == 8 else 0.35)
        comparison.append(dict(occupancy="8+" if base == 8 else str(base), theory=theoretical,
                               mean_arrival=sum(s["arrival_fraction"] for s in selected) / len(SEEDS),
                               mean_time=sum(s["time_fraction"] for s in selected) / len(SEEDS)))
    write_table(out / "poisson-calibration.csv", comparison)
    (out / "summary.json").write_text(json.dumps(summaries, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    return summaries


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="new or empty directory")
    args = parser.parse_args()
    try:
        summary = run(args.out)
    except (OSError, ValueError) as error:
        parser.exit(2, f"study: {error}\n")
    for name, values in summary.items():
        lower, upper = values["paired_95_ci"]
        print(f"{name:12} gap {values['mean_paired_gap']:+.5f}  95% CI [{lower:+.5f}, {upper:+.5f}]"
              f"  prediction met: {values['prediction_met']}")
