"""Rebuild four synthetic inputs and the complete paired policy/cost experiment."""
import argparse
from dataclasses import asdict
import csv
import gzip
import io
import itertools
import json
from pathlib import Path

from commit_window import Policy, Request, replay, summary, write_csv

N = 256
RECORD_PATTERN = (1, 2, 1, 3, 1, 1, 1, 2)
COSTS = (80, 240, 800)
PER_RECORD = 12
CAPACITY = 8
POLICIES = [Policy("single", 1), Policy("eager", CAPACITY), Policy("count", CAPACITY)]
POLICIES.extend(Policy("deadline", CAPACITY, w) for w in (40, 120, 400))


def workloads(count=N):
    for name, gap in (("smooth", 50), ("burst8", 50), ("sparse", 2000), ("overload", 8)):
        trace = []
        for i in range(count):
            if name == "burst8":
                arrival = i//8 * 8 * gap + i%8 * 3
            else:
                arrival = i * gap
            trace.append(Request(f"t{i:03d}", arrival, RECORD_PATTERN[i % len(RECORD_PATTERN)]))
        yield name, trace, count * gap


def save_gzip(path, rows):
    with path.open("wb") as stream, gzip.GzipFile(filename="", fileobj=stream, mode="wb", mtime=0) as compressed:
        with io.TextIOWrapper(compressed, encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)


def paired_tests(rows):
    # H1 requires *both* strict inequalities on the identical trace and device.
    look = {(r["trace"], r["setup_us"], r["policy"]): r for r in rows}
    wins = []
    for row in rows:
        if not row["policy"].startswith("deadline-"):
            continue
        base = look[row["trace"], row["setup_us"], "eager"]
        if row["p99_us"] < base["p99_us"] and row["flushes"] < base["flushes"]:
            wins.append({"trace": row["trace"], "setup_us": row["setup_us"],
                         "policy": row["policy"], "p99_delta_us": row["p99_us"] - base["p99_us"],
                         "flush_delta": row["flushes"] - base["flushes"]})

    # H2 requires a strict reversal of a pair's p99 ranking across shapes.
    reversals = []
    for cost in COSTS:
        for a, b in itertools.combinations((p.label for p in POLICIES), 2):
            smooth = look["smooth", cost, a]["p99_us"] - look["smooth", cost, b]["p99_us"]
            burst = look["burst8", cost, a]["p99_us"] - look["burst8", cost, b]["p99_us"]
            if smooth * burst < 0:
                reversals.append({"setup_us": cost, "policy_a": a, "policy_b": b,
                                  "smooth_p99_a_minus_b_us": smooth, "burst_p99_a_minus_b_us": burst})
    return {"h1_joint_improvements": wins, "h2_p99_order_reversals": reversals}


def run(output):
    data, results = output / "data", output / "results"
    data.mkdir(parents=True, exist_ok=True)
    results.mkdir(parents=True, exist_ok=True)
    metrics, raw_batches, raw_requests, manifest = [], [], [], {}
    for shape, trace, close in workloads():
        write_csv(data / f"{shape}.csv", [asdict(r) for r in trace])
        manifest[shape] = {"requests": len(trace), "records": sum(r.records for r in trace),
                           "close_us": close, "periodic_arrivals_per_s": len(trace) * 1_000_000 / close}
        for cost in COSTS:
            for policy in POLICIES:
                tag = {"trace": shape, "setup_us": cost, "policy": policy.label}
                batches, confirmations = replay(trace, policy, cost, PER_RECORD, close)
                metrics.append({**tag, **summary(batches, confirmations)})
                raw_batches.extend({**tag, **asdict(b)} for b in batches)
                raw_requests.extend({**tag, **asdict(r)} for r in confirmations)
    write_csv(results / "matrix.csv", metrics)
    save_gzip(results / "batches.csv.gz", raw_batches)
    save_gzip(results / "requests.csv.gz", raw_requests)
    config = {"generator": "four deterministic schedules; ordered requests share the record pattern",
              "record_pattern": RECORD_PATTERN, "setup_us": COSTS, "per_record_us": PER_RECORD,
              "policies": [asdict(p) for p in POLICIES], "traces": manifest}
    (results / "config.json").write_text(json.dumps(config, indent=2) + "\n")
    tests = paired_tests(metrics)
    (results / "hypotheses.json").write_text(json.dumps(tests, indent=2) + "\n")
    print(f"{len(metrics)} policies × trace × cost cells, {len(raw_batches)} batches, "
          f"{len(raw_requests)} confirmations; H1: {len(tests['h1_joint_improvements'])} witnesses, "
          f"H2: {len(tests['h2_p99_order_reversals'])} reversals")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent)
    run(parser.parse_args().out)
