#!/usr/bin/env python3
"""Audit the original records of a single-period hourly EnergyPlus EPW."""
import argparse
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
import csv
from dataclasses import dataclass
from datetime import date, timedelta
import hashlib
import io
import itertools
import json
import math
import os
from pathlib import Path
import re
import sys
import tempfile


# EPW values are ASCII decimals, independent of Python's literal syntax.
DECIMAL = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")
INTEGER = re.compile(r"[+-]?[0-9]+")


def ascii_integer(raw):
    token = raw.strip()
    if not INTEGER.fullmatch(token):
        raise ValueError(f"expected an ASCII integer, got {raw!r}")
    return int(token)


@dataclass(frozen=True)
class Field:
    column: int  # zero based
    unit: str
    threshold: float
    low: float
    high: float = math.inf
    open_bounds: bool = False

    def status(self, raw):
        token = raw.strip()
        if not token:
            return "blank"
        if not DECIMAL.fullmatch(token):
            return "invalid"
        value = float(token)
        if not math.isfinite(value):
            return "invalid"
        if value >= self.threshold:
            return "sentinel"
        in_bounds = (self.low < value < self.high if self.open_bounds
                     else self.low <= value <= self.high)
        return "ok" if in_bounds else "invalid"


FIELDS = {
    "dry_bulb": Field(6, "°C", 99.9, -70, 70, True),
    "dew_point": Field(7, "°C", 99.9, -70, 70, True),
    "humidity": Field(8, "%", 999, 0, 110),
    "pressure": Field(9, "Pa", 999999, 31000, 120000, True),
    "infrared": Field(12, "Wh/m²", 9999, 0),
    "global_horizontal": Field(13, "Wh/m²", 9999, 0),
    "direct_normal": Field(14, "Wh/m²", 9999, 0),
    "diffuse_horizontal": Field(15, "Wh/m²", 9999, 0),
    "wind_direction": Field(20, "°", 999, 0, 360),
    "wind_speed": Field(21, "m/s", 999, 0, 40),
}
HEADERS = ("LOCATION", "DESIGN CONDITIONS", "TYPICAL/EXTREME PERIODS",
           "GROUND TEMPERATURES", "HOLIDAYS/DAYLIGHT SAVINGS", "COMMENTS 1",
           "COMMENTS 2", "DATA PERIODS")
STATES = ("ok", "absent", "duplicate", "sentinel", "blank", "invalid")


def label(key):
    month, day, hour = key
    return f"{month:02}/{day:02} H{hour:02}"


def period_axis(start, end, leap):
    year = 2000 if leap else 2001

    def day_number(token):
        match = re.fullmatch(r"\s*([0-9]{1,2})\s*/\s*([0-9]{1,2})\s*", token)
        if not match:
            raise ValueError(f"line 8: expected M/D for a single typical cycle, got {token!r}")
        try:
            return date(year, *map(int, match.groups())).timetuple().tm_yday - 1
        except ValueError as error:
            raise ValueError(f"line 8: invalid date {token!r} for declared calendar") from error

    first, last = day_number(start), day_number(end)
    days = 366 if leap else 365
    slots = []
    for offset in range((last - first) % days + 1):
        when = date(year, 1, 1) + timedelta(days=(first + offset) % days)
        slots.extend((when.month, when.day, h) for h in range(1, 25))
    return slots


