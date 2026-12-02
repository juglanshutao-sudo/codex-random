#!/usr/bin/env python3
"""Build and query a read-only SEG-Y trace directory. Python 3.9+, standard library."""
import argparse
import csv
from contextlib import closing
from decimal import Decimal
import json
from itertools import zip_longest
import os
from pathlib import Path
import re
import sqlite3
import stat
import struct
import sys
import tempfile


FORMATS = {1: ("IBM float", 4), 2: ("signed integer", 4), 3: ("signed integer", 2),
           4: ("fixed point with gain", 4), 5: ("IEEE float", 4), 8: ("signed integer", 1)}
SCALARS = {0, 1, -1, 10, -10, 100, -100, 1000, -1000, 10000, -10000}
SCHEMA = "segy-tracebook/1"
COLUMNS = ("trace", "header_byte", "data_byte", "end_byte", "ns", "interval_us", "seq_line",
           "field_record", "cdp", "inline", "crossline", "scalar", "unit_code", "sx_raw",
           "sy_raw", "gx_raw", "gy_raw", "cdpx_raw", "cdpy_raw")
XY = ("sx", "sy", "gx", "gy", "cdpx", "cdpy")


class FormatError(ValueError):
    pass


def integer(buf, off, width=2, signed=False):
    return int.from_bytes(buf[off:off + width], "big", signed=signed)


def endtext(block):
    # The marker is the only text in its block, on line one (SEG-Y rev 1 §6.2).
    for encoding in ("ascii", "cp500"):
        try:
            text = block.decode(encoding)
        except UnicodeDecodeError:
            continue
        first = text[:80].rstrip(" \r\n")
        if (first.startswith("((") and first.endswith("))")
                and first[2:-2].replace(" ", "").upper() == "SEG:ENDTEXT"
                and not text[80:].strip(" \r\n")):
            return True
    return False


def file_header(src, size, allow_rev0):
    if size < 3600:
        raise FormatError("file shorter than 3600-byte reel header")
    src.seek(3200)
    bh = src.read(400)
    revision = integer(bh, 300)
    legacy = revision == 0 and allow_rev0
    if revision != 0x0100 and not legacy:
        raise FormatError(f"unsupported revision bytes {revision:04x}; require big-endian rev1 (use --allow-rev0 for rev0)")
    fmt = integer(bh, 24)
    if fmt not in FORMATS or (legacy and fmt not in (1, 2, 3, 4)):
        raise FormatError(f"unsupported big-endian sample format {fmt}")
    fixed = 0 if legacy else integer(bh, 302)
    ext = 0 if legacy else integer(bh, 304, signed=True)
    if fixed not in (0, 1) or ext < -1:
        raise FormatError(f"invalid fixed flag {fixed} or extended header count {ext}")
    if ext == -1:
        ext = 0
        while True:
            block = src.read(3200)
            if len(block) != 3200:
                raise FormatError("missing complete EndText block for unknown extended header count")
            ext += 1
            if endtext(block):
                break
    first = 3600 + ext * 3200
    if first > size:
        raise FormatError(f"truncated extended header area at byte {size}")
    return dict(revision="0" if legacy else "1.0", format=fmt, width=FORMATS[fmt][1],
                fixed=fixed, nominal_ns=integer(bh, 20), nominal_interval_us=integer(bh, 16),
                measurement_system=integer(bh, 54), ext_headers=ext, first_trace=first)


def trace_rows(src, size, info):
    offset = info["first_trace"]
    number = 0
    while offset < size:
        number += 1
        src.seek(offset)
        h = src.read(240)
        if len(h) != 240:
            raise FormatError(f"trace {number} at byte {offset}: incomplete 240-byte header")
        ns, dt = struct.unpack_from(">HH", h, 114)
        if not ns:
            raise FormatError(f"trace {number} at byte {offset}: zero sample count")
        if info["fixed"] and (ns, dt) != (info["nominal_ns"], info["nominal_interval_us"]):
            raise FormatError(f"trace {number} at byte {offset}: fixed length or interval conflicts with reel")
        start = offset + 240
        end = start + ns * info["width"]
        if end > size:
            raise FormatError(f"trace {number} at byte {offset}: payload ends at {end}, file ends at {size}")
        seq = integer(h, 0, 4, True)
        field = integer(h, 8, 4, True)
        cdp = integer(h, 20, 4, True)
        scalar, sx, sy, gx, gy, unit = struct.unpack_from(">h4iH", h, 70)
        cx, cy, il, xl = (None,) * 4 if info["revision"] == "0" else struct.unpack_from(">4i", h, 180)
        yield (number, offset, start, end, ns, dt, seq, field, cdp, il, xl, scalar,
               unit, sx, sy, gx, gy, cx, cy)
        offset = end
    if not number:
        raise FormatError("no trace records after file headers")


def signature(s):
    return s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns


def build(source, target, allow_rev0=False):
    if target.exists() or target.is_symlink():
        raise FormatError(f"catalog destination already exists: {target}")
    with source.open("rb") as src, tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        start_stat = os.fstat(src.fileno())
        if not stat.S_ISREG(start_stat.st_mode):
            raise FormatError("input must be a seekable regular file")
        size = start_stat.st_size
        info = file_header(src, size, allow_rev0)
        staged = Path(tmp) / "book.sqlite"
        with closing(sqlite3.connect(staged)) as db, db:
            columns = ", ".join(k + (" INTEGER PRIMARY KEY" if k == "trace" else " INTEGER") for k in COLUMNS)
            db.execute(f"CREATE TABLE traces ({columns})")
            db.executemany("INSERT INTO traces VALUES (" + ",".join("?" for _ in COLUMNS) + ")",
                           trace_rows(src, size, info))
            if signature(os.fstat(src.fileno())) != signature(start_stat):
                raise FormatError("source changed while indexing")
            count = db.execute("SELECT COUNT(*) FROM traces").fetchone()[0]
            info.update(schema=SCHEMA, source=source.name, file_bytes=size, trace_count=count)
            db.execute("CREATE TABLE metadata (info TEXT NOT NULL)")
            db.execute("INSERT INTO metadata VALUES (?)", (json.dumps(info, ensure_ascii=False),))
        # Same filesystem, no replacement if another writer wins the publication race.
        os.link(staged, target)
    return info


def metadata(db):
    row = db.execute("SELECT info FROM metadata").fetchone()
    if row is None:
        raise FormatError("empty catalog metadata")
    info = json.loads(row[0])
    if not isinstance(info, dict) or info.get("schema") != SCHEMA:
        raise FormatError("unsupported catalog schema")
    return info


def scaled(raw, scalar):
    if raw is None or scalar not in SCALARS:
        return None
    if scalar < 0:
        return format(Decimal(raw) / abs(scalar), "f")
    return str(raw * (scalar or 1))


def coordinate_unit(code, measure):
    if code == 1:
        return {1: "m", 2: "ft"}.get(measure, "length-unspecified")
    return {2: "arcsec", 3: "deg", 4: "packed-DMS"}.get(code, "unspecified")


def export(db, info, out):
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow((*COLUMNS, "unit", *XY))
    for r in db.execute("SELECT * FROM traces ORDER BY trace"):
        writer.writerow((*r, coordinate_unit(r["unit_code"], info["measurement_system"]),
                         *(scaled(r[name + "_raw"], r["scalar"]) for name in XY)))


def locate(db, info, number, first, count):
    r = db.execute("SELECT * FROM traces WHERE trace=?", (number,)).fetchone()
    if r is None:
        raise FormatError(f"trace {number} outside catalog")
    if first < 1 or count < 1 or first + count - 1 > r["ns"]:
        raise FormatError(f"requested window exceeds trace {number}'s samples 1..{r['ns']}")
    a = r["data_byte"] + (first - 1) * info["width"]
    return dict(source=info["source"], trace=number, first_sample=first, count=count,
                start_byte=a, end_byte=a + count * info["width"], format=info["format"])


def audit(db, info, source):
    """Compare every indexed field and byte window, without reading the sample payloads."""
    with source.open("rb") as src:
        st = os.fstat(src.fileno())
        observed = file_header(src, st.st_size, info["revision"] == "0")
        for field, value in observed.items():
            if value != info[field]:
                raise FormatError(f"reel field {field}: catalog {info[field]}, source {value}")
        if st.st_size != info["file_bytes"]:
            raise FormatError(f"file size: catalog {info['file_bytes']}, source {st.st_size}")
        records = db.execute("SELECT * FROM traces ORDER BY trace")
        count = 0
        for count, (stored, actual) in enumerate(zip_longest(records, trace_rows(src, st.st_size, observed)), 1):
            if stored is None or actual is None:
                raise FormatError(f"trace count mismatch at trace {count}")
            for field, value in zip(COLUMNS, actual):
                if stored[field] != value:
                    raise FormatError(f"trace {count}, {field}: catalog {stored[field]}, source {value}")
        if count != info["trace_count"] or signature(st) != signature(os.fstat(src.fileno())):
            raise FormatError("catalog count mismatch or source changed during audit")
        return dict(checked_traces=count, file_bytes=st.st_size, scope="indexed fields and windows")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="scan headers and atomically create a new SQLite catalog")
    b.add_argument("source", type=Path)
    b.add_argument("book", type=Path)
    b.add_argument("--allow-rev0", action="store_true", help="also accept traditional big-endian revision 0")
    sub.add_parser("info", help="read survey metadata from a catalog").add_argument("book", type=Path)
    sub.add_parser("list", help="write CSV geometry and half-open byte ranges").add_argument("book", type=Path)
    check = sub.add_parser("audit", help="compare an existing catalog with current source trace headers")
    check.add_argument("book", type=Path)
    check.add_argument("source", type=Path)
    loc = sub.add_parser("locate", help="locate a sample window; trace and first sample are one-based")
    loc.add_argument("book", type=Path)
    loc.add_argument("trace", type=int)
    loc.add_argument("first_sample", type=int)
    loc.add_argument("count", type=int)
    args = parser.parse_args()
    try:
        if args.cmd == "build":
            result = build(args.source, args.book, args.allow_rev0)
        else:
            with closing(sqlite3.connect(args.book.resolve().as_uri() + "?mode=ro", uri=True)) as db:
                db.row_factory = sqlite3.Row
                info = metadata(db)
                if args.cmd == "list":
                    export(db, info, sys.stdout)
                    return 0
                if args.cmd == "audit":
                    result = audit(db, info, args.source)
                elif args.cmd == "locate":
                    result = locate(db, info, args.trace, args.first_sample, args.count)
                else:
                    result = info
        print(json.dumps(result, ensure_ascii=False))
        return 0
    except (OSError, sqlite3.Error, ValueError, OverflowError) as e:
        print(f"tracebook: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
