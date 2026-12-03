#!/usr/bin/env python3
"""Inspect, reshape and verify a legacy NWISweb RDB time-series snapshot."""
import argparse
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from collections import Counter, defaultdict
from contextlib import contextmanager
from dataclasses import dataclass
from zipfile import BadZipFile, ZIP_DEFLATED, ZipFile

SERIES = re.compile(r"([0-9]+)_([0-9]{5})(?:_([0-9]{5}))?")
TYPE = re.compile(r"[1-9][0-9]*[snd]", re.IGNORECASE | re.ASCII)
DESC = re.compile(r"#\s+(\d+)\s+(\d{5})\s+(?:(\d{5})\s+)?(.+)")
KEYS = ("agency_cd", "site_no", "datetime")
FIELDS = ("source_line", *KEYS, "tz_cd", "descriptor", "parameter", "statistic",
          "value_column", "value_position", "qualifier_column", "qualifier_position",
          "value_raw", "qualifier_raw", "value_status", "qualifier_status")
MEMBERS = ("manifest.json", "context.csv", "observations.csv")


class Invalid(ValueError):
    """Input falls outside the supported layout or violates archive consistency."""


@dataclass
class Series:
    value: int
    qualifier: int | None
    descriptor: str
    parameter: str
    statistic: str
    description: str


@dataclass
class Table:
    names: list
    types: list
    series: list
    ordinary: list
    layout: list
    rows: dict
    bom: bool
    digest: str


def read_table(raw):
    bom = raw.startswith(b"\xef\xbb\xbf")
    body = raw.decode("utf-8-sig")
    if "\x00" in body or re.search(r"\r(?!\n)", body):
        raise Invalid("expected UTF-8 RDB with LF or CRLF line endings")
    layout = []
    rows = {}
    header = types = None
    descriptions = {}
    for number, line in enumerate(io.StringIO(body, newline="\n"), 1):
        content = line.removesuffix("\n").removesuffix("\r")
        end = line[len(content):]
        if content.startswith("#") or content == "":
            layout.append([content, end])
            match = DESC.fullmatch(content)
            if match:
                descriptor, parameter, statistic, label = match.groups()
                descriptions[(descriptor, parameter, statistic or "")] = label.strip()
            continue
        cells = content.split("\t")
        if header is None:
            if len(set(cells)) != len(cells) or "" in cells:
                raise Invalid(f"line {number}: duplicate or empty column names")
            if missing := set(KEYS) - set(cells):
                raise Invalid(f"line {number}: missing required column(s): {', '.join(sorted(missing))}")
            header = cells
        elif len(cells) != len(header):
            raise Invalid(f"line {number}: expected {len(header)} fields, got {len(cells)}")
        elif types is None:
            if not all(TYPE.fullmatch(cell) for cell in cells):
                raise Invalid(f"line {number}: expected width/type definitions such as 15s or 14n")
            types = cells
        else:
            if cells == header or set(KEYS) <= set(cells):
                raise Invalid(f"line {number}: repeated header; supply one table per file")
            rows[number] = cells
            layout.append([None, end])
            continue
        layout.append([content, end])
    if header is None or types is None:
        raise Invalid("missing header or width/type row")
    positions = {name: index for index, name in enumerate(header)}
    series = []
    assigned = set()
    for index, name in enumerate(header):
        match = SERIES.fullmatch(name)
        if not match:
            continue
        descriptor, parameter, stat = match.groups()
        statistic = stat or ""
        q = positions.get(name + "_cd")
        description = descriptions.get((descriptor, parameter, statistic), "")
        series.append(Series(index, q, descriptor, parameter, statistic, description))
        assigned.add(index)
        if q is not None:
            assigned.add(q)
    ordinary = [i for i in range(len(header)) if i not in assigned]
    for i in ordinary:
        name = header[i]
        if name[:1].isdigit() or (name.endswith("_cd") and name not in ("agency_cd", "tz_cd")):
            raise Invalid(f"unrecognized series or unpaired qualifier column {name!r}")
    if not series:
        raise Invalid("no time-series columns of form DD_PARAMETER[_STATISTIC]")
    return Table(header, types, series, ordinary, layout, rows, bom, hashlib.sha256(raw).hexdigest())


def observations(table):
    indices = [table.names.index(key) for key in KEYS]
    timezone = table.names.index("tz_cd") if "tz_cd" in table.names else None
    for number, cells in table.rows.items():
        for s in table.series:
            q = s.qualifier
            value = cells[s.value]
            yield [str(number), *(cells[i] for i in indices), cells[timezone] if timezone is not None else "",
                   s.descriptor, s.parameter, s.statistic, table.names[s.value], str(s.value + 1),
                   table.names[q] if q is not None else "", str(q + 1) if q is not None else "",
                   value, cells[q] if q is not None else "", "blank" if value == "" else "present",
                   "no-column" if q is None else ("blank" if cells[q] == "" else "present")]


def write_csv(stream, header, rows):
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)


def archive_csv(archive, name, header, rows):
    with archive.open(name, "w") as binary, io.TextIOWrapper(binary, encoding="utf-8", newline="") as out:
        write_csv(out, header, rows)