def parse(data):
    try:
        source = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        source = data.decode("latin-1")
    lines = re.split(r"\r\n|[\r\n]", source)
    if lines[-1] == "":
        lines.pop()

    def row_at(number):
        try:
            return next(csv.reader([lines[number - 1]], strict=True))
        except (IndexError, csv.Error) as error:
            raise ValueError(f"line {number}: missing or malformed CSV record") from error

    headers = []
    for number, kind in enumerate(HEADERS, 1):
        row = row_at(number)
        aliases = (kind, "HOLIDAYS/DAYLIGHT SAVING") if number == 5 else (kind,)
        if not row or row[0].strip().upper() not in aliases:
            raise ValueError(f"line {number}: expected {kind}")
        headers.append(row)
    location, holidays, period = headers[0], headers[4], headers[7]
    if len(location) < 10:
        raise ValueError("line 1: incomplete LOCATION")
    if len(holidays) < 2 or holidays[1].strip().lower() not in ("yes", "no"):
        raise ValueError("line 5: expected Yes/No leap-year flag")
    if len(period) < 3 or period[1].strip() != "1":
        raise ValueError("line 8: only one DATA PERIOD is supported")
    if period[2].strip() != "1":
        raise ValueError("line 8: only hourly files (1 record per hour) are supported")
    if len(period) != 7:
        raise ValueError("line 8: expected seven DATA PERIODS fields")
    leap = holidays[1].strip().lower() == "yes"
    axis = period_axis(period[5], period[6], leap)
    position = {key: i for i, key in enumerate(axis)}
    records = defaultdict(list)
    inversions = []
    previous = None
    for number in range(9, len(lines) + 1):
        row = row_at(number)
        if len(row) != 35:
            raise ValueError(f"line {number}: expected 35 EPW columns, found {len(row)}")
        try:
            year, m, d, h, minute = map(ascii_integer, row[:5])
        except ValueError as error:
            raise ValueError(f"line {number}: noninteger time coordinate") from error
        key = (m, d, h)
        if not 1 <= year <= 9999 or key not in position:
            raise ValueError(f"line {number}: invalid or out-of-period time coordinate {row[:4]}")
        if minute not in (0, 60):
            raise ValueError(f"line {number}: hourly audit supports EPW minute 60 or legacy 0")
        idx = position[key]
        if previous is not None and idx < previous:
            inversions.append(dict(line=number, slot=label(key),
                                   preceding_line=number - 1, preceding_slot=label(axis[previous])))
        records[idx].append((number, year, row))
        previous = idx
    info = dict(station=location[1], wmo=location[5], period=period[3],
                first_slot=label(axis[0]), last_slot=label(axis[-1]), leap=leap,
                input_rows=len(lines) - 8, expected_hours=len(axis),
                sha256=hashlib.sha256(data).hexdigest())
    return info, axis, records, inversions


def audit(data, fields, months, *, repairs=False):
    info, axis, records, inversions = parse(data)
    occupied = sorted(records)
    chosen = [i for i, key in enumerate(axis) if key[0] in months]
    if not chosen:
        raise ValueError("selected months do not intersect the declared data period")

    def line_numbers(idx):
        return [r[0] for r in records.get(idx, ())]

    def issue(kind, field, first, last):
        item = dict(kind=kind, field=field, start=label(axis[first]), end=label(axis[last]),
                    hours=last - first + 1, start_lines=line_numbers(first),
                    end_lines=line_numbers(last))
        if kind == "absent":
            left = bisect_left(occupied, first) - 1
            right = bisect_right(occupied, last)
            item["previous_lines"] = line_numbers(occupied[left]) if left >= 0 else []
            item["next_lines"] = line_numbers(occupied[right]) if right < len(occupied) else []
        return item

    def grouped(values, field):
        # Include index offset in the key so disjoint month filters split a run.
        result = []
        for (_, status), group in itertools.groupby(enumerate(values),
                key=lambda item: (item[1][0] - item[0], item[1][1])):
            if status in ("ok", "present"):
                continue
            indices = [entry[0] for _, entry in group]
            result.append(issue(status, field, indices[0], indices[-1]))
        return result

    topology = {}
    duplicates = []
    for idx in chosen:
        recs = records.get(idx, ())
        topology[idx] = "absent" if not recs else "duplicate" if len(recs) > 1 else "present"
        if len(recs) > 1:
            duplicates.append(dict(slot=label(axis[idx]), records=[
                dict(line=n, year=y, values={name: row[FIELDS[name].column] for name in fields})
                for n, y, row in recs]))
    issues = grouped(topology.items(), None)
    monthly = []
    plan = defaultdict(dict)
    for name in fields:
        counts = defaultdict(Counter)
        field_status = []
        spec = FIELDS[name]
        for idx, structural in topology.items():
            status = structural
            if status == "present":
                status = spec.status(records[idx][0][2][spec.column])
            if repairs and status != "ok":
                plan[idx][name] = status
            counts[axis[idx][0]][status] += 1
            field_status.append((idx, status if structural == "present" else "ok"))
        issues.extend(grouped(field_status, name))
        for month, counter in counts.items():
            total = sum(counter.values())
            monthly.append(dict(month=month, field=name, expected=total,
                                **{key: counter[key] for key in STATES},
                                coverage_pct=round(100 * counter["ok"] / total, 3)))
    if repairs:
        return repair_csv(plan, axis, records)
    return dict(source=info, fields={f: dict(column=FIELDS[f].column + 1, unit=FIELDS[f].unit)
                                    for f in fields},
                monthly=monthly, issues=issues, duplicates=duplicates,
                file_order_reversals=inversions)


