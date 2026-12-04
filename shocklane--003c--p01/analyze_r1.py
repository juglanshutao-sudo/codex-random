"""Score the registered observation study from runs.csv, events.csv and sensors.csv."""

import argparse
import csv
import json
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import combinations, product
from math import fsum
from pathlib import Path

PROTOCOL = Path(__file__).resolve().parent / "observation-r1" / "protocol.json"
POLICIES = ("base_hold", "base_linear", "split", "matched_hold", "matched_linear")
SCHEMES = ("classical_lf", "fixed_rusanov", "godunov")
# A strict primary reversal needs an absolute mean-E1 difference above this
# guard AND a difference of at least one sensor classification error.
L1_TIE_GUARD = 1e-12
CONFUSION = ("tp", "fp", "fn", "tn")
OUTCOMES = ("reversals", "concordant", "tie_l1_only", "tie_errors_only", "tie_both")
WITNESS_FIELDS = (
    "case", "n", "scheme", "steps", "threshold_offset", "threshold", "reads",
    "exact_positive", "exact_negative", "lower_l1_policy", "other_policy",
    "lower_mean_l1", "other_mean_l1", "l1_advantage", "lower_fp", "lower_fn",
    "other_fp", "other_fn", "extra_errors",
)


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path, fields, rows):
    with path.open("x", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def group_rows(rows):
    groups = defaultdict(list)
    for row in rows:
        key = (row["case"], int(row["n"]), row["scheme"], row["policy"])
        groups[key].append(row)
    return groups


def confusion(truth, reported):
    if truth:
        return "tp" if reported else "fn"
    return "fp" if reported else "tn"


def event_stats(events, deadlines):
    latencies = [int(e["latency_ticks"]) for e in events]
    ages = [int(e["age_ticks"]) for e in events]
    l1 = [float(e["l1"]) for e in events]
    result = dict(events=len(events), mean_l1=fsum(l1) / len(events), max_l1=max(l1),
                  mean_latency_ticks=fsum(latencies) / len(events), max_latency_ticks=max(latencies),
                  mean_age_ticks=fsum(ages) / len(events), max_age_ticks=max(ages))
    for d in deadlines:
        on_time = sum(latency <= d for latency in latencies)
        result.update({f"due{d}_events": on_time,
                       f"due{d}_event_fraction": on_time / len(events),
                       f"due{d}_late_events": len(events) - on_time})
    return result


def sensor_stats(samples, event_by_tick, threshold, tolerance, deadlines):
    total = Counter()
    stale = Counter()
    on_time = {d: Counter() for d in deadlines}
    unavailable = {d: Counter() for d in deadlines}
    for row in samples:
        event = event_by_tick[int(row["target_tick"])]
        truth = float(row["exact"]) >= threshold - tolerance
        reported = float(row["observed"]) >= threshold - tolerance
        label = confusion(truth, reported)
        total[label] += 1
        if int(event["age_ticks"]) > 0:
            stale[label] += 1
        for d in deadlines:
            bucket = on_time[d] if int(event["latency_ticks"]) <= d else unavailable[d]
            bucket[label] += 1

    result = dict(reads=len(samples), exact_positive=total["tp"] + total["fn"],
                  exact_negative=total["tn"] + total["fp"])
    result.update({k: total[k] for k in CONFUSION})
    result.update(errors=total["fp"] + total["fn"], stale_reads=sum(stale.values()),
                  stale_tp=stale["tp"], stale_fp=stale["fp"])
    for d in deadlines:
        result.update({f"due{d}_{k}": on_time[d][k] for k in CONFUSION})
        late = unavailable[d]
        result.update({f"due{d}_unavailable_reads": sum(late.values()),
                       f"due{d}_unavailable_exact_positive": late["tp"] + late["fn"],
                       f"due{d}_unavailable_reported_positive": late["tp"] + late["fp"]})
    return result


def summaries(data, protocol):
    runs, event_groups, sensor_groups = [
        group_rows(read_csv(data / name)) for name in ("runs.csv", "events.csv", "sensors.csv")]
    keys = set(product(protocol["cases"], protocol["grids"], SCHEMES, POLICIES))
    if any(set(groups) != keys for groups in (runs, event_groups, sensor_groups)):
        raise ValueError("input run keys differ from the registered cases, grids, fluxes and policies")
    expected_events = set(protocol["events"])
    expected_samples = set(product(expected_events, map(Fraction, protocol["sensors"])))
    deadlines = (0, protocol["deadline_ticks"])
    results = []
    for key in sorted(keys):
        case, n, scheme, policy = key
        run, = runs[key]
        events = event_groups[key]
        samples = sensor_groups[key]
        event_by_tick = {int(e["target_tick"]): e for e in events}
        sample_keys = {(int(s["target_tick"]), Fraction(s["sensor_x"])) for s in samples}
        if len(events) != len(expected_events) or set(event_by_tick) != expected_events:
            raise ValueError(f"missing or repeated event for {key}")
        if len(samples) != len(expected_samples) or sample_keys != expected_samples:
            raise ValueError(f"missing or repeated sensor sample for {key}")
        base_steps = protocol["end_tick"] * n // protocol["ticks_per_unit"]
        expected_steps = base_steps + (0 if policy.startswith("base_") else len(expected_events))
        if int(run["steps"]) != expected_steps:
            raise ValueError(f"unexpected step budget for {key}")
        event_metrics = event_stats(events, deadlines)
        states = protocol["cases"][case]
        midpoint = (Fraction(states["left"]) + Fraction(states["right"])) / 2
        for offset in protocol["threshold_offsets"]:
            threshold = float(midpoint + Fraction(offset))
            row = dict(case=case, n=n, scheme=scheme, policy=policy, steps=expected_steps,
                       threshold_offset=offset, threshold=threshold)
            row.update(event_metrics)
            row.update(sensor_stats(samples, event_by_tick, threshold, protocol["tie_tolerance"], deadlines))
            results.append(row)
    return results


def compare(summary):
    groups = defaultdict(list)
    for row in summary:
        if Fraction(row["threshold_offset"]) == 0:
            key = (row["case"], row["n"], row["scheme"], row["steps"])
            groups[key].append(row)
    denominators, witnesses = [], []
    for (case, n, scheme, steps), rows in sorted(groups.items()):
        base = dict(case=case, n=n, scheme=scheme, steps=steps, threshold_offset="0",
                    threshold=rows[0]["threshold"])
        counts = Counter()
        for a, b in combinations(sorted(rows, key=lambda r: r["policy"]), 2):
            low, high = sorted((a, b), key=lambda r: r["mean_l1"])
            advantage = high["mean_l1"] - low["mean_l1"]
            extra = low["errors"] - high["errors"]
            if advantage <= L1_TIE_GUARD:
                outcome = "tie_both" if extra == 0 else "tie_l1_only"
            elif extra == 0:
                outcome = "tie_errors_only"
            elif extra < 0:
                outcome = "concordant"
            else:
                outcome = "reversals"
                witnesses.append(dict(base, reads=low["reads"], exact_positive=low["exact_positive"],
                                      exact_negative=low["exact_negative"], lower_l1_policy=low["policy"],
                                      other_policy=high["policy"], lower_mean_l1=low["mean_l1"],
                                      other_mean_l1=high["mean_l1"], l1_advantage=advantage,
                                      lower_fp=low["fp"], lower_fn=low["fn"],
                                      other_fp=high["fp"], other_fn=high["fn"], extra_errors=extra))
            counts[outcome] += 1
        denominators.append(dict(base, policies=len(rows), comparisons=sum(counts.values()),
                                 **{k: counts[k] for k in OUTCOMES}))
    return denominators, witnesses


def analyze(data, out):
    with PROTOCOL.open(encoding="utf-8") as handle:
        protocol = json.load(handle)
    summary = summaries(data, protocol)
    counts, witnesses = compare(summary)
    tables = [("summary.csv", summary[0].keys(), summary),
              ("comparison_counts.csv", counts[0].keys(), counts),
              ("reversals.csv", WITNESS_FIELDS, witnesses)]
    out.mkdir(parents=True, exist_ok=False)
    for name, fields, rows in tables:
        write_csv(out / name, fields, rows)
    print(f"{len(summary)} summaries; {len(witnesses)} strict reversals among "
          f"{sum(r['comparisons'] for r in counts)} equal-budget primary comparisons")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    analyze(args.data, args.out)
