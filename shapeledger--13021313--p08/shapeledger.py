#!/usr/bin/env python3
"""Cross-check physical SHP, SHX and dBASE III record slots."""
import argparse
import csv
import hashlib
import io
import json
import math
import os
from pathlib import Path
import struct
import sys
import tempfile

TYPES = {0: "Null", 1: "Point", 3: "PolyLine", 5: "Polygon", 8: "MultiPoint"}


def field(data, fmt, offset):
    return struct.unpack_from(fmt, data, offset)[0]


LIMITS = ("xmin", "ymin", "xmax", "ymax")


def measured_xy(body, start, flag):
    bounds = [math.inf, math.inf, -math.inf, -math.inf]
    valid = len(body) > start
    for i, pair in enumerate(struct.iter_unpack("<2d", body[start:])):
        for axis, coordinate in enumerate(pair):
            if not math.isfinite(coordinate):
                valid = False
                flag("nonfinite_xy", start + 16*i + 8*axis,
                     "finite " + "XY"[axis], str(coordinate))
        x, y = pair
        bounds = [min(bounds[0], x), min(bounds[1], y),
                  max(bounds[2], x), max(bounds[3], y)]
    return dict(zip(LIMITS, bounds)) if valid else {}


def check_bounds(data, start, bounds, flag):
    for i, key in enumerate(LIMITS):
        pos = start + 8*i
        actual = field(data, "<d", pos)
        if actual != bounds[key]:
            flag("extent_" + key, pos, bounds[key], actual if math.isfinite(actual) else str(actual))


def layout(body, kind, flag):
    """flag(code, local byte, expected, observed) refers to SHP content start."""
    if kind not in TYPES:
        flag("unsupported_shape", 0, list(TYPES), kind)
        return {}
    if kind in (0, 1):
        size = 4 if kind == 0 else 20
        if len(body) != size:
            flag("geometry_size", 0, size, len(body))
        summary = {"points": int(kind == 1)}
        if kind == 1 and len(body) == size:
            summary.update(measured_xy(body, 4, flag))
        return summary
    multipart = kind in (3, 5)
    head = 44 if multipart else 40
    if len(body) < head:
        flag("geometry_prefix_short", 0, head, len(body))
        return {}
    parts = field(body, "<i", 36) if multipart else 0
    points = field(body, "<i", head - 4)
    summary = {"parts": parts, "points": points}
    if parts < 0 or points < 0:
        flag("negative_count", 36, "nonnegative", [parts, points])
        return summary
    start = head + parts * 4
    size = start + points * 16
    if size != len(body):
        flag("geometry_size", 0, size, len(body))
        return summary
    if multipart:
        offsets = [value[0] for value in struct.iter_unpack("<i", body[head:start])]
        bounds = offsets + [points]
        if not offsets or offsets[0] != 0:
            flag("part_start", head if offsets else 36, "first part starts at point 0", offsets[:1])
        for idx, (lo, hi) in enumerate(zip(bounds, bounds[1:])):
            if not 0 <= lo < hi <= points or hi - lo < (2 if kind == 3 else 4):
                flag("part_range", head + 4 * idx, "ordered in-range part with enough points", [lo, hi])
            elif kind == 5 and struct.unpack_from("<2d", body, start+lo*16) != struct.unpack_from("<2d", body, start+(hi-1)*16):
                flag("ring_open", start + (hi-1)*16, "closed ring", "different endpoints")
    bounds = measured_xy(body, start, flag)
    if bounds:
        check_bounds(body, 4, bounds, flag)
        summary.update(bounds)
    return summary


