#!/usr/bin/env python3
"""Interval Press archive CLI. All multi-byte integers are big-endian."""

import argparse
from collections import Counter
from contextlib import contextmanager
from dataclasses import dataclass
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
from zlib import crc32

from coder import Model, decode, encode

PRECISION = 16
MAX_TOTAL = 1 << (PRECISION - 2)
MAX_RAW = 1 << 20
HEADER = struct.Struct(">4sBIIHI")
ENTRY = struct.Struct(">BH")
TRAILER = struct.Struct(">I")
MAX_ARCHIVE = HEADER.size + 256 * ENTRY.size + 2 * MAX_RAW + 1 + TRAILER.size


class FormatError(ValueError):
    pass


def build_model(data):
    counts = sorted(Counter(data).items())
    if len(data) <= MAX_TOTAL:
        return Model(counts)
    # Reserve a positive slot per symbol, then apportion the balance by
    # largest integer remainder. Ties go to the smaller byte.
    budget = MAX_TOTAL - len(counts)
    quotas = [divmod(count * budget, len(data)) for _, count in counts]
    weights = [1 + whole for whole, _ in quotas]
    remaining = MAX_TOTAL - sum(weights)
    order = sorted(range(len(counts)), key=lambda i: (-quotas[i][1], counts[i][0]))
    for i in order[:remaining]:
        weights[i] += 1
    return Model([(symbol, weight) for (symbol, _), weight in zip(counts, weights)])


@dataclass
class Archive:
    size: int
    bits: int
    raw_crc: int
    model: Model
    payload: bytes

    def recover(self):
        data = decode(self.payload, self.bits, self.size, self.model)
        if crc32(data) != self.raw_crc:
            raise FormatError("decoded data CRC32 mismatch")
        if build_model(data).entries != self.model.entries:
            raise FormatError("codebook differs from decoded histogram")
        if encode(data, self.model) != (self.payload, self.bits):
            raise FormatError("noncanonical arithmetic termination")
        return data


def pack(data):
    if len(data) > MAX_RAW:
        raise FormatError("raw input exceeds 1 MiB")
    model = build_model(data)
    payload, bits = encode(data, model)
    prefix = HEADER.pack(b"IPR1", PRECISION, len(data), bits, len(model.entries), crc32(data))
    table = b"".join(ENTRY.pack(symbol, weight) for symbol, weight in model.entries)
    framed = prefix + table + payload
    return framed + TRAILER.pack(crc32(framed))


def parse(blob):
    if len(blob) < HEADER.size + TRAILER.size:
        raise FormatError("truncated header or checksum")
    magic, precision, size, bits, count, raw_crc = HEADER.unpack_from(blob)
    if magic != b"IPR1" or precision != PRECISION:
        raise FormatError("unsupported format or register precision")
    if size > MAX_RAW or not 2 <= bits <= PRECISION * size + 2:
        raise FormatError("raw length or payload bit count outside format bounds")
    if count > min(256, size) or (size > 0 and count == 0):
        raise FormatError("invalid alphabet size")
    payload_start = HEADER.size + count * ENTRY.size
    if len(blob) != payload_start + (bits + 7) // 8 + TRAILER.size:
        raise FormatError("archive length disagrees with framing")
    if crc32(blob[:-4]) != TRAILER.unpack_from(blob, len(blob) - 4)[0]:
        raise FormatError("archive CRC32 mismatch")
    entries = tuple(ENTRY.iter_unpack(blob[HEADER.size:payload_start]))
    if any(weight == 0 for _, weight in entries):
        raise FormatError("zero-weight symbol")
    if any(a[0] >= b[0] for a, b in zip(entries, entries[1:])):
        raise FormatError("codebook must have strictly increasing symbols")
    model = Model(entries)
    if model.total != min(MAX_TOTAL, size):
        raise FormatError("codebook total disagrees with length")
    payload = blob[payload_start:-4]
    if bits % 8 and payload[-1] & ((1 << (8 - bits % 8)) - 1):
        raise FormatError("nonzero byte padding")
    return Archive(size, bits, raw_crc, model, payload)


