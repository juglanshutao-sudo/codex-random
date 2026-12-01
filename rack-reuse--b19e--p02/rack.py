"""Rack Reuse: paired byte-capacity cache simulations. Python 3.10+."""
import argparse
import csv
import hashlib
import io
import json
import random
import sys
from collections import OrderedDict
from dataclasses import asdict, dataclass
from fractions import Fraction
from functools import lru_cache
from pathlib import Path
from statistics import mean

POLICIES = ("lru", "gd-unit", "gd-bytes")
LAYOUTS = ("small-hot", "shuffled", "large-hot")
SEEDS = (11, 22, 33, 44, 55)
CAPACITIES = (32768, 65536, 131072)
LENGTH = 8000
WARMUP = 1000


class LRU:
    def __init__(self, capacity):
        self.capacity = capacity
        self.resident = OrderedDict()
        self.used = 0

    def access(self, key, size, step):
        if key in self.resident:
            self.resident.move_to_end(key)
            return "hit", []
        if size > self.capacity:
            return "bypass", []
        victims = []
        while self.used + size > self.capacity:
            victim, freed = self.resident.popitem(last=False)
            self.used -= freed
            victims.append(victim)
        self.resident[key] = size
        self.used += size
        return "miss", victims


@lru_cache(maxsize=2048)
def unit_density(size):
    return Fraction(1, size)


class GreedyDual:
    def __init__(self, capacity, cost):
        self.capacity = capacity
        self.cost = cost
        self.floor = 0
        self.used = 0
        self.resident = {}

    def access(self, key, size, step):
        hit = key in self.resident
        if size > self.capacity:
            return "bypass", []
        victims = []
        if not hit:
            while self.used + size > self.capacity:
                # Unique step orders equal scores by most recent reference.
                victim = min(self.resident, key=self.resident.__getitem__)
                self.floor, _, freed = self.resident.pop(victim)
                self.used -= freed
                victims.append(victim)
            self.used += size
        density = unit_density(size) if self.cost == "unit" else 1
        self.resident[key] = (self.floor + density, step, size)
        return "hit" if hit else "miss", victims


@dataclass
class Counters:
    requests: int = 0
    hits: int = 0
    requested_bytes: int = 0
    hit_bytes: int = 0
    evictions: int = 0
    bypasses: int = 0

    def record(self, size, outcome, victims):
        self.requests += 1
        self.requested_bytes += size
        self.evictions += len(victims)
        if outcome == "hit":
            self.hits += 1
            self.hit_bytes += size
        if outcome == "bypass":
            self.bypasses += 1

    def metrics(self):
        return dict(**asdict(self), object_hit_ratio=self.hits / self.requests,
                    byte_hit_ratio=self.hit_bytes / self.requested_bytes)


def simulate(trace, capacity, warmup=0, emit=None):
    if capacity < 0 or not 0 <= warmup < len(trace):
        raise ValueError("capacity must be nonnegative and warmup must leave scored requests")
    caches = (LRU(capacity), GreedyDual(capacity, "unit"), GreedyDual(capacity, "bytes"))
    counters = {name: Counters() for name in POLICIES}
    for step, (key, size) in enumerate(trace):
        lru_decision = None
        for name, cache in zip(POLICIES, caches):
            outcome, victims = cache.access(key, size, step)
            if name == "lru":
                lru_decision = outcome, victims
            if name == "gd-bytes" and (outcome, victims) != lru_decision:
                raise AssertionError(f"GD byte-cost control diverged at request {step+1}")
            if step >= warmup:
                counters[name].record(size, outcome, victims)
            if emit:
                emit(dict(step=step + 1, scored=step >= warmup, id=key, size=size,
                          policy=name, outcome=outcome, victims=victims, resident_bytes=cache.used))
    return {name: c.metrics() for name, c in counters.items()}


