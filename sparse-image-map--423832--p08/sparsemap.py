#!/usr/bin/env python3
"""Inspect Android sparse images by logical address."""
import argparse
import json
import os
import stat
import struct
import sys
import zlib
from dataclasses import dataclass

from repeated_crc import append_words

HEADER = struct.Struct("<I4H4I")
CHUNK = struct.Struct("<2H2I")
KINDS = {0xCAC1: "RAW", 0xCAC2: "FILL", 0xCAC3: "DONT_CARE", 0xCAC4: "CRC32"}
WINDOW = 64 * 1024


class AuditError(ValueError):
    """A malformed image, an undefined read, or an out-of-bounds request."""


def at(offset, reason):
    return AuditError(f"file 0x{offset:x}: {reason}")


def exact(source, offset, length):
    source.seek(offset)
    data = source.read(length)
    if len(data) != length:
        raise at(offset + len(data), f"unexpected EOF reading {length} bytes at 0x{offset:x}")
    return data


@dataclass(frozen=True)
class Extent:
    index: int
    kind: str
    start: int
    blocks: int
    header: int
    payload: int
    payload_size: int
    word: bytes

    @property
    def end(self):
        return self.start + self.blocks

    def record(self):
        record = dict(event="chunk", chunk=self.index, kind=self.kind,
                      first_block=self.start, end_block=self.end, file_header=self.header,
                      file_payload=self.payload, payload_bytes=self.payload_size)
        if self.kind == "FILL":
            record["pattern_hex"] = self.word.hex()
        if self.kind == "CRC32":
            record["expected_crc32"] = f"{int.from_bytes(self.word, 'little'):08x}"
        return record


