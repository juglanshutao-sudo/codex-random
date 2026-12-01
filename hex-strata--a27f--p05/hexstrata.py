#!/usr/bin/env python3
"""Audit and extract byte-addressed Intel HEX archives. Python 3.10+."""
import argparse
import binascii
from collections import Counter
from dataclasses import dataclass
import hashlib
from itertools import groupby
import json
import os
from pathlib import Path
import shutil
import stat
import sys
import tempfile
import zipfile
import zlib


ADDRESS_END = 1 << 32
MAX_EXPORT = 64 << 20
MAX_TEXT = 64 << 20
MAX_LINES = 250_000
MAX_FILES = 128
BLOCK = 65536


class HexError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class Part:
    start: int
    data: bytes
    file_id: int
    line: int
    skip: int

    @property
    def end(self):
        return self.start + len(self.data)

    def value(self, address):
        return self.data[address - self.start]

    def origin(self, address):
        return [self.file_id, self.line, self.skip + address - self.start]


def split_data(base, mode, offset, data, file_id, line):
    # A single physical record may wrap after its first bytes.
    start = base + offset
    until_wrap = (65536 - offset) if mode == 2 else (ADDRESS_END - start)
    if data:
        yield Part(start, data[:until_wrap], file_id, line, 0)
    if len(data) > until_wrap:
        yield Part(base if mode == 2 else 0, data[until_wrap:], file_id, line, until_wrap)


def decode(line):
    if not line.startswith(b':'):
        raise HexError("invalid syntax: expected ':'")
    try:
        raw = binascii.unhexlify(line[1:])
    except (ValueError, binascii.Error) as exc:
        raise HexError("invalid syntax: expected pairs of hex digits") from exc
    if len(raw) < 5 or raw[0] + 5 != len(raw):
        raise HexError("incorrect record length")
    if sum(raw) % 256:
        raise HexError("bad checksum")
    offset = int.from_bytes(raw[1:3], 'big')
    kind = raw[3]
    if kind > 5:
        raise HexError(f"unknown record type {kind:02X}")
    if kind:
        if offset:
            raise HexError("control record offset must be zero")
        if raw[0] != {1:0, 2:2, 3:4, 4:2, 5:4}[kind]:
            raise HexError("incorrect control record length")
    return kind, offset, raw[4:-1]


def read_inputs(paths):
    if len(paths) > MAX_FILES:
        raise HexError(f"input limit is {MAX_FILES} files")
    parts, sources, entries = [], [], []
    text_size = line_count = 0
    for file_id, path in enumerate(paths):
        if not stat.S_ISREG(path.stat().st_mode):
            raise HexError(f"{path}: expected a regular file")
        base, mode, eof, line_number = 0, 4, False, 0
        digest = hashlib.sha256()
        with path.open('rb') as stream:
            while raw := stream.readline(525):
                line_number += 1
                text_size += len(raw)
                line_count += 1
                if text_size > MAX_TEXT or line_count > MAX_LINES:
                    raise HexError("aggregate input limit exceeded")
                digest.update(raw)
                line = raw.removesuffix(b'\n').removesuffix(b'\r')
                if not line:
                    continue
                try:
                    if len(line) > 521:
                        raise HexError("record too long")
                    if eof:
                        raise HexError("record after EOF")
                    kind, offset, data = decode(line)
                except HexError as exc:
                    raise HexError(f"{path}:{line_number}: {exc}") from exc
                if kind == 0:
                    parts.extend(split_data(base, mode, offset, data, file_id, line_number))
                elif kind == 1:
                    eof = True
                elif kind in (2, 4):
                    mode = kind
                    base = int.from_bytes(data, 'big') << (4 if mode == 2 else 16)
                else:
                    entries.append(dict(type="entry", file=file_id, line=line_number,
                                        kind=f"{kind:02x}", data=data.hex()))
        if not eof:
            raise HexError(f"{path}: missing EOF")
        sources.append(dict(type="source", file=file_id, name=path.name, sha256=digest.hexdigest()))
    return parts, sources, entries


