"""Replay immutable object lifetimes in a contiguous, finite arena."""
import argparse
import csv
import json
import random
import sys
from bisect import bisect_left
from pathlib import Path
from typing import NamedTuple


class Request(NamedTuple):
    id: str
    arrival: int
    departure: int
    size: int


class Event(NamedTuple):
    tick: int
    action: str
    id: str
    size: int
    status: str
    address: int | None
    free_before: int
    largest_before: int


POLICIES = ("first", "best")
FAMILIES = ("mixed", "phased")


def load_trace(stream):
    reader = csv.reader(stream, strict=True)
    if next(reader, None) != list(Request._fields):
        raise ValueError("expected CSV header id,arrival,departure,size")
    requests = []
    seen = set()
    for row in reader:
        try:
            ident, arrival, departure, size = row
            request = Request(ident, int(arrival), int(departure), int(size))
        except ValueError as error:
            raise ValueError(f"line {reader.line_num}: expected an ID and three integers") from error
        if not ident.strip() or ident in seen:
            raise ValueError(f"line {reader.line_num}: empty or repeated ID")
        if not (0 <= request.arrival < request.departure and request.size > 0):
            raise ValueError(f"line {reader.line_num}: require 0 <= arrival < departure and size > 0")
        requests.append(request)
        seen.add(ident)
    return requests


def write_trace(requests, stream):
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(Request._fields)
    writer.writerows(requests)


def generate(family, seed, count):
    if family not in FAMILIES or count < 0:
        raise ValueError("unknown family or negative request count")
    rng = random.Random(2 * seed + FAMILIES.index(family))
    requests = []
    for tick in range(count):
        if family == "mixed":
            size = rng.randint(1, 12)
            life = rng.randint(18, 36) if rng.randrange(4) == 0 else rng.randint(1, 8)
        elif tick % 32 < 8:
            size, life = rng.randint(3, 8), rng.randint(32, 48)
        else:
            size, life = rng.randint(1, 15), rng.randint(2, 9)
        requests.append(Request(str(tick), tick, tick + life, size))
    return requests


class Arena:
    """Address-ordered, maximal half-open intervals. Free space is exact."""
    def __init__(self, capacity, policy):
        if capacity < 1 or policy not in POLICIES:
            raise ValueError("require positive capacity and policy first or best")
        self.policy = policy
        self.holes = [(0, capacity)]
        self.available = capacity
        self.live = {}

    def place(self, request):
        size = request.size
        if size > self.available:
            return "capacity", None
        choice = None
        best_length = None
        for index, (start, end) in enumerate(self.holes):
            length = end - start
            if length >= size and (choice is None or length < best_length):
                choice, best_length = index, length
                if self.policy == "first" or length == size:
                    break
        if choice is None:
            return "fragmentation", None
        start, end = self.holes[choice]
        if end - start == size:
            self.holes.pop(choice)
        else:
            self.holes[choice] = (start + size, end)
        self.live[request.id] = (start, start + size)
        self.available -= size
        return "placed", start

    def release(self, request):
        block = self.live.pop(request.id, None)
        if block is None:
            return "ignored", None
        start, end = block
        index = bisect_left(self.holes, block)
        if index and self.holes[index - 1][1] == start:
            index -= 1
            start, _ = self.holes.pop(index)
        if index < len(self.holes) and self.holes[index][0] == end:
            _, end = self.holes.pop(index)
        self.holes.insert(index, (start, end))
        self.available += block[1] - block[0]
        return "released", block[0]


def replay(requests, capacity, policy):
    arena = Arena(capacity, policy)
    agenda = [(r.arrival, 1, i, r) for i, r in enumerate(requests)]
    agenda.extend((r.departure, 0, i, r) for i, r in enumerate(requests))
    for tick, arriving, _, request in sorted(agenda):
        available = arena.available
        largest = max((end - start for start, end in arena.holes), default=0)
        if arriving:
            status, address = arena.place(request)
        else:
            status, address = arena.release(request)
        yield Event(tick, "alloc" if arriving else "free", request.id, request.size,
                    status, address, available, largest)
    if arena.live or arena.holes != [(0, capacity)] or arena.available != capacity:
        raise AssertionError("final drain invariant failed")


def summarize(events):
    result = dict(offered=0, placed=0, fragmentation=0, capacity=0,
                  rejected=0, accepted_units=0, released=0, ignored=0)
    for event in events:
        result[event.status] += 1
        if event.action == "alloc":
            result["offered"] += 1
        if event.status == "placed":
            result["accepted_units"] += event.size
    result["rejected"] = result["capacity"] + result["fragmentation"]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    gen = commands.add_parser("generate", help="write offered lifetimes as CSV")
    gen.add_argument("family", choices=FAMILIES)
    gen.add_argument("--seed", type=int, default=0)
    gen.add_argument("--count", type=int, default=320)
    run = commands.add_parser("replay", help="simulate a lifetime CSV")
    run.add_argument("trace", type=Path)
    run.add_argument("--capacity", type=int, required=True)
    run.add_argument("--policy", choices=(*POLICIES, "both"), default="both")
    run.add_argument("--ledger", action="store_true", help="emit all events in CSV")
    args = parser.parse_args()
    try:
        if args.command == "generate":
            write_trace(generate(args.family, args.seed, args.count), sys.stdout)
            return
        with args.trace.open(encoding="utf-8", newline="") as stream:
            requests = load_trace(stream)
        policies = POLICIES if args.policy == "both" else (args.policy,)
        if args.capacity < 1:
            raise ValueError("capacity must be positive")
        if args.ledger:
            writer = csv.writer(sys.stdout, lineterminator="\n")
            writer.writerow(("policy", *Event._fields))
            for policy in policies:
                writer.writerows((policy, *row) for row in replay(requests, args.capacity, policy))
        else:
            print(json.dumps({p: summarize(replay(requests, args.capacity, p))
                              for p in policies}, indent=2))
    except (ValueError, OSError, csv.Error) as error:
        parser.exit(2, f"freefield: {error}\n")


if __name__ == "__main__":
    main()
