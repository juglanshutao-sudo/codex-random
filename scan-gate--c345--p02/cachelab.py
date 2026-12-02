"""Offline replay of fixed-size object caches under a logical byte budget."""
import argparse
import csv
import hashlib
import io
import random
import sys
from array import array
from collections import Counter, OrderedDict
from pathlib import Path

EMPTY = (1 << 64) - 1
TRACE = ("phase", "key")
METRICS = ("requests", "hits", "misses", "admissions", "rejections", "evictions", "collisions")
INFO = ("seed", "workload", "scan_keys", "budget", "entry_bytes", "history_slots_spec", "trace_sha256")
SUMMARY = (*INFO, "policy", "capacity", "history_bytes", "modeled_bytes", "unused_bytes", "phase", *METRICS)
STEPS = ("request", "phase", "key", "policy", "action", "evicted", "slot", "previous_history", "resident_count")
PAIRED = (*INFO, "phase", "requests", "lru_hits", "matched_lru_hits", "gate_hits",
          "gate_minus_lru_pp", "gate_minus_matched_pp", "matched_minus_lru_pp")


def slot_for(key, width):
    """SplitMix64 finalizer; deterministic for unsigned 64-bit keys."""
    mixed = (key + 0x9E3779B97F4A7C15) & EMPTY
    mixed = ((mixed ^ (mixed >> 30)) * 0xBF58476D1CE4E5B9) & EMPTY
    mixed = ((mixed ^ (mixed >> 27)) * 0x94D049BB133111EB) & EMPTY
    return (mixed ^ (mixed >> 31)) % width


class Cache:
    def __init__(self, capacity, width=0):
        self.capacity = capacity
        self.resident = OrderedDict()
        self.history = array("Q", [EMPTY]) * width

    def access(self, key):
        evicted = slot = previous = None
        if key in self.resident:
            self.resident.move_to_end(key)
            return "hit", evicted, slot, previous
        if self.history:
            slot = slot_for(key, len(self.history))
            previous = self.history[slot]
            if previous != key:
                self.history[slot] = key
                return "reject", evicted, slot, None if previous == EMPTY else previous
            self.history[slot] = EMPTY
        if len(self.resident) == self.capacity:
            evicted, _ = self.resident.popitem(last=False)
        self.resident[key] = None
        return "admit", evicted, slot, previous


def capacities(budget, entry_bytes, slots):
    if budget <= 0 or entry_bytes <= 0 or slots <= 0:
        raise ValueError("budget, entry-bytes and history-slots must be positive")
    base = budget // entry_bytes
    gate = (budget - 8 * slots) // entry_bytes
    if gate < 1:
        raise ValueError("budget must cover history plus at least one resident item")
    return base, gate


