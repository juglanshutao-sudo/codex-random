"""Generate deterministic, paired probe-count measurements during churn."""
import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path
import random

from ledger import Match
from metrics import Sample

CAPACITY = 127
ROUNDS = 128
SHAPES = ("uniform", "single-home")
LOADS = (50, 80, 90)
SEEDS = range(6)


def scenario(shape, load, seed):
    rng = random.Random(seed)
    serial = 0

    def fresh():
        nonlocal serial
        serial += 1
        home = rng.randrange(CAPACITY) if shape == "uniform" else 0
        return serial * CAPACITY + home

    live = [fresh() for _ in range(CAPACITY * load // 100)]
    for key in live:
        yield "warmup", {"op": "put", "key": key, "value": str(key)}
    for _ in range(ROUNDS):
        i = rng.randrange(len(live))
        yield "delete", {"op": "del", "key": live[i]}
        key = fresh()
        live[i] = key
        yield "insert", {"op": "put", "key": key, "value": str(key)}
        yield "hit", {"op": "get", "key": rng.choice(live)}
        yield "miss", {"op": "get", "key": fresh()}


def measure(shape, load, seed):
    out = defaultdict(Sample)
    match = Match(CAPACITY)
    for phase, op in scenario(shape, load, seed):
        _, traces = match.play(op)
        if phase != "warmup":
            for table, tr in zip(match.tables, traces):
                out[phase, table.policy].add(tr)
    match.check_contents()
    return out


def benchmark(histfile):
    raw = []
    pooled = defaultdict(Sample)
    for shape in SHAPES:
        for load in LOADS:
            for seed in SEEDS:
                for (phase, policy), sample in measure(shape, load, seed).items():
                    for read_count, frequency in sorted(sample.reads.items()):
                        raw.append((shape, load, seed, phase, policy, read_count, frequency, sample.writes_by_reads[read_count]))
                    pooled[shape, load, phase, policy].extend(sample)
    if histfile:
        with Path(histfile).open("w", newline="") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(("shape", "target_load_pct", "seed", "phase", "policy", "reads", "frequency", "sum_writes"))
            w.writerows(raw)
    print("shape,target_load_pct,phase,policy,n,mean_reads,p50_reads,p95_reads,max_reads,mean_writes")
    for group, sample in sorted(pooled.items()):
        print(",".join(str(x) for x in group) + ",%d,%.4f,%d,%d,%d,%.4f" % sample.summary())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmd = parser.add_subparsers(dest="cmd", required=True)
    bench = cmd.add_parser("run", help="all 36 paired trials")
    bench.add_argument("--hist", help="write per-seed read histograms to this CSV")
    emit = cmd.add_parser("workload", help="emit one replayable trial to stdout")
    emit.add_argument("shape", choices=SHAPES)
    emit.add_argument("load", type=int, choices=LOADS)
    emit.add_argument("seed", type=int, choices=SEEDS)
    args = parser.parse_args()
    try:
        if args.cmd == "workload":
            ops = [op for _, op in scenario(args.shape, args.load, args.seed)]
            print(json.dumps({"title": f"{args.shape} {args.load}% seed {args.seed}",
                              "capacity": CAPACITY, "ops": ops}, indent=2))
        else:
            benchmark(args.hist)
    except OSError as exc:
        parser.exit(2, f"benchmark: {exc}\n")


if __name__ == "__main__":
    main()
