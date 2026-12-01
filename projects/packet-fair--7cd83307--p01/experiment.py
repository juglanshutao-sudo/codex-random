"""Reproduce fixed-seed pairs. Python 3.10+, standard library."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import random
from statistics import median

from clocklab import Packet, schedule, summarize

HORIZON = 96000
QUANTUM = 1500


def workload(seed, scenario):
    rng = random.Random(seed)
    names = ["small", "large"]
    rng.shuffle(names)
    packets = []
    for f in names:
        low, high = (80, 160) if f == "small" else (900, 1500)
        # Enough bytes in either queue to survive the complete measurement window.
        for _ in range(HORIZON // low + 1):
            size = 1500 if scenario == "equal" else rng.randint(low, high)
            packets.append(Packet(len(packets), f, 0, size))
    if scenario == "bursts":
        for base in range(5000, HORIZON - 3000, 5000):
            arrival = base + rng.randrange(2000)
            for _ in range(rng.randint(1, 4)):
                packets.append(Packet(len(packets), "bursty", arrival, rng.randint(120, 420)))
    return packets


def paired(seed, scenario, quantum=QUANTUM):
    packets = workload(seed, scenario)
    reports = {}
    sequence = {}
    for policy in ("rr", "drr"):
        trace = list(schedule(packets, policy, quantum))
        reports[policy] = summarize(trace, HORIZON)["flows"]
        sequence[policy] = [r.packet.ident for r in trace]
    first = packets[0].flow
    rr, drr = reports["rr"], reports["drr"]
    rr_share, drr_share = rr["small"]["busy_share"], drr["small"]["busy_share"]
    rr_wait = rr.get("bursty", {}).get("p95_queue_wait")
    drr_wait = drr.get("bursty", {}).get("p95_queue_wait")
    return dict(seed=seed, scenario=scenario, quantum=quantum, first=first,
                offered_sha256=hashlib.sha256(repr(packets).encode()).hexdigest(),
                rr_share=rr_share, drr_share=drr_share,
                gain=(abs(rr_share - .5) - abs(drr_share - .5)) if scenario != "bursts" else "",
                same_order=sequence["rr"] == sequence["drr"],
                rr_burst_p95=rr_wait, drr_burst_p95=drr_wait,
                burst_delta=(drr_wait - rr_wait) if rr_wait is not None else "")


def describe(values):
    return dict(min=min(values), median=median(values), max=max(values))


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    rows = [paired(seed, scenario) for scenario in ("mixed", "equal", "bursts")
            for seed in range(24)]
    with (out / "pairs.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    gains = [r["gain"] for r in rows if r["scenario"] == "mixed"]
    equal = [r["same_order"] for r in rows if r["scenario"] == "equal"]
    deltas = [r["burst_delta"] for r in rows if r["scenario"] == "bursts"]
    result = dict(pairs=len(rows), primary_gain=describe(gains), successes=sum(x >= .20 for x in gains),
                  control_matches=sum(equal), burst_p95_drr_minus_rr=describe(deltas))
    payload = json.dumps(result, indent=2) + "\n"
    (out / "results.json").write_text(payload)
    print(payload, end="")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    run(parser.parse_args().out)
