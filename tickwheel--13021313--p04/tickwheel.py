#!/usr/bin/env python3
"""Reproduce Tickwheel's matched, finite hold experiment with Python stdlib."""
import argparse
import csv
from dataclasses import asdict
from hashlib import sha256
import heapq
import json
from pathlib import Path
import platform
import random
from time import perf_counter_ns

from queues import BinaryHeap, Calendar, Work

WORKLOADS = ("steady", "ties", "skew", "switch")
ENGINES = ("heap", "fixed-1", "fixed-8", "fixed-64", "adaptive-8")


def tape(profile, population, holds, seed):
    rng = random.Random(seed)
    initial = [0 if profile == "ties" else rng.randint(0, 4 * population)
               for _ in range(population)]
    delays = []
    for step in range(holds):
        if profile == "ties":
            d = 0 if rng.randrange(4) < 3 else 32 * rng.randint(1, 8)
        elif profile == "skew" and rng.randrange(100) == 0:
            d = rng.randint(128 * population, 256 * population)
        elif profile == "switch" and holds // 4 <= step < 3 * holds // 4:
            d = rng.randint(64 * population, 128 * population)
        else:
            d = rng.randint(0, 4 * population)
        delays.append(d)
    return initial, delays


def digest(rows):
    h = sha256()
    for time, sequence in rows:
        h.update(f"{time} {sequence}\n".encode("ascii"))
    return h.hexdigest()


def oracle(initial, delays):
    pending = [(t, seq) for seq, t in enumerate(initial)]
    heapq.heapify(pending)
    output = []
    for seq, delay in enumerate(delays, len(initial)):
        old = heapq.heappop(pending)
        output.append(old)
        heapq.heappush(pending, (old[0] + delay, seq))
    while pending:
        output.append(heapq.heappop(pending))
    return output


def initialized(engine, initial, work=None, calendar=Calendar):
    if engine == "heap":
        queue = BinaryHeap()
    else:
        kind, width = engine.split("-")
        queue = calendar(len(initial), int(width), adaptive=kind == "adaptive")
    for seq, t in enumerate(initial):
        queue.push((t, seq))
    queue.work = work
    return queue


def measured(engine, initial, delays, expected):
    work = Work()
    queue = initialized(engine, initial, work)
    widths = []
    for step, delay in enumerate(delays):
        key = queue.pop()
        if key != expected[step]:
            raise ValueError(f"{engine}: hold {step}: got {key}, expected {expected[step]}")
        queue.push((key[0] + delay, len(initial) + step))
        if engine == "adaptive-8" and (step + 1) % 128 == 0:
            widths.append(queue.width)
    queue.work = None
    for i in range(len(initial)):
        key = queue.pop()
        if key != expected[len(delays) + i]:
            raise ValueError(f"{engine}: drain mismatch at {i}")
    return work, widths


def timed(engine, initial, delays):
    queue = initialized(engine, initial)
    first = len(initial)
    start = perf_counter_ns()
    for seq, delay in enumerate(delays, first):
        t, _ = queue.pop()
        queue.push((t + delay, seq))
    return perf_counter_ns() - start


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def benchmark(args):
    output = args.out
    output.mkdir(parents=True, exist_ok=True)
    from transitions import AuditCalendar, observe, phase_report, width_plot
    counts, timings, epochs = [], [], []
    populations = (32, 128) if not args.quick else (32,)
    seeds = (11, 23, 47) if not args.quick else (11,)
    holds = 3072 if not args.quick else 512
    reps = args.repeats
    if reps < 1:
        raise ValueError("repeats must be positive")
    for profile in WORKLOADS:
        for n in populations:
            for seed in seeds:
                initial, delays = tape(profile, n, holds, seed)
                expected = oracle(initial, delays)
                common = dict(profile=profile, n=n, seed=seed, holds=holds)
                run_digest = digest(expected)
                tape_digest = sha256(json.dumps([initial, delays], separators=(",", ":")).encode()).hexdigest()
                for engine in ENGINES:
                    w, widths = measured(engine, initial, delays, expected)
                    if profile == "switch":
                        q = initialized(engine, initial, calendar=AuditCalendar)
                        cell = observe(q, engine, initial, delays, expected, common)
                        for field, total in asdict(w).items():
                            if sum(block[field] for block in cell) != total:
                                raise ValueError(f"phase and complete replay disagree for {field}")
                        epochs.extend(cell)
                    counts.append(dict(**common, engine=engine, **asdict(w),
                                       widths=" ".join(map(str, widths)),
                                       trace_sha256=run_digest, tape_sha256=tape_digest))
                # One untimed whole warmup per engine, then reproducibly shuffle
                # each block. Tape generation, initialization and final drain excluded.
                for engine in ENGINES:
                    timed(engine, initial, delays)
                order_rng = random.Random(seed + n)
                for rep in range(reps):
                    order = list(ENGINES)
                    order_rng.shuffle(order)
                    for position, engine in enumerate(order):
                        elapsed = timed(engine, initial, delays)
                        timings.append(dict(**common, rep=rep, position=position,
                                            engine=engine, elapsed_ns=elapsed))
    write_csv(output / "counts.csv", counts)
    write_csv(output / "timings.csv", timings)
    write_csv(output / "epochs.csv", epochs)
    phase_report(epochs, output)
    width_plot(epochs, output)
    metadata = dict(python=platform.python_version(), implementation=platform.python_implementation(),
                    platform=platform.system(), release=platform.release(), machine=platform.machine(),
                    cases=len(counts) // len(ENGINES), repeats=reps, quick=args.quick,
                    timer="perf_counter_ns", units="nanoseconds per complete hold loop")
    (output / "environment.json").write_text(json.dumps(metadata, indent=2) + "\n")
    from report import report
    report(counts, timings, output)
    print((output / "results.md").read_text())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    bench = sub.add_parser("bench", help="rebuild measurements and charts")
    bench.add_argument("--out", type=Path, required=True, help="results directory")
    bench.add_argument("--quick", action="store_true", help="smaller demonstration matrix")
    bench.add_argument("--repeats", type=int, default=5)
    replay = sub.add_parser("trace", help="inspect one causal replay and queue counters")
    replay.add_argument("profile", choices=WORKLOADS)
    replay.add_argument("--population", type=int, default=8)
    replay.add_argument("--holds", type=int, default=12)
    replay.add_argument("--seed", type=int, default=11)
    args = parser.parse_args()
    if args.command == "bench":
        if args.repeats < 1:
            parser.error("repeats must be positive")
        benchmark(args)
    else:
        if args.population <= 0 or args.holds < 0:
            parser.error("population must be positive and holds nonnegative")
        initial, delays = tape(args.profile, args.population, args.holds, args.seed)
        expected = oracle(initial, delays)
        for step, ((t, seq), delay) in enumerate(zip(expected, delays)):
            print(f"hold {step:4d}   pop ({t}, {seq})   insert ({t + delay}, {args.population + step})")
        print("final drain", expected[args.holds:])
        for engine in ENGINES:
            w, _ = measured(engine, initial, delays, expected)
            print(engine, w)


if __name__ == "__main__":
    main()