class Image:
    def __init__(self, source):
        self.source = source
        self.size = source.seek(0, os.SEEK_END)
        (magic, major, self.minor, self.file_header, self.chunk_header, self.block_size,
         self.blocks, self.chunk_count, self.checksum) = HEADER.unpack(exact(source, 0, HEADER.size))
        if magic != 0xED26FF3A:
            raise at(0, "unrecognized sparse magic")
        if major != 1:
            raise at(4, f"unsupported major version {major}")
        if self.file_header < HEADER.size:
            raise at(8, "short declared file header")
        if self.file_header > self.size:
            raise at(self.size, "EOF inside extended file header")
        if self.chunk_header < CHUNK.size:
            raise at(10, "short declared chunk header")
        if not self.block_size or self.block_size % 4:
            raise at(12, "block size must be a positive multiple of four")

    @property
    def logical_size(self):
        return self.blocks * self.block_size

    def records(self):
        """Yield metadata with O(1) space. Exhaustion validates totals and EOF."""
        offset = self.file_header
        block = 0
        for index in range(self.chunk_count):
            code, _, blocks, total = CHUNK.unpack(exact(self.source, offset, CHUNK.size))
            kind = KINDS.get(code)
            if kind is None:
                raise at(offset, f"chunk {index}: unknown type 0x{code:04x}")
            if kind == "CRC32" and blocks:
                raise at(offset + 4, f"chunk {index}: CRC32 must cover zero new blocks")
            if block + blocks > self.blocks:
                raise at(offset + 4, f"chunk {index} exceeds declared logical length")
            payload = offset + self.chunk_header
            expected = blocks * self.block_size if kind == "RAW" else 0
            if kind in ("FILL", "CRC32"):
                expected = 4
            if total != self.chunk_header + expected:
                raise at(offset + 8, f"chunk {index}: {kind} total {total}, expected "
                         f"{self.chunk_header + expected}")
            if offset + total > self.size:
                raise at(self.size, f"EOF inside chunk {index} (header at 0x{offset:x})")
            word = exact(self.source, payload, 4) if kind in ("FILL", "CRC32") else b""
            yield Extent(index, kind, block, blocks, offset, payload, expected, word)
            offset += total
            block += blocks
        if block != self.blocks:
            raise at(16, f"declares {self.blocks} blocks but chunks cover {block}")
        if offset != self.size:
            raise at(offset, f"{self.size - offset} trailing bytes after declared chunks")

    def intersect(self, start, end):
        for chunk in self.records():
            low = max(start, chunk.start * self.block_size)
            high = min(end, chunk.end * self.block_size)
            if low < high:
                yield chunk, low, high

    def buffers(self, chunk, start, length):
        """start is relative to chunk start, including the phase of a FILL."""
        if chunk.kind == "RAW":
            while length:
                data = exact(self.source, chunk.payload + start, min(WINDOW, length))
                yield data
                start += len(data)
                length -= len(data)
        else:
            pattern = chunk.word if chunk.kind == "FILL" else bytes(4)
            phase = start % 4
            word = pattern[phase:] + pattern[:phase]
            buffer = word * (WINDOW // 4)
            while length:
                take = min(WINDOW, length)
                yield buffer[:take]
                length -= take


def number(text):
    try:
        result = int(text, 16) if text.lower().startswith("0x") else int(text, 10)
    except ValueError as error:
        raise argparse.ArgumentTypeError("expected decimal or 0x-prefixed hex integer") from error
    if result < 0:
        raise argparse.ArgumentTypeError("expected a nonnegative integer")
    return result


def emit(record, args):
    if args.json:
        print(json.dumps(record, ensure_ascii=True, separators=(",", ":")))
    else:
        print("  ".join(f"{key}={value}" for key, value in record.items()))


def checked_range(start, length, limit, unit):
    end = start + length
    if start > limit or end > limit:
        raise AuditError(f"{unit} range [{start},{end}) exceeds image length {limit}")
    return end


def show_map(image, args):
    if args.action == "map":
        emit(dict(event="image", version=f"1.{image.minor}", block_size=image.block_size,
                  blocks=image.blocks, chunks=image.chunk_count, physical_bytes=image.size,
                  logical_bytes=image.logical_size, file_header_bytes=image.file_header,
                  chunk_header_bytes=image.chunk_header), args)
    else:
        end = checked_range(args.block, args.count, image.blocks, "block")
    for row in image.records():
        record = row.record()
        if args.action == "locate":
            start = max(args.block, row.start)
            stop = min(end, row.end)
            if start >= stop:
                continue
            record.update(match_first_block=start, match_end_block=stop)
            if row.kind == "RAW":
                record["match_file_offset"] = row.payload + (start - row.start) * image.block_size
        emit(record, args)


def read_slice(image, args, output):
    end = checked_range(args.offset, args.length, image.logical_size, "byte")
    if args.length > args.max_bytes:
        raise AuditError(f"read exceeds --max-bytes {args.max_bytes}")
    # Preflight the entire image and every overlapped hole before writing binary output.
    for chunk, low, high in image.intersect(args.offset, end):
        if chunk.kind == "DONT_CARE" and args.holes != "zero":
            raise at(chunk.header, f"chunk {chunk.index}: undefined logical bytes "
                     f"[{low},{high}); select --holes zero to synthesize")
    for chunk, low, high in image.intersect(args.offset, end):
        for data in image.buffers(chunk, low - chunk.start * image.block_size, high - low):
            output.write(data)


def verify(image, args):
    crc = 0
    checks = errors = 0
    coverage = None

    def check(scope, offset, expected, end):
        nonlocal checks, errors, coverage
        checks += 1
        good = expected == crc
        errors += int(not good)
        coverage = end
        emit(dict(event="checksum", scope=scope, file_offset=offset, end_block=end,
                  expected=f"{expected:08x}", computed=f"{crc:08x}",
                  status="match" if good else "mismatch"), args)

    for row in image.records():
        if row.kind == "CRC32":
            check(f"chunk-{row.index}", row.payload, int.from_bytes(row.word, "little"), row.start)
        elif row.kind in ("FILL", "DONT_CARE"):
            word = row.word if row.kind == "FILL" else bytes(4)
            crc = append_words(crc, word, row.blocks * (image.block_size // 4))
        else:
            for data in image.buffers(row, 0, row.blocks * image.block_size):
                crc = zlib.crc32(data, crc)
    if image.checksum:
        check("header", 24, image.checksum, image.blocks)
    full = coverage == image.blocks
    state = "full" if full else ("prefix" if checks else "none")
    emit(dict(event="result", zero_view_crc32=f"{crc:08x}", checksum_coverage=state,
              checked=checks, mismatches=errors, last_checked_end_block=coverage), args)
    return int(bool(errors or (args.require_full and not full)))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for action, helptext in [
        ("map", "list chunks, logical intervals, and container offsets"),
        ("locate", "look up the source of logical blocks"),
        ("read", "write a logical byte interval to stdout"),
        ("verify", "check cumulative CRC32 checkpoints and optional header checksum"),
    ]:
        sub = commands.add_parser(action, help=helptext)
        sub.add_argument("image")
        if action != "read":
            sub.add_argument("--json", action="store_true", help="emit JSON Lines")
        if action == "locate":
            sub.add_argument("block", type=number)
            sub.add_argument("--count", type=number, default=1)
        if action == "read":
            sub.add_argument("offset", type=number)
            sub.add_argument("length", type=number)
            sub.add_argument("--holes", choices=("error", "zero"), default="error")
            sub.add_argument("--max-bytes", type=number, default=16 * 1024 * 1024)
        if action == "verify":
            sub.add_argument("--require-full", action="store_true",
                             help="fail when no stored checksum covers the entire image")
    args = parser.parse_args(argv)
    try:
        with open(args.image, "rb", opener=lambda path, flags: os.open(
                path, flags | getattr(os, "O_NONBLOCK", 0))) as source:
            if not stat.S_ISREG(os.fstat(source.fileno()).st_mode):
                raise AuditError("input must be a regular image file")
            image = Image(source)
            # A bad late record invalidates the audit, including an early lookup.
            # Validate metadata once before printing any machine-consumable record.
            if args.action != "read":
                for _ in image.records():
                    pass
            if args.action in ("map", "locate"):
                show_map(image, args)
            elif args.action == "read":
                read_slice(image, args, sys.stdout.buffer)
            else:
                return verify(image, args)
        return 0
    except (AuditError, OSError) as error:
        print(f"sparsemap: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