def archive_table(table, target):
    context_columns = [table.names[i] for i in table.ordinary]
    context = ([str(n), *(row[i] for i in table.ordinary)] for n, row in table.rows.items())
    manifest = dict(format="gage-columns/1", sha256=table.digest, bom=table.bom,
                    layout=table.layout, columns=table.names, types=table.types)
    with ZipFile(target, "w", compression=ZIP_DEFLATED) as archive:
        archive.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
        archive_csv(archive, "context.csv", ["source_line", *context_columns], context)
        archive_csv(archive, "observations.csv", FIELDS, observations(table))


def load_csv(archive, name):
    # The writer accepts long source cells. A decoded field cannot contain
    # more characters than the uncompressed CSV member has UTF-8 bytes.
    previous = csv.field_size_limit()
    csv.field_size_limit(max(previous, archive.getinfo(name).file_size))
    try:
        with archive.open(name) as binary, io.TextIOWrapper(binary, encoding="utf-8", newline="") as source:
            return list(csv.reader(source, strict=True))
    finally:
        csv.field_size_limit(previous)


def rebuild(path):
    with ZipFile(path) as archive:
        if sorted(archive.namelist()) != sorted(MEMBERS):
            raise Invalid("archive must contain manifest.json, context.csv and observations.csv exactly once")
        m = json.loads(archive.read("manifest.json"))
        context = load_csv(archive, "context.csv")
        obs = load_csv(archive, "observations.csv")
    if not isinstance(m, dict) or m.get("format") != "gage-columns/1":
        raise Invalid("unsupported archive format")
    if not isinstance(m.get("bom"), bool) or not isinstance(m.get("layout"), list):
        raise Invalid("invalid layout or UTF-8 signature")
    layout = m["layout"]
    skeleton = []
    numbers = []
    for n, entry in enumerate(layout, 1):
        if not isinstance(entry, list) or len(entry) != 2:
            raise Invalid("invalid physical line in manifest")
        content, end = entry
        if end not in ("\r\n", "\n", "") or (not end and n < len(layout)):
            raise Invalid(f"line {n}: invalid line ending")
        if content is None:
            numbers.append(n)
        elif isinstance(content, str) and "\r" not in content and "\n" not in content:
            skeleton.append(content + end)
        else:
            raise Invalid(f"line {n}: invalid literal")
    table = read_table("".join(skeleton).encode())
    if table.rows or table.names != m.get("columns") or table.types != m.get("types"):
        raise Invalid("schema mismatch in manifest")
    if not context or context[0] != ["source_line", *(table.names[i] for i in table.ordinary)]:
        raise Invalid("unexpected context.csv columns")
    if not obs or obs[0] != list(FIELDS):
        raise Invalid("unexpected observations.csv columns")
    if len(context) - 1 != len(numbers) or len(obs) - 1 != len(numbers) * len(table.series):
        raise Invalid("missing or extra context or observation rows")
    row_index = 1
    value_offset, qualifier_offset = FIELDS.index("value_raw"), FIELDS.index("qualifier_raw")
    for n, ctx in zip(numbers, context[1:]):
        if len(ctx) != len(table.ordinary) + 1 or ctx[0] != str(n):
            raise Invalid(f"line {n}: invalid context row")
        cells = [""] * len(table.names)
        for i, value in zip(table.ordinary, ctx[1:]):
            cells[i] = value
        for s in table.series:
            record = obs[row_index]
            row_index += 1
            if len(record) != len(FIELDS):
                raise Invalid(f"line {n}: invalid observation field count")
            cells[s.value] = record[value_offset]
            if s.qualifier is not None:
                cells[s.qualifier] = record[qualifier_offset]
        if any(any(c in cell for c in "\r\n\t") for cell in cells):
            raise Invalid(f"line {n}: a cell contains a record or field delimiter")
        table.rows[n] = cells
    for expected, stored in zip(observations(table), obs[1:]):
        if expected != stored:
            raise Invalid(f"line {expected[0]}: inconsistent observation for {expected[7]}")
    parts = [(text if text is not None else "\t".join(table.rows[n])) + end
             for n, (text, end) in enumerate(layout, 1)]
    raw = (b"\xef\xbb\xbf" if m["bom"] else b"") + "".join(parts).encode("utf-8")
    if hashlib.sha256(raw).hexdigest() != m.get("sha256"):
        raise Invalid("reconstructed source SHA-256 does not match manifest")
    return raw


