#!/usr/bin/env python3
"""Extract addressed numeric samples from a detached PDS4 binary table."""
import argparse
import csv
from dataclasses import asdict, dataclass
import hashlib
import filecmp
import json
import math
import os
from pathlib import Path
import re
import shutil
import stat
import struct
import sys
import tempfile
import xml.etree.ElementTree as ET

NS = "{http://pds.nasa.gov/pds4/pds/v1}"
FORMATS = {"UnsignedByte": ">B", "SignedByte": ">b"}
for order, prefix in [("LSB", "<"), ("MSB", ">")]:
    for size, code in [(2, "h"), (4, "i"), (8, "q")]:
        FORMATS[f"Signed{order}{size}"] = prefix + code
        FORMATS[f"Unsigned{order}{size}"] = prefix + code.upper()
    FORMATS[f"IEEE754{order}Single"] = prefix + "f"
    FORMATS[f"IEEE754{order}Double"] = prefix + "d"


class Problem(ValueError):
    pass


def child(node, key):
    found = node.findall(NS + key)
    if len(found) != 1:
        raise Problem(f"{node.tag.split('}')[-1]} requires exactly one {key}")
    return found[0]


def string(node, key):
    value = (child(node, key).text or "").strip()
    if not value:
        raise Problem(f"empty {key}")
    return value


def number(node, key, minimum=1, byte_unit=False):
    value = string(node, key)
    if not re.fullmatch(r"[0-9]+", value) or int(value) < minimum:
        raise Problem(f"{key} must be an integer >= {minimum}, got {value!r}")
    if byte_unit and child(node, key).get("unit", "byte") != "byte":
        raise Problem(f"{key} must use byte units")
    return int(value)


def optional(node, key):
    found = node.find(NS + key)
    return None if found is None else (found.text or "").strip()


@dataclass(frozen=True)
class Group:
    path: str
    name: str | None
    location: int
    repetitions: int
    stride: int


@dataclass(frozen=True)
class Field:
    path: str
    name: str
    location: int
    length: int
    data_type: str
    unit: str | None
    groups: tuple
    scaling_factor: str | None
    value_offset: str | None
    special_constants: dict


