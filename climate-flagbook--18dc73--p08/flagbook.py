#!/usr/bin/env python3
"""Audit monthly GHCN-Daily records from a single offline station file."""
import argparse
import calendar
import csv
import hashlib
import json
import os
import re
import sys
import tempfile
from contextlib import ExitStack
from decimal import Decimal
from pathlib import Path

UNITS = {"PRCP": "mm", "TMAX": "degC", "TMIN": "degC"}
PRECIP_ZERO_STATES = {"H": "zero_with_precip_signal", "I": "no_precip_report", "P": "presumed_zero"}
DAILY = "station date element raw_value value unit mflag qflag sflag state source_line".split()
MONTHLY = ("station month element unit policy statistic calendar_days days_used missing_days "
           "flagged_present_days trace_days_used presumed_zero_days_used coverage_pct status observed_stat complete_month_value").split()


def unpack(raw, line_no, selected):
    try:
        row = raw.removesuffix(b"\n").removesuffix(b"\r").decode("ascii")
    except UnicodeDecodeError as exc:
        raise ValueError(f"line {line_no}: expected ASCII") from exc
    prefix = f"line {line_no}"
    if len(row) != 269 or not row.isprintable():
        raise ValueError(f"{prefix}: expected 269 printable fixed-width columns, got {len(row)}")
    if not re.fullmatch(r"[A-Za-z0-9_-]{11}[0-9]{6}[A-Z0-9]{4}", row[:21]):
        raise ValueError(f"{prefix}: invalid station, date or element fields")
    station, year, month, element = row[:11], int(row[11:15]), int(row[15:17]), row[17:21]
    if not year or not 1 <= month <= 12:
        raise ValueError(f"{prefix}: invalid year-month {row[11:17]}")
    key = station, f"{year:04}-{month:02}", element
    days = []
    if element in selected:
        count = calendar.monthrange(year, month)[1]
        for index in range(31):
            slot = row[21 + 8*index:29 + 8*index]
            if index >= count:
                if slot != "-9999   ":
                    raise ValueError(f"{prefix}, slot {index + 1}: malformed calendar padding")
                continue
            if not re.fullmatch(r" *-?[0-9]+", slot[:5]):
                raise ValueError(f"{prefix}, slot {index + 1}: invalid five-column integer")
            raw_value = int(slot[:5])
            mflag, qflag, sflag = (flag.strip() for flag in slot[5:])
            value = None if raw_value == -9999 else Decimal(raw_value).scaleb(-1)
            state = "missing" if value is None else "recorded"
            if value is not None and element == "PRCP" and mflag == "T":
                state = "trace"
            elif raw_value == 0 and element == "PRCP":
                state = PRECIP_ZERO_STATES.get(mflag, state)
            days.append(dict(station=station, date=f"{key[1]}-{index + 1:02}", element=element,
                             raw_value=raw_value, value=value, unit=UNITS[element], mflag=mflag,
                             qflag=qflag, sflag=sflag, state=state, source_line=line_no))
    return key, days


def summarize(key, days, policy):
    station, month, element = key
    present = [day for day in days if day["value"] is not None]
    flagged = sum(bool(day["qflag"]) for day in present)
    used = present if policy == "all" else [day for day in present if not day["qflag"]]
    if policy == "screened_without_presumed_zero":
        used = [day for day in used if day["state"] != "presumed_zero"]
    n = len(used)
    statistic = "sum" if element == "PRCP" else "mean"
    observed = ""
    if n:
        total = sum(day["value"] for day in used)
        observed = f"{total:.1f}" if statistic == "sum" else f"{total / n:.4f}"
    status = "empty" if not n else "partial"
    if n == len(days):
        status = "complete"
    return dict(station=station, month=month, element=element, unit=UNITS[element], policy=policy,
                statistic=statistic, calendar_days=len(days), days_used=n, missing_days=len(days)-len(present),
                flagged_present_days=flagged, trace_days_used=sum(d["state"] == "trace" for d in used),
                presumed_zero_days_used=sum(d["state"] == "presumed_zero" for d in used),
                coverage_pct=f"{100 * n / len(days):.2f}", status=status, observed_stat=observed,
                complete_month_value=observed if status == "complete" else "")


def export(source, output, selected, presumed_zero_sensitivity=False):
    if os.path.lexists(output):
        raise ValueError(f"output already exists: {output}; choose a new directory")
    seen = set()
    station = None
    count = 0
    rejected = 0
    total_lines = 0
    digest = hashlib.sha256()
    with source.open("rb") as stream, tempfile.TemporaryDirectory(dir=output.parent) as temporary:
        stage = Path(temporary) / "report"
        stage.mkdir()
        with ExitStack() as stack:
            writers = {}
            for name, fields in (("daily", DAILY), ("excluded", DAILY + ["reason"]), ("monthly", MONTHLY)):
                handle = stack.enter_context((stage / (name + ".csv")).open("w", encoding="utf-8", newline=""))
                writers[name] = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
                writers[name].writeheader()
            for total_lines, raw in enumerate(stream, 1):
                digest.update(raw)
                key, days = unpack(raw, total_lines, selected)
                if station is None:
                    station = key[0]
                if station != key[0]:
                    raise ValueError(f"line {total_lines}: station {key[0]} differs from {station}")
                if not days:
                    continue
                if key in seen:
                    raise ValueError(f"line {total_lines}: duplicate station, month and element {key}")
                seen.add(key)
                for day in days:
                    writers["daily"].writerow(day)
                    if day["value"] is None or day["qflag"]:
                        reason = "missing" if day["value"] is None else "quality"
                        writers["excluded"].writerow(dict(day, reason=reason))
                        rejected += 1
                policies = ["all", "screened"]
                if presumed_zero_sensitivity and key[2] == "PRCP":
                    policies.append("screened_without_presumed_zero")
                for policy in policies:
                    writers["monthly"].writerow(summarize(key, days, policy))
                count += len(days)
        if not seen:
            raise ValueError("no records for selected elements")
        report = dict(input_name=source.name, sha256=digest.hexdigest(), station=station,
                      selected=sorted(selected), source_lines=total_lines, selected_records=len(seen),
                      skipped_records=total_lines-len(seen), daily_rows=count, monthly_rows=2*len(seen),
                      screened_exclusions=rejected)
        if presumed_zero_sensitivity:
            report["additional_monthly_policy"] = "screened_without_presumed_zero"
            report["monthly_rows"] += sum(key[2] == "PRCP" for key in seen)
        (stage / "source.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        stage.rename(output)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="GHCN-Daily station .dly file")
    parser.add_argument("--out", required=True, type=Path, help="new report directory inside an existing parent")
    parser.add_argument("--element", choices=sorted(UNITS), action="append", help="repeat to select elements (default: all three)")
    parser.add_argument("--presumed-zero-sensitivity", action="store_true", help="compare how excluding presumed zeros changes PRCP coverage")
    args = parser.parse_args()
    try:
        report = export(args.source, args.out, set(args.element or UNITS), args.presumed_zero_sensitivity)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"flagbook: {exc}\n")
    print(f"{report['station']}: {report['daily_rows']} daily rows, {report['monthly_rows']} monthly rows, "
          f"{report['screened_exclusions']} screened exclusions -> {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