def generated(seed, layout, length=LENGTH):
    if length < 1:
        raise ValueError("length must be positive")
    # Identical rank sequence across layouts; independent RNG for assigning sizes.
    ranks = random.Random(seed).choices(range(128), weights=[i ** -0.9 for i in range(1, 129)], k=length)
    sizes = [1024 << (i // 32) for i in range(128)]
    if layout == "large-hot":
        sizes.reverse()
    elif layout == "shuffled":
        random.Random(f"rack-sizes-v1:{seed}").shuffle(sizes)
    return [(f"r{i+1:03}", sizes[i]) for i in ranks]


def encode(trace):
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(("id", "size"))
    writer.writerows(trace)
    return buffer.getvalue()


def read_trace(path):
    sizes = {}
    trace = []
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.reader(file, strict=True)
        if next(reader, None) != ["id", "size"]:
            raise ValueError("expected CSV header id,size")
        for fields in reader:
            if len(fields) != 2 or not fields[0].strip():
                raise ValueError(f"line {reader.line_num}: expected nonempty id and size")
            key, raw = fields
            if not raw.isascii() or not raw.isdecimal() or int(raw) < 1:
                raise ValueError(f"line {reader.line_num}: size must be a positive integer in bytes")
            size = int(raw)
            if sizes.setdefault(key, size) != size:
                raise ValueError(f"line {reader.line_num}: size changed for {key!r}; version the ID")
            trace.append((key, size))
    if not trace:
        raise ValueError("trace has no requests")
    return trace


def table_text(rows):
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


def study():
    rows, pairs, pairing = [], [], []
    for seed in SEEDS:
        for layout in LAYOUTS:
            trace = generated(seed, layout)
            digest = hashlib.sha256(encode(trace).encode()).hexdigest()
            identity = hashlib.sha256(json.dumps([key for key, _ in trace],
                                                 separators=(",", ":")).encode()).hexdigest()
            for capacity in CAPACITIES:
                metrics = simulate(trace, capacity, WARMUP)
                cell = dict(seed=seed, layout=layout, capacity=capacity)
                for policy, values in metrics.items():
                    rows.append(dict(**cell, policy=policy, trace_sha256=digest, **values))
                unit, lru = metrics["gd-unit"], metrics["lru"]
                pairing.append(dict(**cell, request_id_sha256=identity,
                                    requested_bytes=lru["requested_bytes"],
                                    saved_hit_bytes=unit["hit_bytes"]-lru["hit_bytes"]))
                pairs.append(dict(**cell, delta_byte_pp=100*(unit["byte_hit_ratio"]-lru["byte_hit_ratio"]),
                                  delta_object_pp=100*(unit["object_hit_ratio"]-lru["object_hit_ratio"])))
    summary = []
    for layout in LAYOUTS:
        for capacity in CAPACITIES:
            group = [p for p in pairs if p["layout"] == layout and p["capacity"] == capacity]
            changes = [p["delta_byte_pp"] for p in group]
            summary.append(dict(layout=layout, capacity=capacity, seeds=len(group),
                                mean_byte_pp=mean(changes), min_byte_pp=min(changes),
                                max_byte_pp=max(changes), positive_byte_seeds=sum(d > 0 for d in changes),
                                mean_object_pp=mean(p["delta_object_pp"] for p in group)))
    return {"pairing.csv": table_text(pairing), "runs.csv": table_text(rows), "paired.csv": table_text(pairs), "summary.csv": table_text(summary)}


def json_text(data):
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def save_new(path, content):
    with path.open("x", encoding="utf-8", newline="") as file:
        file.write(content)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    gen = commands.add_parser("generate", help="emit a reproducible id,size CSV on stdout")
    gen.add_argument("--seed", type=int, default=11)
    gen.add_argument("--layout", choices=LAYOUTS, default="small-hot")
    gen.add_argument("--length", type=int, default=LENGTH)
    replay = commands.add_parser("replay", help="read an ordered CSV, emit policy metrics as JSON")
    replay.add_argument("trace", type=Path)
    replay.add_argument("--capacity", type=int, required=True, help="payload bytes (0 disables residency)")
    replay.add_argument("--warmup", type=int, default=0, help="unscored request count")
    replay.add_argument("--events", type=Path, help="new JSONL file for every policy decision, including warm-up")
    experiment = commands.add_parser("study", help="execute the full fixed protocol into a new directory")
    experiment.add_argument("out", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "generate":
            sys.stdout.write(encode(generated(args.seed, args.layout, args.length)))
        elif args.command == "replay":
            trace = read_trace(args.trace)
            if args.capacity < 0 or not 0 <= args.warmup < len(trace):
                raise ValueError("capacity must be nonnegative and warmup must leave scored requests")
            if args.events:
                with args.events.open("x", encoding="utf-8") as log:
                    metrics = simulate(trace, args.capacity, args.warmup,
                                       lambda row: log.write(json.dumps(row, ensure_ascii=False) + "\n"))
            else:
                metrics = simulate(trace, args.capacity, args.warmup)
            payload = dict(trace_sha256=hashlib.sha256(encode(trace).encode()).hexdigest(),
                           capacity=args.capacity, warmup=args.warmup, metrics=metrics)
            sys.stdout.write(json_text(payload))
        else:
            if args.out.exists():
                raise ValueError("choose a new study directory")
            outputs = study()
            args.out.mkdir()
            for filename, contents in outputs.items():
                save_new(args.out / filename, contents)
            print(outputs["summary.csv"], end="")
    except (OSError, UnicodeError, csv.Error, ValueError) as error:
        parser.exit(2, f"rack: {error}\n")

if __name__ == "__main__":
    main()
