#!/usr/bin/env python3
"""Replay the Sketch Census experiment, or measure a stream of integer IDs."""
import argparse
import csv
import gzip
import io
import json
import math
import statistics
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

from sketch import M, MAX_U64, Sketch, digest_word

WIDTHS = (10, 12, 16, 64)
COUNTS = (0, 1, 4, 16, 32, 64, 96, 128, 160, 192, 256, 512, 1024, 2048,
          4096, 8192, 16384, 32768)
FIELDS = ("seed", "width", "n", "occupied_words", "empty", "saturated",
          "raw", "small", "branch", "register_hex")


def snapshot(h, n, occupied):
    corrected, branch = h.small()
    return dict(seed=h.seed, width=h.width, n=n, occupied_words=occupied,
                empty=h.registers.count(0), saturated=h.registers.count(h.suffix_bits+1),
                raw=h.raw(), small=corrected, branch=branch, register_hex=h.registers.hex())


def trial_rows(seed, widths=WIDTHS, counts=COUNTS):
    """Share full digests across widths. Exact distinct sets exist only for diagnostics."""
    sketches = [Sketch(width, seed) for width in widths]
    occupied = [set() for _ in widths]
    start = 0
    for stop in counts:
        for value in range(start, stop):
            digest = digest_word(seed, value)
            for h, words in zip(sketches, occupied):
                word = digest >> (64-h.width)
                words.add(word)
                h.add_word(word)
        for h, words in zip(sketches, occupied):
            yield snapshot(h, stop, len(words))
        start = stop


def summarize(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["width"], row["n"]].append(row)
    for (width, n), group in sorted(groups.items()):
        record = dict(width=width, n=n, seeds=len(group),
                      mean_occupied_words=statistics.mean(r["occupied_words"] for r in group),
                      mean_saturated=statistics.mean(r["saturated"] for r in group),
                      linear_seeds=sum(r["branch"] == "linear" for r in group))
        for method in ("raw", "small"):
            estimates = [r[method] for r in group]
            errors = [(v-n)/n for v in estimates] if n else []
            record[f"{method}_mean"] = statistics.mean(estimates)
            record[f"{method}_bias"] = statistics.mean(errors) if n else ""
            record[f"{method}_median_error"] = statistics.median(errors) if n else ""
            record[f"{method}_rrmse"] = math.sqrt(statistics.mean(e*e for e in errors)) if n else ""
        yield record


def write_rows(stream, rows, fields):
    writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


def run_study(destination, seeds):
    if destination.exists():
        raise ValueError("destination already exists; choose a new output directory")
    rows = [r for seed in range(seeds) for r in trial_rows(seed)]
    summary = list(summarize(rows))
    # Publish only complete studies, keeping intermediate files on the same filesystem.
    with tempfile.TemporaryDirectory(dir=destination.parent, prefix=".census-") as temp:
        stage = Path(temp) / "study"
        stage.mkdir()
        with (stage/"trials.csv.gz").open("wb") as output:
            with gzip.GzipFile(fileobj=output, filename="", mode="wb", mtime=0) as z:
                with io.TextIOWrapper(z, encoding="utf-8", newline="") as stream:
                    write_rows(stream, rows, FIELDS)
        with (stage/"summary.csv").open("w", encoding="utf-8", newline="") as stream:
            write_rows(stream, summary, summary[0].keys())
        if destination.exists():
            raise ValueError("destination was created concurrently")
        stage.rename(destination)
    return dict(rows=len(rows), groups=len(summary), seeds=seeds)


def replay(path, seed, width, n):
    expected = next(trial_rows(seed, (width,), (n,)))
    with gzip.open(path, "rt", encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) != FIELDS:
            raise ValueError("unrecognized trial table schema")
        matched = [r for r in reader if (r["seed"], r["width"], r["n"]) ==
                   (str(seed), str(width), str(n))]
    if len(matched) != 1:
        raise ValueError(f"expected one matching row, found {len(matched)}")
    for name, projected in expected.items():
        if matched[0][name] != str(projected):
            raise ValueError(f"replay mismatch in {name}")
    return dict(verified=True, **expected)


def read_keys(stream, width, seed):
    h = Sketch(width, seed)
    records = 0
    for number, raw in enumerate(stream, 1):
        token = raw.strip()
        if not token or not token.isascii() or not token.isdecimal():
            raise ValueError(f"line {number}: expected a decimal uint64")
        digits = token.lstrip("0") or "0"
        if len(digits) > 20:
            raise ValueError(f"line {number}: value exceeds uint64")
        value = int(digits)
        if value > MAX_U64:
            raise ValueError(f"line {number}: value exceeds uint64")
        h.add(value)
        records += 1
    corrected, branch = h.small()
    return dict(records=records, width=width, seed=seed, register_bytes=len(h.registers),
                empty=h.registers.count(0), saturated=h.registers.count(h.suffix_bits+1),
                raw=h.raw(), small=corrected, branch=branch, register_hex=h.registers.hex())


def bounded(low, high):
    def convert(token):
        try:
            value = int(token)
        except ValueError:
            raise argparse.ArgumentTypeError("expected an integer") from None
        if not low <= value <= high:
            raise argparse.ArgumentTypeError(f"expected {low}..{high}")
        return value
    return convert


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="cmd", required=True)
    study = cmds.add_parser("study", help="run the paired grid and write a NEW directory")
    study.add_argument("output", type=Path)
    study.add_argument("--seeds", type=bounded(1, 1024), default=64)
    trial = cmds.add_parser("trial", help="generate a single synthetic truth/estimate pair")
    verify = cmds.add_parser("replay", help="recompute and compare all fields of one row")
    verify.add_argument("file", type=Path)
    stream = cmds.add_parser("estimate", help="read decimal uint64 IDs, one per line")
    stream.add_argument("file", nargs="?", default="-")
    for p in (trial, verify, stream):
        p.add_argument("--seed", type=bounded(0, MAX_U64), default=0)
        p.add_argument("--width", type=bounded(7, 64), default=64)
    for p in (trial, verify):
        p.add_argument("--count", type=bounded(0, MAX_U64), required=True)
    args = parser.parse_args()
    try:
        if args.cmd == "study":
            result = run_study(args.output, args.seeds)
        elif args.cmd == "trial":
            result = next(trial_rows(args.seed, (args.width,), (args.count,)))
        elif args.cmd == "replay":
            result = replay(args.file, args.seed, args.width, args.count)
        elif args.file == "-":
            result = read_keys(sys.stdin, args.width, args.seed)
        else:
            with open(args.file, encoding="utf-8") as handle:
                result = read_keys(handle, args.width, args.seed)
    except (ValueError, OSError, EOFError) as error:
        parser.exit(2, f"census: {error}\n")
    print(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2))


if __name__ == "__main__":
    main()