def audit(paths):
    errors = []
    blobs = {}
    files = {}

    def flag(code, file, byte, expected, actual, record=None):
        errors.append(dict(code=code, file=file, byte=byte, record=record, expected=expected, actual=actual))

    for ext, path in paths.items():
        try:
            blob = path.read_bytes()
        except FileNotFoundError:
            flag("missing_file", ext, None, path.name, None)
            continue
        blobs[ext] = blob
        files[ext] = dict(name=path.name, bytes=len(blob), sha256=hashlib.sha256(blob).hexdigest())

    types = {}
    for ext in ("shp", "shx"):
        if ext not in blobs:
            continue
        data = blobs[ext]
        if len(data) < 100:
            flag("short_header", ext, len(data), 100, len(data))
            continue
        for off, fmt, label, want in [(0, ">i", "file_code", 9994), (28, "<i", "version", 1000)]:
            val = field(data, fmt, off)
            if val != want:
                flag(label, ext, off, want, val)
        declared = 2 * field(data, ">i", 24)
        if declared != len(data):
            flag("file_bytes", ext, 24, len(data), declared)
        types[ext] = field(data, "<i", 32)
        if types[ext] not in TYPES:
            flag("unsupported_header_type", ext, 32, list(TYPES), types[ext])
    if len(types) == 2 and types["shp"] != types["shx"]:
        flag("index_type", "shx", 32, types["shp"], types["shx"])

    shapes = []
    if "shp" in types:
        data = blobs["shp"]
        pos = 100
        while pos < len(data):
            rec = len(shapes) + 1
            if pos + 8 > len(data):
                flag("record_header_short", "shp", pos, 8, len(data)-pos, rec)
                break
            number, words = struct.unpack_from(">ii", data, pos)
            length = 2 * words
            row = dict(shp_byte=pos, shp_length=length, number=number)
            shapes.append(row)
            if number != rec:
                flag("record_number", "shp", pos, rec, number, rec)
            if length < 4 or pos + 8 + length > len(data):
                flag("record_length", "shp", pos+4, f"4..{len(data)-pos-8} bytes", length, rec)
                break
            base = pos + 8
            kind = field(data, "<i", base)
            row["type"] = TYPES.get(kind, str(kind))
            if kind not in (0, types["shp"]):
                flag("record_type", "shp", base, types["shp"], kind, rec)

            def local(code, offset, expected, actual):
                flag(code, "shp", base+offset, expected, actual, rec)

            row.update(layout(memoryview(data)[base:base+length], kind, local))
            pos = base + length

    extent = None
    complete = ("shp" in types and pos == len(blobs["shp"]) and
                2*field(blobs["shp"], ">i", 24) == pos)
    if complete and all(row.get("type") == "Null" or "xmin" in row for row in shapes):
        measured = [row for row in shapes if "xmin" in row]
        if measured:
            extent = {key: op(row[key] for row in measured)
                      for key, op in zip(LIMITS, (min, min, max, max))}
            for ext in types:
                def header_issue(code, byte, expected, observed):
                    flag(code, ext, byte, expected, observed)

                check_bounds(blobs[ext], 36, extent, header_issue)

    entries = []
    if "shx" in types:
        data = blobs["shx"]
        count, remainder = divmod(len(data)-100, 8)
        if remainder:
            flag("index_partial", "shx", 100+8*count, 8, remainder, count+1)
        for idx in range(count):
            addr = 100 + 8*idx
            off, length = (2*v for v in struct.unpack_from(">ii", data, addr))
            entries.append(dict(shx_byte=addr, target_byte=off, indexed_length=length))
            if idx < len(shapes):
                shp = shapes[idx]
                if off != shp["shp_byte"]:
                    flag("index_offset", "shx", addr, shp["shp_byte"], off, idx+1)
                if length != shp["shp_length"]:
                    flag("index_length", "shx", addr+4, shp["shp_length"], length, idx+1)
        if "shp" in types and count != len(shapes):
            flag("index_count", "shx", 100+8*min(count,len(shapes)), len(shapes), count)

    dbrows = []
    if "dbf" in blobs:
        dbrows = dbf(blobs["dbf"], flag)
        if dbrows is not None and "shp" in types and len(dbrows) != len(shapes):
            flag("attribute_count", "dbf", 4, len(shapes), len(dbrows))
    dbrows = dbrows or []
    records = []
    for idx in range(max(len(shapes), len(entries), len(dbrows))):
        row = {"slot": idx+1}
        for collection in (shapes, entries, dbrows):
            if idx < len(collection):
                row.update(collection[idx])
        records.append(row)
    return dict(schema="shapeledger/1", measured_extent=extent, files=files, records=records, diagnostics=errors,
                counts=dict(shp=len(shapes), shx=len(entries), dbf=len(dbrows), findings=len(errors)))