def load(path, limit):
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise FormatError(f"{path} exceeds the {limit}-byte input limit")
    return data


@contextmanager
def replacement(path):
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".interval-", delete=False) as file:
        temp_path = Path(file.name)
        try:
            yield file
            file.flush()
            file.close()
            os.replace(temp_path, path)
        finally:
            temp_path.unlink(missing_ok=True)


def summary(archive):
    return dict(format="IPR1", precision=PRECISION, raw_bytes=archive.size,
                payload_bits=archive.bits, payload_bytes=len(archive.payload),
                header_bytes=HEADER.size, table_bytes=ENTRY.size * len(archive.model.entries),
                trailer_bytes=TRAILER.size, raw_crc32=f"{archive.raw_crc:08x}",
                alphabet=[dict(byte=s, weight=w) for s, w in archive.model.entries])


def line(stream, record):
    stream.write((json.dumps(record, separators=(",", ":")) + "\n").encode("ascii"))


def write_trace(file, archive, data, start, count, side="encoder"):
    stop = min(start + count, len(data))
    line(file, dict(kind="model", side=side, window=[start, stop], **summary(archive)))

    def skip_prefix():
        if start:
            line(file, dict(kind="skip", symbols=[0, start]))

    def collect(row):
        steps = row.get("steps", [row])
        for step in steps:
            begin, end = step["bit_range"]
            if begin < end:
                bit = (archive.payload[begin // 8] >> (7 - begin % 8)) & 1
                step["emit"] = dict(first=bit, opposite_copies=end - begin - 1)
        line(file, row)
    if side == "decoder":
        def show(row):
            line(file, row)
            if row["kind"] == "prefill":
                skip_prefix()
        decode(archive.payload, archive.bits, archive.size, archive.model,
               trace=show, window=(start, stop))
    else:
        skip_prefix()
        encode(data, archive.model, trace=collect, window=(start, stop))
    if stop < len(data):
        line(file, dict(kind="skip", symbols=[stop, len(data)]))


def main(argv=None):
    cli = argparse.ArgumentParser(description="Fixed-precision byte arithmetic coding laboratory")
    commands = cli.add_subparsers(dest="action", required=True)
    for action, help_text in [("pack", "encode raw bytes"), ("unpack", "validate and recover bytes"),
                              ("inspect", "validate archive and print its codebook"),
                              ("trace", "write encoder or decoder steps as JSON Lines")]:
        parser = commands.add_parser(action, help=help_text)
        parser.add_argument("input", type=Path)
        if action != "inspect":
            parser.add_argument("output", type=Path)
        if action == "trace":
            parser.add_argument("--side", choices=("encoder", "decoder"), default="encoder")
            parser.add_argument("--start", type=int, default=0)
            parser.add_argument("--count", type=int, default=32)
    args = cli.parse_args(argv)
    try:
        if args.action != "inspect" and args.input.resolve() == args.output.resolve():
            raise FormatError("input and output paths must differ")
        if args.action == "pack":
            payload = pack(load(args.input, MAX_RAW))
        else:
            archive = parse(load(args.input, MAX_ARCHIVE))
            data = archive.recover()
            if args.action == "inspect":
                print(json.dumps(summary(archive), indent=2))
                return 0
            if args.action == "trace":
                if not (0 <= args.start <= len(data) and 0 <= args.count <= 4096):
                    raise FormatError("trace requires a valid start and count from 0 to 4096")
                with replacement(args.output) as file:
                    write_trace(file, archive, data, args.start, args.count, args.side)
                return 0
            payload = data
        with replacement(args.output) as file:
            file.write(payload)
        return 0
    except (OSError, FormatError) as error:
        print(f"interval-press: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
