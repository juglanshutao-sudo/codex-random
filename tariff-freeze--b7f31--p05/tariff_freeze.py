#!/usr/bin/env python3
"""Attribute differences between two release tarballs, without unpacking them."""
import argparse
from bisect import bisect_left
import bz2
from collections import Counter, defaultdict, deque
from contextlib import ExitStack
from dataclasses import dataclass
import gzip
import hashlib
import json
import lzma
import os
import re
from pathlib import Path
import sys
import tarfile
import zlib


CHUNK = 1024 * 1024
VERSION = "3.0.0"
TYPES = {
    tarfile.REGTYPE: "file", tarfile.AREGTYPE: "file", tarfile.CONTTYPE: "contiguous",
    tarfile.SYMTYPE: "symlink", tarfile.LNKTYPE: "hardlink", tarfile.DIRTYPE: "directory",
    tarfile.FIFOTYPE: "fifo", tarfile.CHRTYPE: "char-device", tarfile.BLKTYPE: "block-device",
    tarfile.GNUTYPE_SPARSE: "sparse-file",
}
GROUPS = {
    "type": "type", "size": "payload", "sha256": "payload",
    "link": "link", "uid": "owner", "gid": "owner", "uname": "owner", "gname": "owner",
    "mode": "mode", "mtime": "time", "pax": "pax", "device": "device",
}


class InputError(ValueError):
    pass


def digest(stream):
    h = hashlib.sha256()
    while part := stream.read(CHUNK):
        h.update(part)
    return h.hexdigest()


