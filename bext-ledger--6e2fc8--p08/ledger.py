#!/usr/bin/env python3
"""Read-only handoff inventory for integer PCM Broadcast WAVE."""
import argparse
from collections import Counter, defaultdict, deque
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import re
import struct
import sys

import core_catalog


IDENTITY = "originator_reference"
FORMAT = ("channels", "sample_rate", "bits_per_sample", "valid_bits", "channel_mask")
METADATA = ("description", "originator", "origination_date", "origination_time",
            "time_reference", "bext_version", "umid", "loudness_raw", "coding_history")
COLUMNS = ("path", IDENTITY, "pcm_sha256", "pcm_bytes", *FORMAT, *METADATA)
CHUNK = 1024 * 1024
PCM_GUID = bytes.fromhex("01000000 0000 1000 8000 00aa00389b71")


class Problem(ValueError):
    """File, catalog or handoff cannot be verified."""


def exact(stream, count):
    result = stream.read(count)
    if len(result) != count:
        raise Problem("unexpected end of file")
    return result


def ascii_field(data):
    try:
        return data.partition(b"\0")[0].decode("ascii")
    except UnicodeDecodeError as exc:
        raise Problem("non-ASCII BEXT text") from exc


def read_bext(stream, size):
    if not 602 <= size <= 602 + CHUNK:
        raise Problem("BEXT length outside supported range (602 bytes + up to 1 MiB history)")
    data = exact(stream, size)
    version = struct.unpack_from("<H", data, 346)[0]
    if version > 2:
        raise Problem(f"unsupported BEXT version {version}")
    return {
        "description": ascii_field(data[:256]), "originator": ascii_field(data[256:288]),
        IDENTITY: ascii_field(data[288:320]), "origination_date": ascii_field(data[320:330]),
        "origination_time": ascii_field(data[330:338]),
        "time_reference": str(struct.unpack_from("<Q", data, 338)[0]),
        "bext_version": str(version),
        "umid": data[348:412].hex() if version >= 1 and any(data[348:412]) else "",
        "loudness_raw": ",".join(map(str, struct.unpack_from("<5h", data, 412))) if version == 2 else "",
        "coding_history": ascii_field(data[602:]),
    }


