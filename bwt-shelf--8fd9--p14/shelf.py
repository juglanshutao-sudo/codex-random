#!/usr/bin/env python3
"""Build and query a portable FM index from the command line."""
import argparse
import json
from pathlib import Path
import sys

from fmindex import FMIndex, MAX_PAYLOAD, UINT_MAX


def emit(value):
    print(json.dumps(value, ensure_ascii=False, separators=(",", ":")))


def stats(index, path):
    return dict(text_bytes=index.size, file_bytes=path.stat().st_size, rows=index.size + 1,
                alphabet_bytes=len(index.alphabet), rank_stride=index.rank_stride,
                sample_stride=index.sample_stride, checkpoints=(index.size + 1) // index.rank_stride + 1,
                suffix_samples=len(index.samples), offset_unit="byte")


def answer(index, op, pattern):
    if op == "count":
        return dict(count=index.count(pattern))
    if op == "locate":
        offsets = index.locate(pattern)
        return dict(count=len(offsets), offset_unit="byte", offsets=offsets)
    steps = []
    lo, hi = index.interval(pattern, steps)
    return dict(count=hi-lo, interval=[lo, hi], steps=steps)


def batch_queries(index, stream):
    status = 0
    for number, line in enumerate(stream, 1):
        try:
            item = json.loads(line)
            if not isinstance(item, dict) or item.get("op") not in ("count", "locate", "trace"):
                raise ValueError("op must be count, locate or trace")
            keys = set(item)
            if keys not in ({"op", "text"}, {"op", "hex"}):
                raise ValueError("supply one text or hex string")
            key = "text" if "text" in item else "hex"
            if not isinstance(item[key], str):
                raise ValueError("expected string pattern")
            pattern = item[key].encode("utf-8") if key == "text" else bytes.fromhex(item[key])
            emit(dict(line=number, **answer(index, item["op"], pattern)))
        except (ValueError, UnicodeError) as error:
            emit(dict(line=number, error=str(error)))
            status = 2
    return status


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build and search a byte-oriented FM index. Prints JSON.")
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("build", help="index a file's exact bytes")
    build.add_argument("source", type=Path)
    build.add_argument("index", type=Path)
    build.add_argument("--rank-stride", type=int, default=64, metavar="K",
                       help="rows between occurrence checkpoints (default 64)")
    build.add_argument("--sample-stride", type=int, default=16, metavar="S",
                       help="byte offsets between suffix samples (default 16)")
    batch = commands.add_parser("batch", help="read one JSON query per line on stdin with a single validated open")
    batch.add_argument("index", type=Path)
    inspect = commands.add_parser("inspect", help="check integrity and describe a stored index")
    inspect.add_argument("index", type=Path)
    for command, help_text in [("count", "count overlapping occurrences"),
                               ("locate", "list zero-based byte offsets in source order"),
                               ("trace", "show the shrinking suffix interval for each query byte")]:
        query = commands.add_parser(command, help=help_text)
        query.add_argument("index", type=Path)
        query.add_argument("pattern", nargs="?", help="exact UTF-8 string, including an empty string")
        query.add_argument("--hex", metavar="BYTES", help="use hexadecimal bytes instead of a UTF-8 string")
    args = parser.parse_args(argv)
    try:
        if args.command == "build":
            if args.index.exists() and args.source.samefile(args.index):
                raise ValueError("source and index must be different files")
            if not (1 <= args.rank_stride <= UINT_MAX and 1 <= args.sample_stride <= UINT_MAX):
                raise ValueError("strides must be positive 32-bit integers")
            if args.source.stat().st_size >= MAX_PAYLOAD:
                raise ValueError("source exceeds the 128 MiB decoded record limit")
            index = FMIndex.build(args.source.read_bytes(), args.rank_stride, args.sample_stride)
            index.save(args.index)
            emit(stats(index, args.index))
            return 0
        if args.command not in ("inspect", "batch"):
            if (args.pattern is None) == (args.hex is None):
                raise ValueError("supply exactly one UTF-8 pattern or --hex BYTES")
            pattern = bytes.fromhex(args.hex) if args.hex is not None else args.pattern.encode("utf-8")
        index = FMIndex.load(args.index)
        if args.command == "inspect":
            emit(stats(index, args.index))
        elif args.command == "batch":
            return batch_queries(index, sys.stdin)
        else:
            emit(answer(index, args.command, pattern))
        return 0
    except (OSError, ValueError) as exc:
        print(f"bwt-shelf: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