def packed(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


@dataclass
class Entry:
    path: str
    occurrence: int
    index: int
    fields: dict
    time_spelling: str = ""

    def location(self):
        return {"occurrence": self.occurrence, "index": self.index}


@dataclass
class Snapshot:
    label: str
    entries: list
    codec: str
    sha256: str
    tar_sha256: str
    gzip_header: dict

    def description(self):
        return {"name": self.label, "members": len(self.entries),
                "compression": self.codec, "sha256": self.sha256,
                "tar_sha256": self.tar_sha256, "first_gzip_header": self.gzip_header}


def canonical_time(value):
    """Canonical decimal seconds, without float conversion or a precision context."""
    if not re.fullmatch(r"[+-]?[0-9]+(?:\.[0-9]+)?", value):
        raise InputError(f"invalid PAX mtime {value!r}")
    whole, _, fraction = value.lstrip("+-").partition(".")
    number = (whole.lstrip("0") or "0") + (("." + fraction.rstrip("0")) if fraction.rstrip("0") else "")
    return "-" + number if value.startswith("-") and number != "0" else number


def multistream_chunks(raw, codec):
    """bz2/lzma file objects can silently ignore garbage after a valid stream."""
    decoder = None
    pending = b""
    padding = 0
    while True:
        if not pending and (decoder is None or decoder.needs_input):
            pending = raw.read(CHUNK)
            if not pending:
                if decoder is not None:
                    raise InputError(f"unfinished {codec} stream")
                if padding % 4:
                    raise InputError("xz padding is not a multiple of four bytes")
                return
        if decoder is None:
            if codec == "xz":
                trimmed = pending.lstrip(b"\0")
                padding += len(pending) - len(trimmed)
                pending = trimmed
                if not pending:
                    continue
                if padding % 4:
                    raise InputError("invalid xz padding between streams")
                padding = 0
            decoder = lzma.LZMADecompressor(format=lzma.FORMAT_XZ) if codec == "xz" else bz2.BZ2Decompressor()
        yield decoder.decompress(pending, max_length=CHUNK)
        pending = b""
        if decoder.eof:
            pending = decoder.unused_data
            decoder = None


class DigestReader:
    def __init__(self, stream):
        self.stream = stream
        self.sha = hashlib.sha256()

    def read(self, size=-1):
        data = self.stream.read(size)
        self.sha.update(data)
        return data


class ChunkReader:
    """Adapt bounded decoder output to tarfile's forward-only reader."""

    def __init__(self, chunks):
        self.chunks = iter(chunks)
        self.buffer = memoryview(b"")

    def read(self, size):
        result = bytearray()
        while len(result) < size:
            if not self.buffer:
                part = next(self.chunks, None)
                if part is None:
                    break
                self.buffer = memoryview(part)
            n = min(len(self.buffer), size - len(result))
            result.extend(self.buffer[:n])
            self.buffer = self.buffer[n:]
        return bytes(result)


class CheckedInfo(tarfile.TarInfo):
    @classmethod
    def fromtarfile(cls, archive):
        try:
            return super().fromtarfile(archive)
        except tarfile.EOFHeaderError:
            raise
        except tarfile.HeaderError as exc:
            raise InputError(f"invalid tar header at byte {archive.offset}: {exc}") from exc


def get_fields(archive, member):
    kind = TYPES.get(member.type)
    if kind is None:
        raise InputError(f"unsupported member type {member.type!r}")
    pax = member.pax_headers.copy()
    # Preserve the exact PAX time. A float rounds nanoseconds at modern Unix epochs.
    mtime = pax.pop("mtime", str(member.mtime))
    result = {"type": kind, "mode": format(member.mode, "04o"), "uid": member.uid,
              "gid": member.gid, "uname": member.uname, "gname": member.gname,
              "mtime": canonical_time(mtime), "pax": pax}
    if member.isreg():
        if member.size < 0:
            raise InputError("negative member size")
        with archive.extractfile(member) as payload:
            result.update(size=member.size, sha256=digest(payload))
    elif member.issym() or member.islnk():
        result["link"] = member.linkname
    elif member.isdev() and not member.isfifo():
        result["device"] = [member.devmajor, member.devminor]
    return result


def snapshot(path):
    with ExitStack() as stack:
        source = stack.enter_context(Path(path).open("rb"))
        magic = source.peek(10)[:10]
        wire = DigestReader(source)
        codec, decoded, gzip_header = "tar", wire, {}
        if magic.startswith(b"\x1f\x8b"):
            codec = "gzip"
            decoded = stack.enter_context(gzip.open(wire, "rb"))
            if len(magic) == 10:
                gzip_header = {"flags": magic[3], "mtime": int.from_bytes(magic[4:8], "little"),
                               "xfl": magic[8], "os": magic[9]}
        elif magic.startswith(b"BZh") or magic.startswith(b"\xfd7zXZ\x00"):
            codec = "bzip2" if magic.startswith(b"BZh") else "xz"
            decoded = ChunkReader(multistream_chunks(wire, codec))
        tar_bytes = wire if codec == "tar" else DigestReader(decoded)
        entries = []
        occurrences = Counter()
        with tarfile.open(fileobj=tar_bytes, mode="r|", tarinfo=CheckedInfo) as archive:
            for member in archive:
                occurrences[member.name] += 1
                entries.append(Entry(member.name, occurrences[member.name], len(entries) + 1,
                                     get_fields(archive, member),
                                     member.pax_headers.get("mtime", str(member.mtime))))
            # CheckedInfo has confirmed the first zero header. Read the rest via
            # tarfile's buffered stream so codec trailers and padding are verified.
            if archive.fileobj.read(512) != bytes(512):
                raise InputError("missing second tar end block")
            while part := archive.fileobj.read(CHUNK):
                if part.strip(b"\0"):
                    raise InputError("non-zero data after tar end marker")
    return Snapshot(os.fspath(path), entries, codec, wire.sha.hexdigest(),
                    tar_bytes.sha.hexdigest(), gzip_header)


def same_file_key(member):
    fields = member.fields
    return packed([fields.get(k) for k in ("type", "size", "sha256", "link", "device")])


def match_group(left, right):
    pairs = []
    for basis, key in (("fields", lambda e: packed(e.fields)),
                       ("content", same_file_key)):
        slots = defaultdict(deque)
        for entry in right:
            slots[key(entry)].append(entry)
        unmatched = []
        used = set()
        for entry in left:
            candidates = slots[key(entry)]
            if candidates:
                partner = candidates.popleft()
                used.add(partner.index)
                pairs.append((entry, partner, basis))
            else:
                unmatched.append(entry)
        left, right = unmatched, [e for e in right if e.index not in used]
    count = min(len(left), len(right))
    pairs.extend((a, b, "occurrence") for a, b in zip(left, right))
    return pairs, left[count:], right[count:]


def order_witness(pairs):
    """Return one minimum move set on the common sequence; insertions do not count."""
    tails, ends, parent = [], [], []
    for i, (_, right, _) in enumerate(pairs):
        rank = bisect_left(tails, right.index)
        parent.append(ends[rank - 1] if rank else -1)
        if rank < len(tails):
            tails[rank], ends[rank] = right.index, i
        else:
            tails.append(right.index)
            ends.append(i)
    stationary = set()
    cursor = ends[-1] if ends else -1
    while cursor >= 0:
        stationary.add(cursor)
        cursor = parent[cursor]
    return [dict(path=a.path, left=a.location(), right=b.location())
            for i, (a, b, _) in enumerate(pairs) if i not in stationary]


def compare(left, right):
    groups = defaultdict(lambda: ([], []))
    for side, snap in enumerate((left, right)):
        for entry in snap.entries:
            groups[entry.path][side].append(entry)
    changes, pairs, time_spellings = [], [], []
    counts = Counter()
    for path in sorted(groups):
        matches, deleted, added = match_group(*groups[path])
        pairs.extend(matches)
        for kind, entries, side in (("removed", deleted, "left"), ("added", added, "right")):
            for entry in entries:
                changes.append({"path": path, "kind": kind, side: entry.location(), "fields": entry.fields})
                counts[kind] += 1
        for a, b, basis in matches:
            if a.fields["mtime"] == b.fields["mtime"] and a.time_spelling != b.time_spelling:
                time_spellings.append({"path": path, "left": a.location(), "right": b.location(),
                                       "spellings": [a.time_spelling, b.time_spelling]})
            delta = {k: [a.fields.get(k), b.fields.get(k)] for k in GROUPS
                     if a.fields.get(k) != b.fields.get(k)}
            if delta:
                categories = sorted({GROUPS[k] for k in delta})
                counts.update(categories)
                changes.append({"path": path, "kind": "changed", "pairing": basis,
                                "left": a.location(), "right": b.location(),
                                "categories": categories, "delta": delta})
    pairs.sort(key=lambda pair: pair[0].index)
    moves = order_witness(pairs)
    if moves:
        counts["order"] = len(moves)
    byte_equal = left.sha256 == right.sha256
    if byte_equal:
        verdict = "identical"
    elif changes or moves:
        verdict = "member-differences"
    else:
        verdict = "representation-only"
    tar_equal = left.tar_sha256 == right.tar_sha256
    if byte_equal:
        layer = "identical"
    elif tar_equal:
        layer = "compression-only"
    elif not changes and not moves:
        layer = "tar-encoding"
    else:
        layer = "members"
    gzip_delta = {}
    if left.codec == right.codec == "gzip":
        gzip_delta = {k: [v, right.gzip_header[k]] for k, v in left.gzip_header.items()
                      if right.gzip_header[k] != v}
    attribution = {"deepest_difference": layer, "tar_bytes_equal": tar_equal,
                   "first_gzip_header_delta": gzip_delta}
    return {"schema": "tariff-freeze/1", "attribution": attribution, "verdict": verdict, "left": left.description(),
            "right": right.description(), "counts": dict(sorted(counts.items())),
            "changes": changes, "equal_time_spellings": time_spellings, "order": {"minimum_moves": len(moves), "witness": moves}}


def render(report):
    left, right = report["left"], report["right"]
    lines = [report["verdict"], f"  A {packed(left['name'])}  {left['members']} members  {left['sha256']}",
             f"  B {packed(right['name'])}  {right['members']} members  {right['sha256']}"]
    for item in report["changes"]:
        path = packed(item["path"])
        if item["kind"] != "changed":
            side = "left" if item["kind"] == "removed" else "right"
            lines.append(f"{item['kind']:>8} {path} #{item[side]['occurrence']}")
        else:
            lines.append(f" changed {path} #{item['left']['occurrence']} -> #{item['right']['occurrence']}")
            for key, (before, after) in item["delta"].items():
                lines.append(f"         {key}: {packed(before)} -> {packed(after)}")
    for item in report["equal_time_spellings"]:
        lines.append(f"  header {packed(item['path'])} equivalent mtime spellings {packed(item['spellings'])}")
    for m in report["order"]["witness"]:
        lines.append(f"   order {packed(m['path'])} A[{m['left']['index']}] -> B[{m['right']['index']}]")
    level = report["attribution"]["deepest_difference"]
    if level == "compression-only":
        lines.append(f"  Compression only: identical decoded tar SHA-256 {left['tar_sha256']}")
    elif level == "tar-encoding":
        lines.append("  Tar encoding differs: decoded tar SHA-256 differs; compared members and order match.")
    for field, (before, after) in report["attribution"]["first_gzip_header_delta"].items():
        lines.append(f"    gzip first header {field}: {before} -> {after}")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("left", help="first release archive")
    parser.add_argument("right", help="second release archive")
    parser.add_argument("--json", action="store_true", help="emit a machine-readable report on stdout")
    parser.add_argument("--version", action="version", version=VERSION)
    args = parser.parse_args(argv)
    try:
        snaps = []
        for path in (args.left, args.right):
            try:
                snaps.append(snapshot(path))
            except (OSError, tarfile.TarError, ValueError, EOFError, lzma.LZMAError, zlib.error) as exc:
                raise InputError(f"{path!r}: {exc}") from exc
        report = compare(*snaps)
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else render(report))
    except InputError as exc:
        print(f"tariff-freeze: {exc}", file=sys.stderr)
        return 2
    return int(report["verdict"] != "identical")


if __name__ == "__main__":
    sys.exit(main())