def blocks(parts, lo, hi):
    """Visit changes in contributor set; each hole takes one span, any size."""
    events = []
    for index, part in enumerate(parts):
        left, right = max(part.start, lo), min(part.end, hi)
        if left < right:
            events.extend(((left, 1, index), (right, 0, index)))
    events.sort()
    active = set()
    position = lo
    for address, group in groupby(events, lambda e: e[0]):
        if position < address:
            yield position, address, [parts[i] for i in sorted(active)]
        for _, adding, index in group:
            if adding:
                active.add(index)
            else:
                active.remove(index)
        position = address
    if position < hi:
        yield position, hi, []


def spans(start, end, active):
    if not active or len(active) == 1:
        yield start, end, "single" if active else "hole"
        return

    def same(address):
        byte = active[0].value(address)
        return all(part.value(address) == byte for part in active[1:])

    for identical, addresses in groupby(range(start, end), same):
        left = next(addresses)
        right = left
        for right in addresses:
            pass
        yield left, right + 1, "agree" if identical else "conflict"


def audit(parts, sources, entries, lo, hi, policy, fill, emit, image=None):
    emit(dict(type="header", format="hex-strata/1", start=lo, end=hi, policy=policy, fill=fill))
    for row in sources:
        emit(row)
    for row in entries:
        emit(row)
    counts = Counter(dict.fromkeys(("single","agree","conflict","hole"), 0))
    digest = hashlib.sha256()
    padding = bytes([fill]) * BLOCK
    for start, end, active in blocks(parts, lo, hi):
        for left, right, state in spans(start, end, active):
            count = right - left
            counts[state] += count
            winner = None
            if active and (state != "conflict" or policy != "error"):
                winner = len(active) - 1 if policy == "last" else 0
            if image and state == "conflict" and winner is None:
                raise HexError(f"conflict at 0x{left:08X}; inspect the offers or select a policy")
            emit(dict(type="range", start=left, end=right, state=state,
                      origins=[part.origin(left) for part in active], winner=winner))
            if state == "conflict":
                for address in range(left, right):
                    offers = [part.origin(address) + [part.value(address)] for part in active]
                    emit(dict(type="conflict", address=address, offers=offers, winner=winner))
            if image and active:
                part = active[winner]
                output = part.data[left-part.start:right-part.start]
                image.write(output)
                digest.update(output)
            elif image:
                for pos in range(left, right, BLOCK):
                    output = padding[:min(BLOCK, right-pos)]
                    image.write(output)
                    digest.update(output)
    summary = dict(type="summary", counts=counts)
    if image:
        summary["image_sha256"] = digest.hexdigest()
    emit(summary)


def jsonline(row):
    return json.dumps(row, separators=(',', ':'), ensure_ascii=True) + '\n'


