#!/usr/bin/env python3
"""Build and apply self-checking VLM1 binary deltas."""

import argparse
import hashlib
import json
import os
import struct
import sys
import tempfile
from pathlib import Path

BLOCK = 32
MAX_ANCHORS = 32768
CANDIDATES = 4
LIMIT = 16 * 1024 * 1024
HEADER = struct.Struct(">4sII32s32s")
U32 = struct.Struct(">I")
COPY = struct.Struct(">II")
MAX_PATCH = LIMIT + HEADER.size + 5


class PatchError(ValueError):
    """The input violates the VLM1 contract."""


def checksum(block):
    width = len(block)
    a = sum(block) & 65535
    b = sum((width - i) * byte for i, byte in enumerate(block)) & 65535
    return a, b


def roll(a, b, outgoing, incoming):
    a = (a - outgoing + incoming) & 65535
    return a, (b - BLOCK * outgoing + a) & 65535


def anchors(source):
    table = {}
    stride = max(BLOCK, (len(source) + MAX_ANCHORS - 1) // MAX_ANCHORS)
    for offset in range(0, len(source) - BLOCK + 1, stride):
        key = checksum(source[offset:offset + BLOCK])
        bucket = table.setdefault(key, [])
        if len(bucket) < CANDIDATES:
            bucket.append(offset)
    return table


def match_length(source, target, offset, pos):
    """Caller compared the anchor bytes. Extend forward in bounded chunks."""
    length = BLOCK
    limit = min(len(source) - offset, len(target) - pos)
    while length + 1024 <= limit:
        left, right = offset + length, pos + length
        if source[left:left + 1024] != target[right:right + 1024]:
            break
        length += 1024
    while length < limit and source[offset + length] == target[pos + length]:
        length += 1
    return length


def instructions(source, target):
    table = anchors(source)
    start = pos = 0
    key = None
    while table and pos + BLOCK <= len(target):
        if key is None:
            key = checksum(target[pos:pos + BLOCK])
        best_length = best_offset = 0
        for offset in table.get(key, ()):
            if source[offset:offset + BLOCK] == target[pos:pos + BLOCK]:
                length = match_length(source, target, offset, pos)
                if length > best_length:
                    best_length, best_offset = length, offset
        if best_length:
            # Recover unaligned bytes already scanned since the last COPY.
            back = 0
            while (back < min(pos - start, best_offset)
                   and target[pos - back - 1] == source[best_offset - back - 1]):
                back += 1
            pos -= back
            best_offset -= back
            best_length += back
            if pos > start:
                yield b"A" + U32.pack(pos - start) + target[start:pos]
            yield b"C" + COPY.pack(best_offset, best_length)
            pos += best_length
            start = pos
            key = None
        else:
            if pos + BLOCK < len(target):
                key = roll(*key, target[pos], target[pos + BLOCK])
            pos += 1
    if start < len(target):
        yield b"A" + U32.pack(len(target) - start) + target[start:]


def make(source, target):
    if max(len(source), len(target)) > LIMIT:
        raise PatchError("revision exceeds 16 MiB")
    header = HEADER.pack(b"VLM1", len(source), len(target),
                         hashlib.sha256(source).digest(), hashlib.sha256(target).digest())
    patch = bytearray(header)
    for operation in instructions(source, target):
        patch.extend(operation)
    return bytes(patch)


def parse_header(patch):
    if len(patch) < HEADER.size:
        raise PatchError("truncated header")
    if len(patch) > MAX_PATCH:
        raise PatchError("patch exceeds decoder limit")
    magic, old_size, new_size, old_hash, new_hash = HEADER.unpack_from(patch)
    if magic != b"VLM1":
        raise PatchError("unknown patch format")
    if max(old_size, new_size) > LIMIT:
        raise PatchError("declared revision exceeds 16 MiB")
    return old_size, new_size, old_hash, new_hash


def operations(patch, old_size, new_size):
    """Yield opcode, offset (source or patch), length after checking boundaries."""
    pos = HEADER.size
    total = count = 0
    while pos < len(patch):
        opcode = patch[pos:pos + 1]
        pos += 1
        if total == new_size:
            raise PatchError("trailing instruction or bytes")
        if opcode == b"C":
            if len(patch) - pos < COPY.size:
                raise PatchError("truncated COPY")
            offset, size = COPY.unpack_from(patch, pos)
            pos += COPY.size
            if offset + size > old_size:
                raise PatchError("COPY exceeds source")
        elif opcode == b"A":
            if len(patch) - pos < U32.size:
                raise PatchError("truncated ADD length")
            size, = U32.unpack_from(patch, pos)
            pos += U32.size
            offset = pos
            pos += size
            if pos > len(patch):
                raise PatchError("truncated ADD data")
        else:
            raise PatchError("unknown opcode")
        if not size or total + size > new_size:
            raise PatchError("invalid output length")
        total += size
        count += 1
        if count > 2 * (LIMIT // BLOCK) + 1:
            raise PatchError("instruction limit exceeded")
        yield opcode, offset, size
    if total != new_size:
        raise PatchError("incomplete output")


def process(patch, source=None, region=None):
    old_size, new_size, old_hash, new_hash = parse_header(patch)
    if region is not None:
        begin, end = region
        if not 0 <= begin <= end <= new_size:
            raise PatchError(f"range must satisfy 0 <= START <= END <= {new_size}")
    if source is not None:
        if len(source) != old_size or hashlib.sha256(source).digest() != old_hash:
            raise PatchError("source size or SHA-256 mismatch")
    out = bytearray()
    counts = {"COPY": 0, "ADD": 0}
    copied = 0
    position = matched_spans = 0
    spans = []
    for opcode, offset, size in operations(patch, old_size, new_size):
        if opcode == b"C":
            counts["COPY"] += 1
            copied += size
            data = source
        else:
            counts["ADD"] += 1
            data = patch
        if region is not None:
            left, right = max(region[0], position), min(region[1], position + size)
            if left < right:
                matched_spans += 1
                if len(spans) < 64:
                    origin = "source_offset" if opcode == b"C" else "patch_offset"
                    spans.append({"target_start": left, "target_end": right,
                                  "op": "COPY" if opcode == b"C" else "ADD",
                                  origin: offset + left - position})
        position += size
        if source is not None:
            out.extend(memoryview(data)[offset:offset + size])
    if source is not None and hashlib.sha256(out).digest() != new_hash:
        raise PatchError("rebuilt target SHA-256 mismatch")
    info = {"format": "VLM1", "source_bytes": old_size, "target_bytes": new_size,
            "source_sha256": old_hash.hex(), "target_sha256": new_hash.hex(),
            "patch_bytes": len(patch), "operations": counts, "copied_bytes": copied,
            "literal_bytes": new_size - copied,
            "verification": "source and target SHA-256" if source is not None else "structure only"}
    if region is not None:
        info["range"] = {"start": region[0], "end": region[1], "spans": spans,
                         "omitted_spans": matched_spans - len(spans)}
    return out, info


def read(path, maximum):
    with path.open("rb") as stream:
        data = stream.read(maximum + 1)
    if len(data) > maximum:
        raise PatchError(f"{path}: input exceeds {maximum} bytes")
    return data


def publish(path, data, inputs):
    for item in inputs:
        if path.resolve() == item.resolve() or (path.exists() and path.samefile(item)):
            raise PatchError("choose an output distinct from the inputs")
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".vellum-", delete=False) as stream:
            tmp = Path(stream.name)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, fields, help_text in [
        ("make", ("source", "target", "output"), "encode a source and target into a VLM1 patch"),
        ("apply", ("source", "patch", "output"), "check and publish a reconstructed target"),
        ("invert", ("source", "patch", "output"), "derive a verified rollback patch"),
        ("verify", ("source", "patch"), "rebuild and check both hashes in memory"),
        ("inspect", ("patch",), "check structure and print declared hashes and byte accounting"),
    ]:
        cmd = sub.add_parser(name, help=help_text)
        if name == "inspect":
            cmd.add_argument("--range", dest="region", type=int, nargs=2,
                             metavar=("START", "END"), help="map a half-open target byte range")
        for field in fields:
            cmd.add_argument(field, type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "make":
            source = read(args.source, LIMIT)
            patch = make(source, read(args.target, LIMIT))
            _, info = process(patch, source)
            publish(args.output, patch, (args.source, args.target))
        else:
            patch = read(args.patch, MAX_PATCH)
            source = None if args.command == "inspect" else read(args.source, LIMIT)
            result, info = process(patch, source, getattr(args, "region", None))
            if args.command == "invert":
                result_patch = make(result, source)
                _, info = process(result_patch, result)
                publish(args.output, result_patch, (args.source, args.patch))
            if args.command == "apply":
                publish(args.output, result, (args.source, args.patch))
        print(json.dumps(info, sort_keys=True))
    except (OSError, PatchError, RuntimeError) as exc:
        print(f"vellum: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
