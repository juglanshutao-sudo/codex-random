#!/usr/bin/env python3
"""Audit daily streamflow records and build duration curves for complete water years."""
import argparse
import calendar
import csv
import json
import re
import sys
from bisect import bisect_left, bisect_right
from collections import Counter
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation, localcontext
from fractions import Fraction
from statistics import median

DAY = timedelta(days=1)
GENERIC = {"station", "unit", "date", "flow"}
USGS = {"monitoring_location_id", "unit_of_measure", "time", "value",
        "parameter_code", "statistic_id", "approval_status", "time_series_id", "qualifier"}


def number(token, name, signed=False):
    # Python Decimal also accepts underscores and non-ASCII digits. The input
    # format deliberately accepts only portable ASCII decimal notation.
    if len(token) > 128 or not re.fullmatch(r"[+-]?(?:[0-9]+(?:[.][0-9]*)?|[.][0-9]+)(?:[Ee][+-]?[0-9]+)?", token):
        raise ValueError(f"{name}: expected a finite decimal in ASCII notation")
    try:
        value = Decimal(token)
    except InvalidOperation:
        raise ValueError(f"{name}: invalid decimal {token!r}") from None
    if not value.is_finite() or (not signed and value < 0):
        raise ValueError(f"{name}: expected a finite nonnegative value")
    if len(value.as_tuple().digits) > 24 or not -100 <= value.as_tuple().exponent <= 100:
        raise ValueError(f"{name}: decimal precision or exponent outside supported range")
    return value


def read_daily(path, signed=False):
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
                    flow = number(raw, "flow", signed)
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
              "negative_days": sum(v < 0 for v in values), "zero_days": values.count(0), "leap_day": leap, "eligible": len(values) == expected, "gaps": gaps}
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


def threshold_grid(raw, signed):
    if raw is None:
        return []
    values = [number(token.strip(), "threshold", signed) for token in raw.split(",")]
    if len(set(values)) != len(values):
        raise ValueError("thresholds must be unique")
    return sorted(values)


def percent_text(ratio):
    scaled = 100 * Decimal(ratio.numerator) / Decimal(ratio.denominator)
    return str(scaled.quantize(Decimal("0.000001")))


def count_row(days, equal, total):
    return {"at_least_days": days, "equal_days": equal, "valid_days": total,
            "percent": percent_text(Fraction(days, total))}


def empirical(complete, thresholds):
    if not complete or not thresholds:
        return []
    ascending = {year: list(reversed(values)) for year, values in complete.items()}
    result = []
    for threshold in thresholds:
        annual, rates = {}, []
        all_days = all_equal = total = 0
        for year, values in ascending.items():
            left = bisect_left(values, threshold)
            matched = len(values) - left
            equal = bisect_right(values, threshold) - left
            annual[year] = count_row(matched, equal, len(values))
            rates.append(Fraction(matched, len(values)))
            all_days += matched
            all_equal += equal
            total += len(values)
        result.append({"threshold": threshold, "period": count_row(all_days, all_equal, total),
                       "typical_percent": percent_text(median(rates)), "annual": annual})
    return result


def report(station, unit, records, qualifiers, grid, thresholds, signed):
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
            "flow_domain": "signed" if signed else "nonnegative",
            "pooled_days": len(pooled), "ledger": ledger, "curves": curves,
            "threshold_exceedance": empirical(complete, thresholds)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="UTF-8 daily CSV")
    parser.add_argument("--percent", default="5,10,25,50,75,90,95", help="comma-separated exceedance percentages")
    parser.add_argument("--threshold", help="comma-separated discharge levels for direct counts of days >= level")
    parser.add_argument("--signed", action="store_true", help="allow signed daily mean flow (e.g. reverse flow)")
    args = parser.parse_args()
    try:
        grid = percentages(args.percent)
        thresholds = threshold_grid(args.threshold, args.signed)
        with localcontext() as context:
            context.prec = 512
            output = report(*read_daily(args.input, args.signed), grid, thresholds, args.signed)
    except (OSError, ValueError, csv.Error) as error:
        print(f"yearbook: {error}", file=sys.stderr)
        return 2
    print(json.dumps(output, default=str, indent=2, allow_nan=False))
    return 0 if output["eligible_years"] else 3


if __name__ == "__main__":
    raise SystemExit(main())