def read_format(stream, size):
    if size < 16:
        raise Problem("short fmt chunk")
    head = exact(stream, min(size, 40))
    tag, channels, rate, byte_rate, align, bits = struct.unpack_from("<HHIIHH", head)
    valid_bits, channel_mask = bits, 0
    if tag == 0xfffe:
        if size < 40 or head[24:40] != PCM_GUID:
            raise Problem("expected extensible integer PCM")
        extra, valid_bits, channel_mask = struct.unpack_from("<HHI", head, 16)
        if extra < 22 or 18 + extra > size or not 1 <= valid_bits <= bits:
            raise Problem("invalid extensible PCM parameters")
        if channel_mask and channel_mask.bit_count() != channels:
            raise Problem("channel mask disagrees with channel count")
    elif tag != 1:
        raise Problem(f"unsupported WAVE format tag {tag} (expected integer PCM)")
    if not channels or not rate or bits not in (8, 16, 24, 32):
        raise Problem("invalid or unsupported PCM channel/rate/width")
    if align != channels * (bits // 8) or byte_rate != rate * align:
        raise Problem("inconsistent PCM block alignment or byte rate")
    return dict(zip(FORMAT, map(str, (channels, rate, bits, valid_bits, channel_mask)))), align


def read_ds64(stream, file_size):
    tag, length = struct.unpack("<4sI", exact(stream, 8))
    start = stream.tell()
    if tag != b"ds64" or length < 28 or start + length + length % 2 > file_size:
        raise Problem("RF64 requires a valid leading ds64 chunk")
    riff_size, data_size, _, count = struct.unpack("<QQQI", exact(stream, 28))
    if count * 12 > min(length - 28, CHUNK):
        raise Problem("invalid or oversized ds64 table")
    sizes = defaultdict(deque)
    for _ in range(count):
        name, size = struct.unpack("<4sQ", exact(stream, 12))
        if name == b"data":
            raise Problem("unexpected data entry in ds64 optional size table")
        sizes[name].append(size)
    stream.seek(start + length + length % 2)
    sizes[b"data"].append(data_size)
    return riff_size, sizes


def inspect(path):
    with path.open("rb") as stream:
        stat_before = os.fstat(stream.fileno())
        rid, size, wave = struct.unpack("<4sI4s", exact(stream, 12))
        if rid not in (b"RIFF", b"RF64") or wave != b"WAVE":
            raise Problem("expected little-endian RIFF or RF64 WAVE")
        sizes = {}
        if rid == b"RF64":
            riff_size, sizes = read_ds64(stream, stat_before.st_size)
            if size == 0xffffffff:
                size = riff_size
        end = 8 + size
        if end != stat_before.st_size or end < 12:
            raise Problem("RIFF size disagrees with file size")
        seen, row = set(), {}
        while stream.tell() < end:
            tag, length = struct.unpack("<4sI", exact(stream, 8))
            if rid == b"RF64":
                if tag == b"ds64":
                    raise Problem("duplicate ds64 chunk")
                if length == 0xffffffff:
                    if not sizes.get(tag):
                        raise Problem(f"no ds64 size for {tag!r}")
                    length = sizes[tag].popleft()
            next_chunk = stream.tell() + length + length % 2
            if next_chunk > end:
                raise Problem(f"chunk {tag!r} overruns RIFF boundary")
            if tag in (b"bext", b"fmt ", b"data"):
                if tag in seen:
                    raise Problem(f"duplicate {tag!r} chunk")
                seen.add(tag)
            if tag == b"bext":
                row.update(read_bext(stream, length))
            elif tag == b"fmt ":
                fmt, alignment = read_format(stream, length)
                row.update(fmt)
            elif tag == b"data":
                digest, remaining = hashlib.sha256(), length
                while remaining:
                    part = exact(stream, min(CHUNK, remaining))
                    digest.update(part)
                    remaining -= len(part)
                row.update(pcm_sha256=digest.hexdigest(), pcm_bytes=str(length))
            stream.seek(next_chunk)
        for tag in (b"bext", b"fmt ", b"data"):
            if tag not in seen:
                raise Problem(f"missing {tag!r} chunk")
        if int(row["pcm_bytes"]) % alignment:
            raise Problem("incomplete final PCM frame")
        stat_after = os.fstat(stream.fileno())
        if (stat_before.st_size, stat_before.st_mtime_ns) != (stat_after.st_size, stat_after.st_mtime_ns):
            raise Problem("file changed during scan")
        return row


def scan(root):
    if not root.is_dir():
        raise Problem(f"directory not found: {root}")
    rows, errors = [], []

    def walk_error(error):
        raise error

    for base, dirs, names in os.walk(root, onerror=walk_error):
        dirs.sort()
        for name in sorted(names):
            path = Path(base, name)
            if path.suffix.lower() not in (".bwf", ".wav"):
                continue
            label = path.relative_to(root).as_posix()
            try:
                if path.is_symlink() or not path.is_file():
                    raise Problem("expected regular, non-symlink file")
                rows.append({"path": label, **inspect(path)})
            except (OSError, Problem) as exc:
                errors.append({"path": label, "reason": str(exc)})
    return rows, errors


def catalog(path):
    csv.field_size_limit(CHUNK)
    with path.open(encoding="utf-8-sig", newline="") as source:
        table = csv.DictReader(source, strict=True)
        if sorted(table.fieldnames or []) != sorted(COLUMNS):
            raise Problem("catalog columns must match snapshot header")
        rows, paths = [], set()
        for row in table:
            if None in row or None in row.values():
                raise Problem(f"malformed CSV record ending at line {table.line_num}")
            if not row["path"] or row["path"] in paths:
                raise Problem(f"empty or duplicate catalog path at line {table.line_num}")
            paths.add(row["path"])
            if not row[IDENTITY].strip() or not re.fullmatch("[0-9a-fA-F]{64}", row["pcm_sha256"]):
                raise Problem(f"invalid catalog identity or SHA-256 at line {table.line_num}")
            row["pcm_sha256"] = row["pcm_sha256"].lower()
            rows.append(row)
        if not rows:
            raise Problem("catalog has no assets")
        return rows


def grouped(rows):
    result = defaultdict(list)
    for row in rows:
        result[row[IDENTITY]].append(row)
    return result


def snapshot(rows, errors):
    for identity, items in grouped(rows).items():
        if not identity.strip() or len(items) > 1:
            reason = "empty originator reference" if not identity.strip() else f"duplicate reference {identity!r}"
            errors.extend({"path": row["path"], "reason": reason} for row in items)
    if errors or not rows:
        raise Problem(json.dumps(errors or [{"reason": "no WAVE files"}], ensure_ascii=False))
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, COLUMNS)
    writer.writeheader()
    writer.writerows(sorted(rows, key=lambda row: row["path"]))
    sys.stdout.write(output.getvalue())