def layout(node, capacity, chain, fields, warnings):
    parent = chain[-1].path if chain else "record"
    counts = {"fields": 0, "groups": 0}
    spans = []
    for elem in node:
        if elem.tag not in (NS + "Field_Binary", NS + "Group_Field_Binary"):
            if elem.tag.startswith(NS) and elem.tag[len(NS):].startswith(("Field_", "Group_Field_", "Packed_")):
                raise Problem(f"{parent}: unsupported layout element {elem.tag[len(NS):]}")
            continue
        is_group = elem.tag == NS + "Group_Field_Binary"
        key, letter, stem = ("groups", "g", "group") if is_group else ("fields", "f", "field")
        counts[key] += 1
        path = "/".join(([chain[-1].path] if chain else []) + [f"{letter}{counts[key]}"])
        loc = number(elem, stem + "_location", byte_unit=True)
        size = number(elem, stem + "_length", byte_unit=True)
        if loc - 1 + size > capacity:
            raise Problem(f"{path}: span [{loc-1},{loc-1+size}) exceeds parent size {capacity}")
        spans.append((loc - 1, loc - 1 + size, path))
        if is_group:
            reps = number(elem, "repetitions")
            if size % reps:
                raise Problem(f"{path}: group_length {size} is not divisible by repetitions {reps}")
            group = Group(path, optional(elem, "name"), loc, reps, size // reps)
            layout(elem, group.stride, chain + (group,), fields, warnings)
        else:
            for sub in elem.iter():
                if sub.tag in (NS + "Packed_Data_Fields", NS + "Field_Bit"):
                    raise Problem(f"{path}: bit fields are unsupported")
            dtype = string(elem, "data_type")
            if dtype not in FORMATS:
                raise Problem(f"{path}: unsupported data_type {dtype}")
            expected = struct.calcsize(FORMATS[dtype])
            if expected != size:
                raise Problem(f"{path}: {dtype} requires {expected} bytes, label specifies {size}")
            constants = elem.find(NS + "Special_Constants")
            special = {c.tag.split("}")[-1]: (c.text or "").strip() for c in constants} if constants is not None else {}
            fields.append(Field(path, string(elem, "name"), loc, size, dtype, optional(elem, "unit"),
                                chain, optional(elem, "scaling_factor"), optional(elem, "value_offset"), special))
    spans.sort()
    for left, right in zip(spans, spans[1:]):
        if right[0] < left[1]:
            raise Problem(f"{parent}: overlapping declarations {left[2]} and {right[2]}")
    for key, actual in counts.items():
        declared = number(node, key, 0)
        if actual != declared:
            warnings.append(f"{parent}: declares {key}={declared}, found {actual} direct children")


def open_label(path):
    data = path.read_bytes()
    root = ET.fromstring(data)
    tables = []
    for area in root.findall(NS + "File_Area_Observational"):
        for elem in area.findall(NS + "Table_Binary"):
            file_node = child(area, "File")
            name = string(file_node, "file_name")
            if name in (".", "..") or any(c in name for c in ("/", "\\", ":", "\0")):
                raise Problem(f"expected adjacent data file name, got {name!r}")
            tables.append((optional(elem, "local_identifier"), name, elem, file_node))
    if not tables:
        raise Problem("no PDS4 File_Area_Observational/Table_Binary found")
    return hashlib.sha256(data).hexdigest(), tables


def parse_table(entry, index):
    identifier, name, node, file_node = entry
    record = child(node, "Record_Binary")
    width = number(record, "record_length", byte_unit=True)
    offset = number(node, "offset", 0, byte_unit=True)
    count = number(node, "records", 0)
    fields, warnings = [], []
    layout(record, width, (), fields, warnings)
    summary = dict(index=index, identifier=identifier, file_name=name, offset=offset,
                   records=count, record_length=width, stop=offset + count*width, warnings=warnings)
    if file_node.find(NS + "file_size") is not None:
        summary["declared_file_size"] = number(file_node, "file_size", 0, byte_unit=True)
    if file_node.find(NS + "md5_checksum") is not None:
        digest = string(file_node, "md5_checksum").lower()
        if not re.fullmatch(r"[a-f0-9]{32}", digest):
            raise Problem("invalid declared md5_checksum")
        summary["declared_md5"] = digest
    return summary, fields


def inspect(tables, as_json):
    catalogs = []
    for index, entry in enumerate(tables, 1):
        summary, fields = parse_table(entry, index)
        catalogs.append(dict(**summary, fields=[asdict(f) for f in fields]))
    if as_json:
        print(json.dumps(catalogs, indent=2, ensure_ascii=False))
        return
    for table in catalogs:
        print(f"#{table['index']}  {table['identifier'] or '(unnamed)'}  {table['file_name']}  "
              f"[{table['offset']},{table['stop']})  {table['records']} records × {table['record_length']} bytes")
        for warning in table["warnings"]:
            print("  WARNING", warning)
        for f in table["fields"]:
            group_info = " / ".join(f"{g['path']}({g['name'] or 'unnamed'}, ×{g['repetitions']}, "
                                    f"loc {g['location']}, stride {g['stride']})" for g in f["groups"])
            print(f"  {f['path']}  {f['name']}  {f['data_type']}  loc {f['location']}  {group_info}")


def choose_table(tables, key):
    if re.fullmatch(r"#[1-9]\d*", key):
        index = int(key[1:])
        if index <= len(tables):
            return index, tables[index-1]
    matches = [(i, t) for i, t in enumerate(tables, 1) if t[0] == key]
    if len(matches) != 1:
        raise Problem(f"table {key!r} has {len(matches)} matches; use inspect and an identifier or '#N'")
    return matches[0]


def select_field(fields, selector):
    matches = [f for f in fields if f.path == selector]
    if not matches:
        matches = [f for f in fields if f.name == selector]
    if len(matches) != 1:
        available = ", ".join(f.path for f in matches or fields)
        raise Problem(f"field {selector!r} has {len(matches)} matches; choose a path from {available}")
    return matches[0]


def selection(text, limit, label):
    if text == "*":
        return range(1, limit+1)
    match = re.fullmatch(r"([1-9][0-9]*)(?::([1-9][0-9]*))?", text)
    if not match:
        raise Problem(f"{label}: expected N, FIRST:LAST or *, got {text!r}")
    start = int(match[1])
    last = int(match[2] or match[1])
    if start > last or last > limit:
        raise Problem(f"{label}: {start}:{last} is outside ordered inclusive range 1:{limit}")
    return range(start, last+1)


def instances(groups, ranges, offset, which=()):
    depth = len(which)
    if depth == len(groups):
        yield which, offset
        return
    group = groups[depth]
    for i in ranges[depth]:
        start = offset + group.location - 1 + (i-1)*group.stride
        yield from instances(groups, ranges, start, which + (i,))


def samples(stream, table, field, records, ranges):
    decoder = struct.Struct(FORMATS[field.data_type])
    for record in records:
        base = table["offset"] + (record-1)*table["record_length"]
        for indices, offset in instances(field.groups, ranges, base):
            start = offset + field.location - 1
            stream.seek(start)
            raw = stream.read(field.length)
            if len(raw) != field.length:
                raise Problem(f"truncated read at byte {start}")
            value = decoder.unpack(raw)[0]
            if isinstance(value, float) and not math.isfinite(value):
                value = "NaN" if math.isnan(value) else ("+Infinity" if value > 0 else "-Infinity")
            yield dict(record=record, groups=indices, start=start, stop=start+field.length, hex=raw.hex(), value=value)


def export(args, digest, tables):
    index, entry = choose_table(tables, args.table)
    table, fields = parse_table(entry, index)
    if table["warnings"] and not args.allow_count_mismatch:
        raise Problem("; ".join(table["warnings"]) + "; inspect label or pass --allow-count-mismatch")
    field = select_field(fields, args.field)
    records = selection(args.records, table["records"], "records")
    selectors = args.groups.split(",") if args.groups is not None else ["*"] * len(field.groups)
    if len(selectors) != len(field.groups):
        raise Problem(f"{field.path}: expected {len(field.groups)} group selectors, got {len(selectors)}")
    ranges = [selection(s, g.repetitions, g.path) for s, g in zip(selectors, field.groups)]
    data_path = args.label.parent / table["file_name"]
    if data_path.resolve().parent != args.label.parent.resolve():
        raise Problem("data file resolves outside label directory")
    if not data_path.is_file():
        raise Problem(f"missing adjacent regular data file {table['file_name']!r}")
    dest = args.out
    if os.path.lexists(dest):
        raise Problem(f"output already exists: {dest}")
    with data_path.open("rb") as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_size < table["stop"]:
            raise Problem(f"truncated table: needs {table['stop']} bytes, file size {before.st_size}")
        if "declared_file_size" in table and before.st_size != table["declared_file_size"]:
            raise Problem("entity length disagrees with declared file_size")
        entity_hash = hashlib.sha256()
        declared_hash = hashlib.md5(usedforsecurity=False) if "declared_md5" in table else None
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            entity_hash.update(chunk)
            if declared_hash is not None:
                declared_hash.update(chunk)
        if declared_hash is not None and declared_hash.hexdigest() != table["declared_md5"]:
            raise Problem("entity bytes disagree with declared md5_checksum")
        meta = dict(format="orbital-fieldcut/2", entity_sha256=entity_hash.hexdigest(), label=args.label.name, label_sha256=digest,
                    file_size=before.st_size, table=table, field=asdict(field), records=args.records,
                    group_selection=selectors, sample_count=len(records)*math.prod(len(r) for r in ranges),
                    convention="records/groups 1-based; bytes absolute [start,stop)",
                    value_mode="raw numeric; scaling, value_offset and special constants not applied")
        staging = Path(tempfile.mkdtemp(prefix=".fieldcut-", dir=dest.parent))
        try:
            with (staging/"values.csv").open("w", newline="", encoding="utf-8") as csv_file, \
                 (staging/"evidence.json").open("w", encoding="utf-8") as evidence:
                writer = csv.writer(csv_file, lineterminator="\n")
                writer.writerow(["table", "field", "record", *(g.path for g in field.groups), "value", "unit", "start", "stop"])
                evidence.write('{"metadata":' + json.dumps(meta, ensure_ascii=False, indent=2) + ',"samples":[\n')
                for i, row in enumerate(samples(stream, table, field, records, ranges)):
                    writer.writerow([table["identifier"] or f"#{index}", field.path, row["record"], *row["groups"],
                                     row["value"], field.unit, row["start"], row["stop"]])
                    if i:
                        evidence.write(",\n")
                    evidence.write(json.dumps(row, allow_nan=False))
                evidence.write("\n]}\n")
            after = os.fstat(stream.fileno())
            if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                raise Problem("data file changed during extraction")
            staging.rename(dest)
        finally:
            if staging.exists():
                shutil.rmtree(staging)
    if not getattr(args, "quiet", False):
        print(f"{meta['sample_count']} samples → {dest}/values.csv and {dest}/evidence.json")


def verify_export(label, directory, digest, tables):
    saved = json.loads((directory / "evidence.json").read_text(encoding="utf-8"))
    meta = saved["metadata"]
    if meta["format"] != "orbital-fieldcut/2":
        raise Problem("verification requires an export with a recorded entity SHA-256")
    if meta["label_sha256"] != digest:
        raise Problem("input label differs from the export")
    with tempfile.TemporaryDirectory() as temporary:
        replay = Path(temporary) / "replay"
        args = argparse.Namespace(label=label, table=f"#{meta['table']['index']}",
            field=meta["field"]["path"], records=meta["records"],
            groups=",".join(meta["group_selection"]) or None,
            allow_count_mismatch=bool(meta["table"]["warnings"]), out=replay, quiet=True)
        export(args, digest, tables)
        for name in ("evidence.json", "values.csv"):
            if not filecmp.cmp(replay / name, directory / name, shallow=False):
                raise Problem(f"{name} differs from the replay against the supplied archive")
    print(f"Verified {meta['sample_count']} samples against entity {meta['entity_sha256']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    catalog = sub.add_parser("inspect", help="list tables, positional field paths, repetitions and strides")
    catalog.add_argument("label", type=Path)
    catalog.add_argument("--json", action="store_true")
    cut = sub.add_parser("extract", help="write values.csv and evidence.json to a new directory")
    cut.add_argument("label", type=Path)
    cut.add_argument("--table", required=True, help="local_identifier or quoted '#N' (1-based)")
    cut.add_argument("--field", required=True, help="path from inspect, or unique field name")
    cut.add_argument("--records", required=True, help="N, FIRST:LAST (inclusive), or '*'")
    cut.add_argument("--groups", help="comma-separated N, FIRST:LAST or '*' per group, outer to inner (default all)")
    cut.add_argument("--allow-count-mismatch", action="store_true", help="use actual children; record count warnings in evidence")
    cut.add_argument("--out", required=True, type=Path, help="new directory in an existing parent")
    verify = sub.add_parser("verify", help="re-extract and compare both saved products with this source")
    verify.add_argument("label", type=Path)
    verify.add_argument("directory", type=Path)
    args = parser.parse_args()
    try:
        digest, tables = open_label(args.label)
        if args.action == "inspect":
            inspect(tables, args.json)
        elif args.action == "verify":
            verify_export(args.label, args.directory, digest, tables)
        else:
            export(args, digest, tables)
    except (OSError, ValueError, TypeError, KeyError, ET.ParseError, OverflowError) as exc:
        parser.exit(2, f"fieldcut: {exc}\n")


if __name__ == "__main__":
    main()
