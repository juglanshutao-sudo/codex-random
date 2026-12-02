"""File-backed external run formation under a logical record-slot budget."""
import argparse
from contextlib import ExitStack
from dataclasses import asdict, dataclass, field
import heapq
from itertools import islice
import json
import os
from pathlib import Path
import random
import struct
import sys
from tempfile import TemporaryDirectory

RECORD = struct.Struct("<qQ")
SHAPES = ("uniform", "ascending", "descending", "equal", "four-keys", "block-reverse")
METHODS = ("chunk", "replacement")


@dataclass
class Traffic:
    read: int = 0
    written: int = 0


@dataclass
class Formation:
    lengths: list[int] = field(default_factory=list)
    peak_slots: int = 0
    # First zero-based run for which replacement failed to refill from source.
    drain_run: int | None = None
    traffic: Traffic = field(default_factory=Traffic)


def records(stream, traffic=None):
    while data := stream.read(RECORD.size):
        if len(data) != RECORD.size:
            raise ValueError("truncated 16-byte record")
        if traffic is not None:
            traffic.read += len(data)
        yield RECORD.unpack(data)


def emit(stream, item, traffic):
    traffic.written += stream.write(RECORD.pack(*item))


def generate(path, shape, size, seed, width=32):
    if size < 0 or width < 1 or shape not in SHAPES:
        raise ValueError("invalid generator parameters")
    rng = random.Random(seed)
    with TemporaryDirectory(dir=path.parent) as temp:
        staged = Path(temp) / "input.bin"
        with staged.open("wb") as output:
            for index in range(size):
                if shape == "uniform":
                    key = rng.getrandbits(63)
                elif shape == "ascending":
                    key = index
                elif shape == "descending":
                    key = size - 1 - index
                elif shape == "equal":
                    key = 0
                elif shape == "four-keys":
                    key = rng.randrange(4)
                else:
                    start = index // width * width
                    key = start + min(width, size - start) - 1 - (index - start)
                output.write(RECORD.pack(key, index))
        os.replace(staged, path)


def chunk_runs(source, slots, directory, stats):
    paths = []
    while batch := list(islice(source, slots)):
        stats.peak_slots = max(stats.peak_slots, len(batch))
        batch.sort()
        path = directory / f"run-{len(paths)}"
        with path.open("wb") as out:
            for record in batch:
                emit(out, record, stats.traffic)
        paths.append(path)
        stats.lengths.append(len(batch))
        del batch
    return paths


def replacement_runs(source, slots, directory, stats):
    # The generation tag puts frozen records after every current-run record.
    heap = [(0, item) for item in islice(source, slots)]
    heapq.heapify(heap)
    stats.peak_slots = len(heap)
    paths = []
    while heap:
        generation = heap[0][0]
        path = directory / f"run-{generation}"
        length = 0
        with path.open("wb") as out:
            while heap and heap[0][0] == generation:
                _, outgoing = heapq.heappop(heap)
                emit(out, outgoing, stats.traffic)
                length += 1
                incoming = next(source, None)
                if incoming is not None:
                    tag = generation + (incoming < outgoing)
                    heapq.heappush(heap, (tag, incoming))
                elif stats.drain_run is None:
                    stats.drain_run = generation
        paths.append(path)
        stats.lengths.append(length)
    return paths


def merge_pass(paths, directory, level, fan_in):
    outputs = []
    traffic = Traffic()
    groups = []
    for start in range(0, len(paths), fan_in):
        group = paths[start:start + fan_in]
        groups.append(len(group))
        if len(group) == 1:
            outputs.append(group[0])
            continue
        destination = directory / f"merge-{level}-{len(outputs)}"
        with ExitStack() as stack:
            readers = [records(stack.enter_context(path.open("rb")), traffic) for path in group]
            with destination.open("wb") as out:
                for item in heapq.merge(*readers):
                    emit(out, item, traffic)
        for path in group:
            path.unlink()
        outputs.append(destination)
    return outputs, {"group_sizes": groups, "traffic": asdict(traffic)}


def external_sort(source, destination, method, slots, fan_in):
    if slots < 1 or fan_in < 2 or method not in METHODS:
        raise ValueError("require slots >= 1, fan-in >= 2 and a valid method")
    if source.resolve() == destination.resolve():
        raise ValueError("input and output must be different paths")
    with TemporaryDirectory(dir=destination.parent) as temporary:
        directory = Path(temporary)
        formed = Formation()
        with source.open("rb") as stream:
            read = records(stream, formed.traffic)
            formation = chunk_runs if method == "chunk" else replacement_runs
            paths = formation(read, slots, directory, formed)
        passes = []
        while len(paths) > 1:
            paths, info = merge_pass(paths, directory, len(passes), fan_in)
            passes.append(info)
        if paths:
            result = paths[0]
        else:
            result = directory / "empty"
            result.touch()
        os.replace(result, destination)
    return {
        "method": method, "slots": slots, "fan_in": fan_in,
        "formation": asdict(formed), "passes": passes,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    gen = commands.add_parser("generate", help="create fixed-width (key, input position) records")
    gen.add_argument("path", type=Path)
    gen.add_argument("--shape", choices=SHAPES, default="uniform")
    gen.add_argument("--size", type=int, default=8192)
    gen.add_argument("--seed", type=int, default=0)
    gen.add_argument("--width", type=int, default=32, help="block size for block-reverse")
    sort = commands.add_parser("sort", help="sort a binary file and print measured traffic and run lengths")
    sort.add_argument("source", type=Path)
    sort.add_argument("destination", type=Path)
    sort.add_argument("--method", choices=METHODS, required=True)
    sort.add_argument("--slots", type=int, default=32)
    sort.add_argument("--fan-in", type=int, default=4)
    args = parser.parse_args()
    if args.command == "generate":
        generate(args.path, args.shape, args.size, args.seed, args.width)
    else:
        stats = external_sort(args.source, args.destination, args.method, args.slots, args.fan_in)
        print(json.dumps(stats))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, struct.error, OverflowError) as error:
        print(f"runsort: {error}", file=sys.stderr)
        sys.exit(2)
