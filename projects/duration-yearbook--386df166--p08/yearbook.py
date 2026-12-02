#!/usr/bin/env python3
"""Audit daily streamflow records and build duration curves for complete water years."""
import argparse
import calendar
import csv
import json
import re
import sys
from collections import Counter
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from statistics import median

DAY = timedelta(days=1)
GENERIC = {"station", "unit", "date", "flow"}
USGS = {"monitoring_location_id", "unit_of_measure", "time", "value",
        "parameter_code", "statistic_id", "approval_status", "time_series_id", "qualifier"}


def number(token, name):
    try:
        value = Decimal(token)
    except InvalidOperation:
        raise ValueError(f"{name}: invalid decimal {token!r}") from None
    if not value.is_finite() or value < 0:
        raise ValueError(f"{name}: expected a finite nonnegative value")
    return value


def read_daily(path):
    records, qualifiers = {}, Counter()
    station = unit = series = None
    with open(path, encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        fields = reader.fieldnames or []
        if len(set(fields)) != len(fields):
            raise ValueError("duplicate CSV field names")
        native = USGS.issubset(fields)
        if not native and not GENERIC.issubset(fields):
            raise ValueError("expected station,unit,date,flow or the USGS daily CSV schema")
        for row in reader:
            try:
                if None in row or any(value is None for value in row.values()):
                    raise ValueError("wrong number of columns")
                def field(key):
                    return row[key].strip()
                if native:
                    site, measure, when, raw = map(field, ("monitoring_location_id", "unit_of_measure", "time", "value"))
                    identity = field("time_series_id")
                    if field("parameter_code") != "00060" or field("statistic_id") != "00003":
                        raise ValueError("expected discharge 00060, daily mean 00003")
                    if not identity or (series is not None and series != identity):
                        raise ValueError("empty or mixed time_series_id")
                    series = identity
                else:
                    site, measure, when, raw = map(field, ("station", "unit", "date", "flow"))
                if not site or (station is not None and station != site):
                    raise ValueError("empty or mixed station")
                if not measure or (unit is not None and unit != measure):
                    raise ValueError("empty or mixed unit")
                station, unit = site, measure
                if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", when):
                    raise ValueError(f"expected YYYY-MM-DD, got {when!r}")
                day = date.fromisoformat(when)
                if not 2 <= day.year + (day.month >= 10) <= 9999:
                    raise ValueError("water year outside supported calendar")
                if day in records:
                    raise ValueError(f"duplicate date {when}")
                reason = None
                flow = None
                if native and field("approval_status") != "Approved":
                    reason = "unapproved"
                elif raw.upper() in {"", "NA"}:
                    reason = "NA"
                else:
                    flow = number(raw, "flow")
                    if native and field("qualifier"):
                        qualifiers[field("qualifier")] += 1
                records[day] = (flow, reason)
            except ValueError as error:
                raise ValueError(f"CSV line {reader.line_num}: {error}") from None
    if not records:
        raise ValueError("no daily records")
    return station, unit, records, qualifiers


def water_year(day):
    return day.year + (day.month >= 10)


def audit_year(year, records):
    start, end = date(year - 1, 10, 1), date(year, 9, 30)
    expected = (end - start).days + 1
    values, gaps = [], []
    for offset in range(expected):
        day = start + DAY * offset
        flow, issue = records.get(day, (None, "absent"))
        if issue is None:
            values.append(flow)
        elif gaps and gaps[-1]["reason"] == issue and gaps[-1]["through"] == (day - DAY).isoformat():
            gaps[-1]["through"] = day.isoformat()
            gaps[-1]["days"] += 1
        else:
            gaps.append({"from": day.isoformat(), "through": day.isoformat(), "days": 1, "reason": issue})
    leap = None
    if calendar.isleap(year):
        leap = records.get(date(year, 2, 29), (None, "absent"))[1] or "valid"
    ledger = {"water_year": year, "expected_days": expected, "valid_days": len(values),
              "zero_days": values.count(0), "leap_day": leap, "eligible": len(values) == expected, "gaps": gaps}
    return ledger, sorted(values, reverse=True)


def duration(ordered, percent):
    """Weibull plotting positions on descending order, bounded at observed endpoints."""
    rank = percent * (len(ordered) + 1) / 100
    if rank <= 1:
        return ordered[0]
    if rank >= len(ordered):
        return ordered[-1]
    lower = int(rank)
    return ordered[lower - 1] + (rank - lower) * (ordered[lower] - ordered[lower - 1])


def percentages(raw):
    grid = [number(token.strip(), "percent") for token in raw.split(",")]
    if any(p > 100 for p in grid) or len(set(grid)) != len(grid):
        raise ValueError("percent grid requires unique values from 0 through 100")
    return sorted(grid)


def report(station, unit, records, qualifiers, grid):
    ledger, complete = [], {}
    for year in range(water_year(min(records)), water_year(max(records)) + 1):
        line, values = audit_year(year, records)
        ledger.append(line)
        if line["eligible"]:
            complete[year] = values
    pooled = sorted((v for values in complete.values() for v in values), reverse=True)
    curves = []
    if pooled:
        for percent in grid:
            annual = {year: duration(values, percent) for year, values in complete.items()}
            curves.append({"exceedance_percent": percent, "period": duration(pooled, percent),
                           "typical": median(annual.values()), "annual": annual})
    return {"status": "ok" if complete else "no_complete_years", "station": station, "unit": unit,
            "method": "Weibull descending rank/(N+1), linear flow interpolation, endpoint clamp",
            "accepted_qualifiers_all_valid_rows": dict(qualifiers), "eligible_years": list(complete),
            "pooled_days": len(pooled), "ledger": ledger, "curves": curves}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="UTF-8 daily CSV")
    parser.add_argument("--percent", default="5,10,25,50,75,90,95", help="comma-separated exceedance percentages")
    args = parser.parse_args()
    try:
        grid = percentages(args.percent)
        output = report(*read_daily(args.input), grid)
    except (OSError, ValueError, csv.Error) as error:
        print(f"yearbook: {error}", file=sys.stderr)
        return 2
    print(json.dumps(output, default=str, indent=2, allow_nan=False))
    return 0 if output["eligible_years"] else 3


if __name__ == "__main__":
    raise SystemExit(main())