@contextmanager
def new_file(path):
    # Publish only a finished file; link(2) fails atomically if the name exists.
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".gage-", delete=False) as handle:
        temporary = Path(handle.name)
    try:
        yield temporary
        os.link(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def inspect(table):
    print(f"{len(table.rows)} source rows | {len(table.series)} series | SHA-256 {table.digest}")
    for s in table.series:
        q = s.qualifier
        value = table.names[s.value]
        print(f"\n{value}  [column {s.value + 1}, {table.types[s.value]}]")
        print(f"  DD {s.descriptor}  parameter {s.parameter}  statistic {s.statistic or '(none)'}")
        if s.description:
            print(f"  {s.description}")
        print(f"  empty values: {sum(row[s.value] == '' for row in table.rows.values())}")
        if q is None:
            print("  qualifier column absent")
        else:
            counts = Counter(row[q] for row in table.rows.values())
            print(f"  {table.names[q]}  [column {q + 1}]  {json.dumps(counts, ensure_ascii=False)}")



MATCH_FIELDS = ("agency_cd", "site_no", "datetime", "tz_cd", "tz_status",
                "descriptor", "parameter", "statistic")
SIDE_FIELDS = ("source_line", "value_position", "qualifier_position", "value_raw",
               "qualifier_raw", "qualifier_status")
CHANGE_FIELDS = ("change", *MATCH_FIELDS,
                 *(f"{side}_{field}" for side in ("before", "after") for field in SIDE_FIELDS))


@dataclass(frozen=True)
class Occurrence:
    source_line: str
    value_position: str
    qualifier_position: str
    value_raw: str
    qualifier_raw: str
    qualifier_status: str

    def report_cells(self):
        return [getattr(self, name) for name in SIDE_FIELDS]


def comparison_index(path):
    table = read_table(rebuild(path))
    by_identity = defaultdict(list)
    has_zone = "tz_cd" in table.names
    for fields in observations(table):
        row = dict(zip(FIELDS, fields))
        row["tz_status"] = ("present" if row["tz_cd"] else "blank") if has_zone else "no-column"
        key = tuple(row[name] for name in MATCH_FIELDS)
        by_identity[key].append(Occurrence(**{name: row[name] for name in SIDE_FIELDS}))
    return table.digest, by_identity


def identify_change(before, after):
    if before is None:
        return "added"
    if after is None:
        return "removed"
    value = before.value_raw != after.value_raw
    qualifier = (before.qualifier_status, before.qualifier_raw) != (after.qualifier_status, after.qualifier_raw)
    if value and qualifier:
        return "value+qualifier"
    if value:
        return "value"
    return "qualifier" if qualifier else "unchanged"


def compare(before_path, after_path):
    before_digest, before = comparison_index(before_path)
    after_digest, after = comparison_index(after_path)
    counts = Counter()
    blank_side = [""] * len(SIDE_FIELDS)
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(CHANGE_FIELDS)
    for key in sorted(before.keys() | after.keys()):
        old, new = before.get(key, []), after.get(key, [])
        # Names, local timestamp, and zone survive row/column moves. A
        # repeated identifier gives no evidence of which occurrence replaced which.
        if any(not cell.strip() for cell in key[:len(KEYS)]):
            change = "incomplete-key"
        elif len(old) > 1 or len(new) > 1:
            change = "ambiguous"
        else:
            first = old[0] if old else None
            second = new[0] if new else None
            change = identify_change(first, second)
            if change != "unchanged":
                writer.writerow([change, *key, *(first.report_cells() if first else blank_side),
                                 *(second.report_cells() if second else blank_side)])
            counts[change] += 1
            continue
        counts[change] += 1
        for item in old:
            writer.writerow([change, *key, *item.report_cells(), *blank_side])
        for item in new:
            writer.writerow([change, *key, *blank_side, *item.report_cells()])
    print(f"before SHA-256 {before_digest}\nafter  SHA-256 {after_digest}", file=sys.stderr)
    print(f"{sum(counts.values())} observation keys | {json.dumps(counts, sort_keys=True)}", file=sys.stderr)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, help_text in (("inspect", "列出序列、原列位置、标记计数及来源摘要"),
                            ("csv", "将观测长表写入标准输出"), ("export", "保存含长表的可恢复 ZIP"),
                            ("verify", "核验 ZIP 中的来源信息与 SHA-256"), ("restore", "从 ZIP 重建原始 RDB 文件")):
        cmd = sub.add_parser(name, help=help_text, description=help_text)
        cmd.add_argument("input", type=Path)
        if name in ("restore", "export"):
            cmd.add_argument("output", type=Path)
    diff = sub.add_parser("compare", help="比较两份存档的观测值与限定符，输出 CSV")
    diff.add_argument("before", type=Path, help="较早的 Gage Columns ZIP")
    diff.add_argument("after", type=Path, help="较晚的 Gage Columns ZIP")
    args = parser.parse_args()
    try:
        if args.command == "compare":
            compare(args.before, args.after)
        elif args.command in ("restore", "verify"):
            raw = rebuild(args.input)
            if args.command == "restore":
                with new_file(args.output) as p:
                    p.write_bytes(raw)
            print(f"verified {len(raw)} source bytes | SHA-256 {hashlib.sha256(raw).hexdigest()}")
        else:
            table = read_table(args.input.read_bytes())
            if args.command == "inspect":
                inspect(table)
            elif args.command == "csv":
                write_csv(sys.stdout, FIELDS, observations(table))
            else:
                with new_file(args.output) as p:
                    archive_table(table, p)
                print(f"saved {len(table.rows) * len(table.series)} observations to {args.output}")
    except (OSError, ValueError, BadZipFile, csv.Error) as exc:
        parser.exit(2, f"gage: {exc}\n")


if __name__ == "__main__":
    main()
