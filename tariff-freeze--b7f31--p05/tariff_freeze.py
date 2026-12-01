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
from pathlib import Path
import sys
import tarfile


CHUNK = 1024 * 1024
VERSION = "1.0.0"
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

    def location(self):
        return {"occurrence": self.occurrence, "index": self.index}


@dataclass
class Snapshot:
    label: str
    entries: list
    codec: str
    sha256: str

    def description(self):
        return {"name": self.label, "members": len(self.entries),
                "compression": self.codec, "sha256": self.sha256}


def get_fields(archive, member):
    kind = TYPES.get(member.type)
    if kind is None:
        raise InputError(f"unsupported member type {member.type!r}")
    pax = member.pax_headers.copy()
    # Preserve the exact PAX time. A float rounds nanoseconds at modern Unix epochs.
    mtime = pax.pop("mtime", str(member.mtime))
    result = {"type": kind, "mode": format(member.mode, "04o"), "uid": member.uid,
              "gid": member.gid, "uname": member.uname, "gname": member.gname,
              "mtime": mtime, "pax": pax}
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
        raw = stack.enter_context(Path(path).open("rb"))
        magic = raw.read(6)
        raw.seek(0)
        sha = digest(raw)
        raw.seek(0)
        codec, decoded = "tar", raw
        for signature, name, opener in ((b"\x1f\x8b", "gzip", gzip.open),
                                        (b"BZh", "bzip2", bz2.open),
                                        (b"\xfd7zXZ\x00", "xz", lzma.open)):
            if magic.startswith(signature):
                codec, decoded = name, stack.enter_context(opener(raw, "rb"))
                break
        entries = []
        occurrences = Counter()
        with tarfile.open(fileobj=decoded, mode="r:") as archive:
            for member in archive:
                occurrences[member.name] += 1
                entries.append(Entry(member.name, occurrences[member.name], len(entries) + 1,
                                     get_fields(archive, member)))
            # tarfile treats certain malformed intermediate headers as EOF. Require a
            # complete end marker and check the rest, including a compressed trailer.
            decoded.seek(archive.offset)
            if decoded.read(1024) != bytes(1024):
                raise InputError("invalid tar end marker or damaged member header")
            while part := decoded.read(CHUNK):
                if part.strip(b"\0"):
                    raise InputError("non-zero data after tar end marker")
    return Snapshot(os.fspath(path), entries, codec, sha)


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
    changes, pairs = [], []
    counts = Counter()
    for path in sorted(groups):
        matches, deleted, added = match_group(*groups[path])
        pairs.extend(matches)
        for kind, entries, side in (("removed", deleted, "left"), ("added", added, "right")):
            for entry in entries:
                changes.append({"path": path, "kind": kind, side: entry.location(), "fields": entry.fields})
                counts[kind] += 1
        for a, b, basis in matches:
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
    return {"schema": "tariff-freeze/1", "verdict": verdict, "left": left.description(),
            "right": right.description(), "counts": dict(sorted(counts.items())),
            "changes": changes, "order": {"minimum_moves": len(moves), "witness": moves}}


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
    for m in report["order"]["witness"]:
        lines.append(f"   order {packed(m['path'])} A[{m['left']['index']}] -> B[{m['right']['index']}]")
    if report["verdict"] == "representation-only":
        lines.append("  Equal compared members and order; tar encoding or compression differs.")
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
            except (OSError, tarfile.TarError, ValueError, EOFError, lzma.LZMAError) as exc:
                raise InputError(f"{path!r}: {exc}") from exc
        report = compare(*snaps)
        print(json.dumps(report, indent=2, sort_keys=True) if args.json else render(report))
    except InputError as exc:
        print(f"tariff-freeze: {exc}", file=sys.stderr)
        return 2
    return int(report["verdict"] != "identical")


if __name__ == "__main__":
    sys.exit(main())
