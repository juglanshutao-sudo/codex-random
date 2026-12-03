"""Rebuild histograms and means from crossing thresholds in the saved raw file."""
import argparse
import csv
import gzip
import json
import math
import statistics
from collections import Counter, defaultdict
from pathlib import Path

from learning import POLICIES
from stopping import suffix_scores


def check(condition, message):
    if not condition:
        raise ValueError(message)


def read_csv(path):
    with path.open(encoding="utf8", newline="") as file:
        return list(csv.DictReader(file))


def audit_hypothesis(root, config, values):
    """Derive every primary field from paired raw outcomes and the original design."""
    budgets = (1, 4, 16, 64)
    alpha = .05
    critical = statistics.NormalDist().inv_cdf(1 - alpha / 16)
    contrasts = {}
    for name in ("ramp", "spike"):
        for m in budgets:
            key = (48, name, m)
            if key + ("pooled",) not in values:
                continue
            differences = [x - y for x, y in zip(values[key + ("pooled",)], values[key + ("position",)])]
            mean = statistics.mean(differences)
            margin = critical * statistics.stdev(differences) / math.sqrt(len(differences))
            contrasts[name, m] = dict(curve=name, m=m, difference=mean, low=mean-margin, high=mean+margin)
    supported, directional = [], []
    verdict = "outside_registered_design"
    if len(contrasts) == 8 and (config["repeats"], config["seed"], config["radius"]) == (1024, 20261202, 3):
        for m in budgets:
            ramp, spike = contrasts["ramp", m], contrasts["spike", m]
            if ramp["low"] > 0 and spike["high"] < 0:
                supported.append(m)
            if ramp["difference"] > 0 and spike["difference"] < 0:
                directional.append(m)
        verdict = "supported" if supported else "insufficient_precision" if directional else "no_directional_reversal"
    report = json.loads((root / "hypothesis.json").read_text())
    for field, expected in dict(verdict=verdict, confirming_budgets=supported, directional_budgets=directional,
                                family_alpha=alpha, approximate_normal_critical_value=critical).items():
        check(report[field] == expected, f"hypothesis.json {field}: expected {expected}, found {report[field]}")
    saved = {(r["curve"], r["m"]): r for r in report["contrasts"]}
    check(len(report["contrasts"]) == len(saved) and saved.keys() == contrasts.keys(),
          "hypothesis.json contrast keys differ from raw observations")
    for key, row in contrasts.items():
        for field in ("difference", "low", "high"):
            check(math.isclose(saved[key][field], row[field], rel_tol=0, abs_tol=1e-14),
                  f"hypothesis.json {key} {field} differs from raw observations")
    return dict(primary_contrasts=len(contrasts), verified_verdict=verdict)


def audit(root):
    config = json.loads((root / "config.json").read_text())
    truth = {(r["n"], r["curve"]): r for r in json.loads((root / "oracles.json").read_text())}
    scores = {k: suffix_scores(r["probabilities"])[0] for k, r in truth.items()}
    seen, histogram, values = set(), Counter(), defaultdict(list)
    with gzip.open(root / "raw.csv.gz", "rt", newline="") as raw:
        for row in csv.DictReader(raw):
            n, curve, m, rep = int(row["n"]), row["curve"], int(row["m"]), int(row["rep"])
            key = (n, curve, m, rep)
            check(key not in seen and 1 <= rep <= config["repeats"], f"duplicate or invalid repeat {key}")
            seen.add(key)
            for policy in POLICIES:
                t, value = int(row[f"t_{policy}"]), float(row[f"win_{policy}"])
                check(1 <= t <= n and scores[n, curve][t-1] == value, f"invalid threshold or score {key}, {policy}")
                histogram[n, curve, m, policy, t] += 1
                values[n, curve, m, policy].append(value)
    expected = len(config["lengths"]) * len(config["curves"]) * len(config["budgets"])
    check(len(seen) == expected * config["repeats"], "raw row count mismatch")
    reported = {(int(r["n"]), r["curve"], int(r["m"]), r["policy"], int(r["threshold"])): int(r["count"])
                for r in read_csv(root / "thresholds.csv")}
    check(dict(histogram) == reported, "threshold histogram mismatch")
    perf = read_csv(root / "performance.csv")
    check(len(perf) == expected * len(POLICIES), "performance row count mismatch")
    for r in perf:
        n, name, m = int(r["n"]), r["curve"], int(r["m"])
        mean = statistics.mean(values[n, name, m, r["policy"]])
        check(mean == float(r["win"]) and abs(truth[n, name]["dp_win"] - mean - float(r["gap"])) < 1e-14,
              "performance mean or gap mismatch")
    pair_rows = read_csv(root / "paired.csv")
    check(len(pair_rows) == expected * math.comb(len(POLICIES), 2), "pair count mismatch")
    for r in pair_rows:
        key = (int(r["n"]), r["curve"], int(r["m"]))
        paired = [a-b for a,b in zip(values[key+(r["first"],)], values[key+(r["second"],)])]
        check(statistics.mean(paired) == float(r["difference"]), "paired mean mismatch")
        offset = statistics.NormalDist().inv_cdf(.975) * statistics.stdev(paired) / math.sqrt(len(paired))
        check(abs(float(r["high95"]) - float(r["difference"]) - offset) < 1e-14, "upper bound mismatch")
        check(abs(float(r["difference"]) - float(r["low95"]) - offset) < 1e-14, "lower bound mismatch")
    return dict(raw_rows=len(seen), policy_evaluations=sum(histogram.values()),
                performance_rows=len(perf), pair_rows=len(pair_rows), histogram_nonzero_bins=len(reported),
                **audit_hypothesis(root, config, values))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    print(json.dumps(audit(parser.parse_args().directory), indent=2))
