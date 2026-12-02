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


def read_csv(path):
    with path.open(encoding="utf8", newline="") as file:
        return list(csv.DictReader(file))


def audit(root):
    config = json.loads((root / "config.json").read_text())
    truth = {(r["n"], r["curve"]): r for r in json.loads((root / "oracles.json").read_text())}
    scores = {k: suffix_scores(r["probabilities"])[0] for k, r in truth.items()}
    seen, histogram, values = set(), Counter(), defaultdict(list)
    with gzip.open(root / "raw.csv.gz", "rt", newline="") as raw:
        for row in csv.DictReader(raw):
            n, curve, m, rep = int(row["n"]), row["curve"], int(row["m"]), int(row["rep"])
            key = (n, curve, m, rep)
            assert key not in seen and 1 <= rep <= config["repeats"]
            seen.add(key)
            for policy in POLICIES:
                t, value = int(row[f"t_{policy}"]), float(row[f"win_{policy}"])
                assert 1 <= t <= n and scores[n, curve][t-1] == value
                histogram[n, curve, m, policy, t] += 1
                values[n, curve, m, policy].append(value)
    expected = len(config["lengths"]) * len(config["curves"]) * len(config["budgets"])
    assert len(seen) == expected * config["repeats"]
    reported = {(int(r["n"]), r["curve"], int(r["m"]), r["policy"], int(r["threshold"])): int(r["count"])
                for r in read_csv(root / "thresholds.csv")}
    assert dict(histogram) == reported
    perf = read_csv(root / "performance.csv")
    assert len(perf) == expected * len(POLICIES)
    for r in perf:
        n, name, m = int(r["n"]), r["curve"], int(r["m"])
        mean = statistics.mean(values[n, name, m, r["policy"]])
        assert mean == float(r["win"]) and abs(truth[n, name]["dp_win"] - mean - float(r["gap"])) < 1e-14
    pair_rows = read_csv(root / "paired.csv")
    assert len(pair_rows) == expected * math.comb(len(POLICIES), 2)
    for r in pair_rows:
        key = (int(r["n"]), r["curve"], int(r["m"]))
        paired = [a-b for a,b in zip(values[key+(r["first"],)], values[key+(r["second"],)])]
        assert statistics.mean(paired) == float(r["difference"])
        offset = statistics.NormalDist().inv_cdf(.975) * statistics.stdev(paired) / math.sqrt(len(paired))
        assert abs(float(r["high95"]) - float(r["difference"]) - offset) < 1e-14
        assert abs(float(r["difference"]) - float(r["low95"]) - offset) < 1e-14
    return dict(raw_rows=len(seen), policy_evaluations=sum(histogram.values()),
                performance_rows=len(perf), pair_rows=len(pair_rows), histogram_nonzero_bins=len(reported))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    print(json.dumps(audit(parser.parse_args().directory), indent=2))