def make_trace(workload, seed, base, scan_keys):
    if scan_keys < 0:
        raise ValueError("scan-keys must be nonnegative")
    rng = random.Random(seed)
    if workload == "burst":
        pairs = list(range(4 * base))
        rng.shuffle(pairs)
        return [("pairs", key) for key in pairs for _ in range(2)]
    if workload == "cliff":
        cycle = list(range(base))
        rng.shuffle(cycle)
        return [(phase, key) for phase, rounds in (("warm", 16), ("cycle", 4))
                for _ in range(rounds) for key in cycle]
    hot = list(range(max(1, base // 2)))
    trace = []
    for _ in range(16):
        rng.shuffle(hot)
        trace.extend(("warm", key) for key in hot)
    trace.extend(("scan", len(hot) + i) for i in range(scan_keys))
    for phase in ("recovery", *(["later"] * 4)):
        rng.shuffle(hot)
        trace.extend((phase, key) for key in hot)
    return trace


def csv_text(columns, rows):
    target = io.StringIO(newline="")
    writer = csv.writer(target, lineterminator="\n")
    writer.writerow(columns)
    writer.writerows(rows)
    return target.getvalue()


def write_csv(path, fields, rows):
    with Path(path).open("w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def read_trace(path):
    with Path(path).open(newline="", encoding="utf-8-sig") as src:
        reader = csv.DictReader(src, strict=True)
        if reader.fieldnames != list(TRACE):
            raise ValueError("expected CSV header phase,key")
        trace = []
        for lineno, row in enumerate(reader, 2):
            phase, raw = row["phase"], row["key"]
            if None in row or not phase or not phase.strip() or raw is None or not raw.isascii() or not raw.isdecimal():
                raise ValueError(f"invalid phase or unsigned decimal key on row {lineno}")
            key = int(raw)
            if key >= EMPTY:
                raise ValueError(f"key exceeds maximum {EMPTY - 1} on row {lineno}")
            trace.append((phase, key))
        if not trace:
            raise ValueError("trace is empty")
        return trace


def replay(trace, seed, workload, scan_keys, budget, entry_bytes, slots, steps=None):
    base, gate = capacities(budget, entry_bytes, slots)
    trace_hash = hashlib.sha256(csv_text(TRACE, trace).encode()).hexdigest()
    info = dict(zip(INFO, (seed, workload, scan_keys, budget, entry_bytes, slots, trace_hash)))
    summaries = []
    by_phase = {}
    for name, capacity, width in (("lru", base, 0), ("matched_lru", gate, 0), ("gate", gate, slots)):
        cache = Cache(capacity, width)
        counts = {}
        for index, (phase, key) in enumerate(trace, 1):
            if phase not in counts:
                counts[phase] = Counter()
            stat = counts[phase]
            action, evicted, slot, previous = cache.access(key)
            stat["requests"] += 1
            if action == "hit":
                stat["hits"] += 1
            else:
                stat["misses"] += 1
                stat["admissions" if action == "admit" else "rejections"] += 1
            stat["evictions"] += int(evicted is not None)
            stat["collisions"] += int(action == "reject" and previous is not None)
            if steps is not None:
                steps.writerow((index, phase, key, name, action, evicted, slot, previous, len(cache.resident)))
        for phase, stat in counts.items():
            used = capacity * entry_bytes + width * 8
            summaries.append(dict(info, policy=name, capacity=capacity, history_bytes=width * 8,
                                  modeled_bytes=used, unused_bytes=budget-used, phase=phase,
                                  **{k: stat[k] for k in METRICS}))
            by_phase.setdefault(phase, {})[name] = stat
    paired = []
    for phase, stats in by_phase.items():
        n = stats["lru"]["requests"]
        a, b, c = (stats[name]["hits"] for name in ("lru", "matched_lru", "gate"))
        paired.append(dict(info, phase=phase, requests=n, lru_hits=a, matched_lru_hits=b, gate_hits=c,
                           gate_minus_lru_pp=f"{100*(c-a)/n:.6f}", gate_minus_matched_pp=f"{100*(c-b)/n:.6f}",
                           matched_minus_lru_pp=f"{100*(b-a)/n:.6f}"))
    return summaries, paired


def benchmark(output):
    output.mkdir(parents=True, exist_ok=True)
    rows, differences = [], []
    for entry in (64, 128, 256):
        base = 8192 // entry
        for seed in (7, 23, 59, 101):
            for workload, scan in (("scan", 0), ("scan", base//2), ("scan", 3*base), ("burst", 0), ("cliff", 0)):
                trace = make_trace(workload, seed, base, scan)
                for slots in (16, 64, 128):
                    summary, paired = replay(trace, seed, workload, scan, 8192, entry, slots)
                    rows.extend(summary)
                    differences.extend(paired)
    write_csv(output / "raw.csv", SUMMARY, rows)
    write_csv(output / "paired.csv", PAIRED, differences)


def display(paired):
    print("phase        requests     LRU     matched     gate      Δpp")
    for row in paired:
        print(f"{row['phase']:<12} {row['requests']:>8} {row['lru_hits']:>7} {row['matched_lru_hits']:>11} "
              f"{row['gate_hits']:>8} {float(row['gate_minus_lru_pp']):>+8.2f}")
    print("LRU / matched / gate 均为命中次数。Δpp 为 gate 相对等预算 LRU 的百分点差。")


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    demo = commands.add_parser("demo", help="运行预定主设定与短脉冲反例")
    demo.add_argument("--seed", type=int, default=7)
    gen = commands.add_parser("generate", help="生成确定性 CSV")
    gen.add_argument("workload", choices=("scan", "burst", "cliff"))
    gen.add_argument("output", type=Path)
    gen.add_argument("--seed", type=int, default=7)
    gen.add_argument("--base-capacity", type=int, default=64)
    gen.add_argument("--scan-keys", type=int, default=192)
    run = commands.add_parser("replay", help="对单条自有 CSV 回放三种策略")
    run.add_argument("input", type=Path)
    run.add_argument("--budget", type=int, default=8192)
    run.add_argument("--entry-bytes", type=int, default=128)
    run.add_argument("--history-slots", type=int, default=64)
    run.add_argument("--out", type=Path, required=True)
    sweep = commands.add_parser("benchmark", help="运行全部实验矩阵")
    sweep.add_argument("--out", type=Path, required=True)
    return parser.parse_args()


def main():
    args = arguments()
    if args.command == "demo":
        for case in ("scan", "burst", "cliff"):
            length = 192 if case == "scan" else 0
            print(f"\n{case} | seed={args.seed} | modeled budget=8192 B")
            trace = make_trace(case, args.seed, 64, length)
            display(replay(trace, args.seed, case, length, 8192, 128, 64)[1])
    elif args.command == "generate":
        if args.base_capacity < 1:
            raise ValueError("base-capacity must be positive")
        trace = make_trace(args.workload, args.seed, args.base_capacity, args.scan_keys)
        args.output.write_text(csv_text(TRACE, trace), encoding="utf-8")
    elif args.command == "benchmark":
        benchmark(args.out)
    else:
        trace = read_trace(args.input)
        capacities(args.budget, args.entry_bytes, args.history_slots)
        args.out.mkdir(parents=True, exist_ok=True)
        with (args.out / "steps.csv").open("w", newline="", encoding="utf-8") as out:
            steps = csv.writer(out, lineterminator="\n")
            steps.writerow(STEPS)
            summary, paired = replay(trace, "", "external", "", args.budget, args.entry_bytes, args.history_slots, steps)
        write_csv(args.out / "raw.csv", SUMMARY, summary)
        write_csv(args.out / "paired.csv", PAIRED, paired)
        display(paired)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, csv.Error) as exc:
        sys.exit(f"cachelab: {exc}")