def repair_csv(plan, axis, records):
    """One supplier worksheet row per affected hour, ranked in contiguous windows."""
    occupied = sorted(records)
    grouped_windows = []
    # Equal signatures separated by a healthy (or filtered) hour form distinct windows.
    ordered = sorted(plan)
    for (_, signature), group in itertools.groupby(
            enumerate(ordered), key=lambda p: (p[1] - p[0], tuple(plan[p[1]].items()))):
        indices = [idx for _, idx in group]
        group_size = len(indices) * len(signature)
        grouped_windows.append((group_size, indices, dict(signature)))
    grouped_windows.sort(key=lambda w: (-w[0], w[1][0]))

    out = io.StringIO(newline="")
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["window_rank", "window_affected_field_hours", "window_hours", "slot",
                     "affected_fields", "reasons_json", "source_rows_json",
                     "previous_lines", "next_lines"])
    for rank, (impact, indices, reasons) in enumerate(grouped_windows, 1):
        for idx in indices:
            source_rows = []
            for n, year, raw in records.get(idx, ()):
                source_rows.append(dict(line=n, year=year, raw={
                    name: raw[FIELDS[name].column] for name in reasons}))
            before = after = ""
            if not source_rows:
                pos = bisect_left(occupied, idx)
                if pos:
                    before = " ".join(str(n) for n, _, _ in records[occupied[pos - 1]])
                if pos < len(occupied):
                    after = " ".join(str(n) for n, _, _ in records[occupied[pos]])
            writer.writerow([rank, impact, len(indices), label(axis[idx]), len(reasons),
                             json.dumps(reasons, separators=(",", ":")),
                             json.dumps(source_rows, ensure_ascii=False, separators=(",", ":")),
                             before, after])
    return out.getvalue()


def render(report):
    source = report["source"]
    rows = [f"{source['station']} · WMO {source['wmo']} · {source['first_slot']} … {source['last_slot']}",
            "month field             expected   ok absent duplicate sentinel blank invalid coverage"]
    for item in report["monthly"]:
        nums = " ".join(f"{item[k]:>5}" for k in ("expected", *STATES))
        rows.append(f"{item['month']:02}    {item['field']:<18}{nums}   {item['coverage_pct']:7.3f}%")
    rows.append("缺口与原文件物理行号（小时标签为 EPW 1–24）")
    for item in report["issues"]:
        at = f"{item['start_lines']} → {item['end_lines']}"
        if item["kind"] == "absent":
            at = f"缺口前 {item['previous_lines']} / 后 {item['next_lines']}"
        rows.append(f"{item['kind']} {item['field'] or '(timeline)'}  {item['start']} … "
                    f"{item['end']}  {item['hours']} h  {at}")
    for item in report["duplicates"]:
        rows.append(f"重复 {item['slot']} " + ", ".join(f"L{r['line']} ({r['year']})" for r in item["records"]))
    for r in report["file_order_reversals"]:
        rows.append(f"原文件逆序 L{r['preceding_line']} {r['preceding_slot']} → L{r['line']} {r['slot']}")
    return "\n".join(rows)


def write_report(path, content, source):
    if path.resolve() == source.resolve() or (path.exists() and path.samefile(source)):
        raise ValueError("output must be different from the input EPW")
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent,
                                     delete=False) as out:
        temp = out.name
    try:
        Path(temp).write_text(content, encoding="utf-8")
        os.replace(temp, path)
    finally:
        Path(temp).unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("epw", type=Path)
    parser.add_argument("--fields", metavar="NAME,...", default=",".join(FIELDS),
                        help="comma separated: " + ", ".join(FIELDS))
    parser.add_argument("--months", metavar="M,...", default=",".join(map(str, range(1, 13))))
    parser.add_argument("--format", choices=["text", "json", "repair-csv"], default="text")
    parser.add_argument("-o", "--output", type=Path, help="UTF-8 report (default: stdout)")
    args = parser.parse_args(argv)
    try:
        fields = list(dict.fromkeys(x.strip() for x in args.fields.split(",")))
        if any(f not in FIELDS for f in fields):
            raise ValueError("unknown field; choices: " + ", ".join(FIELDS))
        months = {ascii_integer(m) for m in args.months.split(",")}
        if not months <= set(range(1, 13)):
            raise ValueError("months must be 1..12")
        data = args.epw.read_bytes()
        if args.format == "repair-csv":
            content = audit(data, fields, months, repairs=True)
        else:
            report = audit(data, fields, months)
            content = (json.dumps(report, ensure_ascii=False, indent=2)
                       if args.format == "json" else render(report)) + "\n"
        if args.output:
            write_report(args.output, content, args.epw)
        else:
            sys.stdout.write(content)
    except (ValueError, OSError) as error:
        parser.exit(2, f"epw-gaps: {error}\n")


if __name__ == "__main__":
    main()