def write_bundle(path, inputs, lo, hi, policy, fill):
    if path.exists():
        raise HexError(f"output already exists: {path}")
    # Stage files beside destination. Link publication is atomic and never clobbers
    # another writer. A ZIP has one open member at a time, so spool its image.
    with tempfile.TemporaryDirectory(prefix=".hexstrata-", dir=path.parent) as d:
        tmp = Path(d)
        package = tmp / 'bundle'
        image_path = tmp / 'image.bin'
        with zipfile.ZipFile(package, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
            with archive.open("audit.jsonl","w",force_zip64=True) as report, image_path.open('wb') as image:
                def emit(row):
                    report.write(jsonline(row).encode('ascii'))
                audit(*inputs, lo, hi, policy, fill, emit, image)
            with image_path.open('rb') as data, archive.open("image.bin","w",force_zip64=True) as member:
                shutil.copyfileobj(data, member, length=BLOCK)
        os.link(package, path)


class CheckedZipReader:
    """Cap central-directory reads before ZipFile materializes its entry table."""
    def __init__(self, stream):
        self.stream = stream
        self.opening = True
        self.name = stream.name

    def read(self, size=-1):
        if self.opening:
            requested = size if size >= 0 else os.fstat(self.stream.fileno()).st_size - self.tell()
            if requested > 70 * 1024:
                raise HexError("oversized ZIP directory")
        return self.stream.read(size)

    def seek(self, offset, whence=0):
        return self.stream.seek(offset, whence)

    def tell(self):
        return self.stream.tell()

    def seekable(self):
        return self.stream.seekable()


class ImageCheck:
    def __init__(self, stream):
        self.stream = stream
        self.offset = 0

    def write(self, expected):
        actual = self.stream.read(len(expected))
        if actual != expected:
            raise HexError(f"image differs in block at image offset {self.offset}")
        self.offset += len(expected)


def verify_bundle(path, paths):
    if not stat.S_ISREG(path.stat().st_mode):
        raise HexError("archive must be a regular file")
    with path.open('rb') as stream:
        reader = CheckedZipReader(stream)
        with zipfile.ZipFile(reader) as archive:
            reader.opening = False
            if sorted(archive.namelist()) != ["audit.jsonl","image.bin"]:
                raise HexError("expected exactly one audit.jsonl and one image.bin")
            for info in archive.infolist():
                if info.flag_bits & 1 or info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
                    raise HexError("expected unencrypted stored or DEFLATE members")
            with archive.open("audit.jsonl") as log, archive.open("image.bin") as image:
                first = log.readline(2049)
                if len(first) > 2048:
                    raise HexError("oversized audit header")
                try:
                    header = json.loads(first)
                    lo, hi, policy, fill = (header[k] for k in ("start","end","policy","fill"))
                except (TypeError, KeyError, ValueError, RecursionError) as exc:
                    raise HexError("invalid audit header") from exc
                if (type(lo) is not int or type(hi) is not int or type(fill) is not int
                        or not 0 <= lo < hi <= ADDRESS_END or hi-lo > MAX_EXPORT
                        or not 0 <= fill <= 255 or policy not in ("error","first","last")):
                    raise HexError("invalid window, fill or policy in header")
                if archive.getinfo("image.bin").file_size != hi-lo:
                    raise HexError("image length differs from declared window")
                pending = [first]
                def compare(row):
                    expected = jsonline(row).encode('ascii')
                    actual = pending.pop() if pending else log.readline(len(expected)+1)
                    if actual != expected:
                        raise HexError(f"audit differs at {row['type']} record")
                audit(*read_inputs(paths), lo, hi, policy, fill, compare, ImageCheck(image))
                if log.read(1) or image.read(1):
                    raise HexError("trailing bytes in package")
    return dict(verified=True, start=lo, end=hi, size=hi-lo, sources=len(paths))


def number(s):
    try:
        return int(s, 16 if s.lower().startswith('0x') else 10)
    except ValueError as exc:
        raise argparse.ArgumentTypeError('expected decimal or 0x-prefixed hex') from exc


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, helptext in [("inspect", "print sparse JSON Lines audit"), ("export", "create a new audit ZIP")]:
        p = commands.add_parser(name, help=helptext)
        p.add_argument("files", type=Path, nargs="+", help="Intel HEX inputs in precedence order")
        p.add_argument("--start", type=number, required=name == "export", help="inclusive byte address")
        p.add_argument("--end", type=number, required=name == "export", help="exclusive byte address")
        p.add_argument("--policy", choices=("error","first","last"), default="error")
        if name == "export":
            p.add_argument("--output", type=Path, required=True, help="new ZIP file")
            p.add_argument("--fill", type=number, default=255, help="hole byte (default 0xff)")
    verify = commands.add_parser("verify", help="replay an archive from the original inputs")
    verify.add_argument("archive", type=Path)
    verify.add_argument("files", type=Path, nargs="+", help="original inputs in the same order")
    args = parser.parse_args(argv)
    try:
        if args.command == "verify":
            print(jsonline(verify_bundle(args.archive, args.files)), end="")
            return 0
        lo, hi = args.start, args.end
        if (lo is None) != (hi is None):
            raise HexError("supply both --start and --end")
        if lo is not None and not (0 <= lo < hi <= ADDRESS_END):
            raise HexError("window must satisfy 0 <= start < end <= 0x100000000")
        if args.command == 'export':
            if hi - lo > MAX_EXPORT:
                raise HexError("export exceeds the 64 MiB window limit")
            if not 0 <= args.fill <= 255:
                raise HexError("fill must be a byte (0..255)")
        inputs = read_inputs(args.files)
        if args.command == 'export':
            write_bundle(args.output, inputs, lo, hi, args.policy, args.fill)
            print(args.output)
        else:
            if lo is None:
                lo = min((p.start for p in inputs[0]), default=0)
                hi = max((p.end for p in inputs[0]), default=0)
            audit(*inputs, lo, hi, args.policy, 255, lambda row: sys.stdout.write(jsonline(row)))
        return 0
    except (HexError, OSError, zipfile.BadZipFile, EOFError, zlib.error, UnicodeError, NotImplementedError) as exc:
        print(f"hexstrata: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
