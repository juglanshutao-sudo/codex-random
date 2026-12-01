#!/usr/bin/env python3
"""Train a binary prefix code or encode, validate and decode PPF1 frames."""
import argparse
import json
from pathlib import Path
import re
from tempfile import NamedTemporaryFile

from codec import canonical, describe, pack, unpack
from pottery import optimal_lengths


def read_model(path):
    def decode_object(pairs):
        result = {}
        for key, value in pairs:
            if not re.fullmatch("[0-9a-fA-F]{2}", key):
                raise ValueError(f"expected a two-digit hexadecimal byte, got {key!r}")
            symbol = int(key, 16)
            if symbol in result:
                raise ValueError(f"duplicate byte {key}")
            result[symbol] = value
        return result
    model = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=decode_object)
    if not isinstance(model, dict):
        raise ValueError("expected a JSON object mapping byte names to counts")
    return model


def write_output(path, content, inputs):
    for source in inputs:
        if path.exists() and path.samefile(source):
            raise ValueError("output must differ from source files")
    temp = None
    try:
        with NamedTemporaryFile(dir=path.parent, prefix=".pottery-", delete=False) as handle:
            temp = Path(handle.name)
            handle.write(content)
        temp.replace(path)
    finally:
        if temp:
            temp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    book = sub.add_parser("book", help="design from a JSON byte histogram")
    book.add_argument("counts", type=Path)
    encode = sub.add_parser("pack", help="compress bytes into one PPF1 frame")
    encode.add_argument("source", type=Path)
    encode.add_argument("output", type=Path)
    encode.add_argument("--counts", type=Path, help="train on this histogram instead of source")
    for command in (book, encode):
        command.add_argument("--max-bits", type=int, default=15, help="code length cap (1..255, default 15)")
    check = sub.add_parser("inspect", help="validate frame and print codebook and costs")
    decode = sub.add_parser("unpack", help="validate and restore original bytes")
    for command in (check, decode):
        command.add_argument("source", type=Path)
    decode.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        if args.cmd == "book":
            counts = read_model(args.counts)
            lengths = optimal_lengths(counts, args.max_bits)
            info = describe(counts, lengths, canonical(lengths, args.max_bits), args.max_bits)
        elif args.cmd == "pack":
            model = read_model(args.counts) if args.counts else None
            packet, info = pack(args.source.read_bytes(), args.max_bits, model)
            inputs = [args.source] + ([args.counts] if args.counts else [])
            write_output(args.output, packet, inputs)
        else:
            raw, info = unpack(args.source.read_bytes())
            if args.cmd == "unpack":
                write_output(args.output, raw, [args.source])
    except (ValueError, OSError) as exc:
        parser.exit(2, f"prefix: {exc}\n")
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
