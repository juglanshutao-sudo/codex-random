"""Secondary quantum sweep on identical offered packet sequences."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from statistics import median

from clocklab import schedule, summarize
from experiment import describe, HORIZON, workload

QUANTA = (100, 375, 750, 1500, 3000, 6000)
EARLY = 4500


def measurements(mixed, bursts, policy, quantum):
    trace = list(schedule(mixed, policy, quantum))
    values = {}
    for t in (EARLY, HORIZON):
        share = summarize(trace, t)["flows"]["small"]["busy_share"]
        values[f"error_{t}"] = abs(share - .5)
    values["p95_wait"] = summarize(schedule(bursts, policy, quantum), HORIZON)["flows"]["bursty"]["p95_queue_wait"]
    return values


def sweep_seed(seed):
    mixed = workload(seed, "mixed")
    bursts = workload(seed, "bursts")
    baseline = measurements(mixed, bursts, "rr", 1500)
    identity = dict(seed=seed, mixed_sha256=hashlib.sha256(repr(mixed).encode()).hexdigest(),
                    burst_sha256=hashlib.sha256(repr(bursts).encode()).hexdigest())
    for q in QUANTA:
        treated = measurements(mixed, bursts, "drr", q)
        row = dict(identity, quantum=q)
        for metric in baseline:
            row[f"rr_{metric}"] = baseline[metric]
            row[f"drr_{metric}"] = treated[metric]
            row[f"delta_{metric}"] = treated[metric] - baseline[metric]
        yield row


def run(out):
    rows = [r for seed in range(24) for r in sweep_seed(seed)]
    out.mkdir(parents=True, exist_ok=True)
    with (out / "quantum_pairs.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    summary = {}
    for q in QUANTA:
        subset = [r for r in rows if r["quantum"] == q]
        waits = [r["delta_p95_wait"] for r in subset]
        summary[q] = dict(burst_p95_delta=describe(waits),
            slower_than_rr=sum(w > 0 for w in waits),
            median_drr_early_error=median(r[f"drr_error_{EARLY}"] for r in subset),
            median_drr_full_error=median(r[f"drr_error_{HORIZON}"] for r in subset))
    by_pair = {(r["seed"], r["quantum"]): r for r in rows}
    reversals = sum(by_pair[s, 1500]["delta_p95_wait"] < 0 < by_pair[s, 6000]["delta_p95_wait"]
                    for s in range(24))
    payload = json.dumps(dict(seed_count=24, paired_reversals=reversals, by_quantum=summary),
                         indent=2) + "\n"
    (out / "sensitivity.json").write_text(payload)
    print(payload, end="")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    run(parser.parse_args().out)