def compare(expected, found, errors, core=None):
    left, right = grouped(expected), grouped(found)
    results = []
    unknown = {error["path"]: error["reason"] for error in errors}
    for row in found:
        if not row[IDENTITY].strip():
            unknown[row["path"]] = "empty originator reference"
    for key in sorted(left.keys() | right.keys()):
        before, after = left[key], right[key]
        item = {"reference": key, "catalog_paths": sorted(x["path"] for x in before),
                "observed_paths": sorted(x["path"] for x in after)}
        if not key.strip():
            flags = ["unidentified"]
        elif len(before) > 1 or len(after) > 1:
            flags = ["duplicate_reference"]
        elif not after:
            if unknown:
                flags = ["unverified"]
                path = before[0]["path"]
                if path in unknown:
                    item["uncertainty"] = {"basis": "unknown_identity_at_catalog_path",
                                           "path": path, "reason": unknown[path]}
                else:
                    item["uncertainty"] = {"basis": "possible_unidentified_rename",
                                           "see": "unresolved_candidates"}
            else:
                flags = ["missing"]
        elif not before:
            flags = ["unexpected"]
        else:
            old, new = before[0], after[0]
            delta = {f: {"expected": old[f], "observed": new[f]} for f in COLUMNS if old[f] != new[f]}
            flags = []
            if "path" in delta:
                flags.append("renamed")
            if any(f in delta for f in METADATA):
                flags.append("metadata_changed")
            if any(f in delta for f in FORMAT):
                flags.append("format_changed")
            if "pcm_sha256" in delta or "pcm_bytes" in delta:
                flags.append("pcm_changed")
            item["differences"] = delta
            if core is not None:
                item["core"] = core_catalog.differences(core[key], new)
                if item["core"]["differences"]:
                    flags.append("core_disagrees")
        item["findings"] = flags or ["verified"]
        results.append(item)
    counts = Counter(flag for item in results for flag in item["findings"])
    return {"schema": "bext-ledger/audit-1", "catalog_assets": len(expected),
            "unresolved_candidates": [{"path": p, "reason": unknown[p]} for p in sorted(unknown)],
            "readable_files": len(found), "read_errors": errors,
            "finding_counts": dict(sorted(counts.items())), "assets": results}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("snapshot", help="write a complete baseline CSV to stdout")
    build.add_argument("directory", type=Path)
    audit = commands.add_parser("audit", help="compare baseline to a received directory; output JSON")
    audit.add_argument("catalog", type=Path)
    audit.add_argument("directory", type=Path)
    audit.add_argument("--core", type=Path, metavar="CORE.csv",
                       help="also compare BWF MetaEdit CORE metadata by OriginatorReference")
    args = parser.parse_args(argv)
    try:
        if args.command == "snapshot":
            snapshot(*scan(args.directory))
            return 0
        baseline = catalog(args.catalog)
        records, coverage = None, None
        if args.core is not None:
            identities = {row[IDENTITY] for row in baseline}
            if len(identities) != len(baseline):
                raise Problem("CORE join requires a baseline with unique references")
            records, coverage = core_catalog.load(args.core, identities)
        report = compare(baseline, *scan(args.directory), core=records)
        if coverage is not None:
            report["core_catalog"] = coverage
        print(json.dumps(report, ensure_ascii=False, indent=2))
        if report["read_errors"]:
            return 2
        return int(bool(set(report["finding_counts"]) - {"verified", "renamed"}))
    except (OSError, ValueError, csv.Error) as exc:
        print(f"bext-ledger: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