def dbf(data, flag):
    def issue(code, pos, expected, actual, rec=None):
        flag(code, "dbf", pos, expected, actual, rec)

    if len(data) < 32:
        issue("short_header", len(data), 32, len(data))
        return
    if data[0] != 3:
        issue("unsupported_dbf", 0, 3, data[0])
        return
    declared, start, width = struct.unpack_from("<IHH", data, 4)
    if not 33 <= start <= len(data) or (start-33)%32:
        issue("dbf_header_size", 8, "33 + 32 bytes per field, within file", start)
        return
    if data[start-1] != 13:
        issue("field_terminator", start-1, 13, data[start-1])
    summed = 1  # deletion marker precedes the fields
    for descriptor in range(32, start-1, 32):
        width_offset = descriptor + 16
        field_width = data[width_offset]
        summed += field_width
        if not field_width:
            name = data[descriptor:descriptor+11].split(b"\0", 1)[0].decode("ascii", errors="replace")
            issue("dbf_field_width", width_offset, f"positive field width for {name!r}", 0)
    if width != summed:
        issue("dbf_record_width", 10, summed, width)
    if not width:
        return
    payload = len(data)-start
    if payload and data[-1] == 26 and (payload-1)%width == 0:
        payload -= 1
    count, leftover = divmod(payload, width)
    if leftover:
        issue("dbf_partial", start+count*width, width, leftover, count+1)
    if count != declared:
        issue("dbf_declared_count", 4, count, declared)
    rows = []
    for idx in range(count):
        pos = start + idx*width
        marker = data[pos]
        if marker not in (32, 42):
            issue("deletion_marker", pos, "space or *", marker, idx+1)
        rows.append(dict(dbf_byte=pos, attribute_state={32:"active",42:"deleted"}.get(marker,"invalid")))
    return rows


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("input", type=Path, help="path to a .shp file with same-stem companions")
    cli.add_argument("-f", "--format", choices=("text", "json", "csv"), default="text")
    cli.add_argument("-o", "--output", type=Path, help="write report atomically")
    args = cli.parse_args(argv)
    if args.input.suffix.lower() != ".shp":
        cli.error("input must end in .shp")
    try:
        paths = {}
        for ext in ("shp", "shx", "dbf"):
            path = args.input.with_suffix("." + ext)
            if ext == "shp":
                path = args.input
            elif not path.exists() and path.with_suffix("."+ext.upper()).exists():
                path = path.with_suffix("."+ext.upper())
            paths[ext] = path
        if args.output and args.output.resolve().parent == args.input.resolve().parent and args.output.stem.casefold() == args.input.stem.casefold() and args.output.suffix.lower() not in (".json",".csv",".txt"):
            cli.error("output would replace a dataset companion")
        if args.output and args.output.resolve() in {p.resolve() for p in paths.values()}:
            cli.error("output would replace an input")
        result = audit(paths)
        if args.format == "json":
            output = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
        elif args.format == "csv":
            stream = io.StringIO(newline="")
            writer = csv.DictWriter(stream, fieldnames=["slot","number","type","parts","points","shp_byte","shp_length","shx_byte","target_byte","indexed_length","dbf_byte","attribute_state",*LIMITS])
            writer.writeheader()
            writer.writerows(result["records"])
            output = stream.getvalue()
        else:
            c = result["counts"]
            lines = [f"SHP {c['shp']} | SHX {c['shx']} | DBF {c['dbf']} | findings {c['findings']}"]
            for d in result["diagnostics"]:
                lines.append(f"{d['file']} @ {d['byte']} slot {d['record']}  {d['code']}  expected {d['expected']}, saw {d['actual']}")
            output = "\n".join(lines) + "\n"
        if args.output:
            with tempfile.NamedTemporaryFile(dir=args.output.parent, delete=False) as temp:
                temp_path = Path(temp.name)
            try:
                temp_path.write_bytes(output.encode())
                os.replace(temp_path, args.output)
            finally:
                temp_path.unlink(missing_ok=True)
        else:
            sys.stdout.write(output)
        return int(bool(result["diagnostics"]))
    except OSError as error:
        print(f"shapeledger: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
