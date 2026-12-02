"""Estimate growing degree-days from daily extreme and/or hourly station CSVs."""
import argparse
import csv
import json
import math
import sys
from datetime import date, datetime, time, timedelta
from pathlib import Path

DAY = timedelta(days=1)
HOUR = timedelta(hours=1)
METHODS = ("triangle", "sine", "hourly")


def above_threshold(tmin, tmax, threshold, shape):
    """Mean positive excess of the model temperature over one threshold."""
    midpoint = (tmin + tmax) / 2
    if threshold >= tmax:
        return 0.0
    if threshold <= tmin:
        return midpoint - threshold
    if shape == "triangle":
        return ((tmax - threshold) / (tmax - tmin)) * (tmax - threshold) / 2
    half_range = (tmax - tmin) / 2
    cos_angle = min(1.0, max(-1.0, (threshold - midpoint) / half_range))
    angle = math.acos(cos_angle)
    return ((midpoint - threshold) * angle + half_range * math.sin(angle)) / math.pi


def estimate(tmin, tmax, lower, upper, shape):
    if tmin > tmax or lower >= upper or shape not in ("triangle", "sine"):
        raise ValueError("invalid extrema, thresholds, or method")
    low_area = above_threshold(tmin, tmax, lower, shape)
    high_area = above_threshold(tmin, tmax, upper, shape)
    return min(upper - lower, max(0.0, low_area - high_area))


def segment(a, b, lower, upper):
    """Exact clipped area on a straight one-hour segment, in degree-hours."""
    cuts = [0.0, 1.0]
    for boundary in (lower, upper):
        if min(a, b) < boundary < max(a, b):
            cuts.append((boundary - a) / (b - a))
    cuts.sort()
    heat = lambda x: max(0.0, min(upper, a + x * (b - a)) - lower)
    return sum((y-x) * (heat(x)+heat(y)) / 2 for x, y in zip(cuts, cuts[1:]))


def parse_temp(raw):
    if raw is None:
        raise ValueError("short row")
    if raw.strip().upper() in ("", "NA"):
        return None
    n = float(raw)
    if not math.isfinite(n):
        raise ValueError("temperature must be finite, or blank/NA")
    return n


def parse_day(text):
    result = date.fromisoformat(text)
    if result.isoformat() != text:
        raise ValueError("expected date YYYY-MM-DD")
    return result


def parse_hour(text):
    stamp = datetime.fromisoformat(text)
    if stamp.tzinfo or stamp.time() != time(stamp.hour) or "T" not in text and " " not in text:
        raise ValueError("expected a whole hour on the station's fixed local standard clock")
    return stamp


def read_csv(path, hourly=False):
    rows = {}
    columns = ("time", "temp") if hourly else ("date", "tmin", "tmax")
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, strict=True)
        names = reader.fieldnames or []
        if not set(columns).issubset(names) or len(names) != len(set(names)):
            raise ValueError(f"{path}: expected unique columns including {','.join(columns)}")
        for row in reader:
            try:
                if None in row or any(row[c] is None for c in columns):
                    raise ValueError("wrong number of columns")
                key = parse_hour(row["time"]) if hourly else parse_day(row["date"])
                if key in rows:
                    raise ValueError(f"duplicate {key}")
                values = [parse_temp(row[c]) for c in columns[1:]]
                if not hourly and None not in values and values[0] > values[1]:
                    raise ValueError("tmin exceeds tmax")
                rows[key] = values[0] if hourly else tuple(values)
            except (TypeError, ValueError) as err:
                raise ValueError(f"{path}:{reader.line_num}: {err}") from err
    return rows


def coverage_range(daily, hourly):
    edges = list(daily)
    if hourly:
        first, last = min(hourly), max(hourly)
        end = last.date()
        if last.time() == time() and first < last:
            end -= DAY
        edges.extend((first.date(), end))
    return (min(edges), max(edges)) if edges else (None, None)


def evaluate(daily, hourly, start, end, lower, upper, unit, output_unit):
    scale = 1 if unit == output_unit else (1.8 if unit == "C" else 5/9)
    totals = {name: 0.0 for name in METHODS}
    counts = {name: 0 for name in METHODS}
    paired = {name: 0.0 for name in METHODS}
    paired_days = 0
    results = []
    for offset in range((end-start).days + 1):
        day = start + offset*DAY
        midnight = datetime.combine(day, time())
        hours = [hourly.get(midnight + h*HOUR) for h in range(25)]
        missing = [h for h, value in enumerate(hours) if value is None]
        valid_intervals = sum(a is not None and b is not None for a,b in zip(hours, hours[1:]))
        bounds = daily.get(day) if daily is not None else None
        if daily is None and not missing:
            bounds = (min(hours), max(hours))
            origin = "hourly_extrema"
        elif bounds is not None and None not in bounds:
            origin = "daily_extrema"
        else:
            origin = "missing_extrema"
        low, high = bounds or (None, None)
        estimates = {method: None for method in METHODS}
        if low is not None and high is not None:
            for method in ("triangle", "sine"):
                estimates[method] = scale * estimate(low, high, lower, upper, method)
        if not missing:
            estimates["hourly"] = scale * math.fsum(
                segment(a, b, lower, upper) for a, b in zip(hours, hours[1:])
            ) / 24
        row = {"date": day.isoformat(), "extrema_source": origin, "tmin_input": low, "tmax_input": high,
               "covered_hours": valid_intervals, "missing_points": ",".join(f"{h:02d}" for h in missing),
               **estimates}
        for key, value in estimates.items():
            if value is not None:
                totals[key] += value
                counts[key] += 1
            row[key+"_subtotal"] = totals[key] if counts[key] else None
        for model in ("triangle", "sine"):
            row[model+"_minus_hourly"] = (
                estimates[model]-estimates["hourly"]
                if estimates[model] is not None and estimates["hourly"] is not None else None
            )
        row["sine_minus_triangle"] = (estimates["sine"]-estimates["triangle"]
                                      if estimates["sine"] is not None else None)
        if all(x is not None for x in estimates.values()):
            paired_days += 1
            for key, value in estimates.items():
                paired[key] += value
        results.append(row)
    summary = {"start": start.isoformat(), "end": end.isoformat(), "calendar_days": len(results),
               "input_unit": unit, "degree_day_unit": output_unit, "lower": lower, "upper": upper,
               "cutoff": "horizontal", "valid_days": counts,
               "subtotals": {k: totals[k] if counts[k] else None for k in METHODS},
               "paired_days": paired_days, "paired_sums": {k: v if paired_days else None for k,v in paired.items()},
               "paired_bias": {k: paired[k]-paired["hourly"] if paired_days else None for k in METHODS[:2]}}
    return results, summary


def display(rows, summary):
    def fmt(x):
        return f"{x:8.3f}" if x is not None else "       —"
    print(f"Integral · {summary['lower']:g} to {summary['upper']:g} °{summary['input_unit']} · horizontal cutoff"
          f"    [°{summary['degree_day_unit']}·d]")
    print("Station day  Triang.     Sine   Hourly   Tri−obs Sine−obs  Hours")
    for r in rows:
        values = [r[k] for k in (*METHODS, "triangle_minus_hourly", "sine_minus_hourly")]
        print(r["date"], " ".join(fmt(x) for x in values), f" {r['covered_hours']:2d}/24")
    print("Subtotal  ", " ".join(fmt(summary["subtotals"][k]) for k in METHODS))
    print("Valid days", " ".join(f"{summary['valid_days'][k]:8d}" for k in METHODS))
    print(f"Paired {summary['paired_days']}/{summary['calendar_days']} days · sums of model minus hourly:"
          f" triangle {fmt(summary['paired_bias']['triangle']).strip()}, sine {fmt(summary['paired_bias']['sine']).strip()}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--daily", type=Path, help="CSV with date,tmin,tmax")
    parser.add_argument("--hourly", type=Path, help="point samples CSV with time,temp on a fixed standard clock")
    parser.add_argument("--lower", required=True, type=float)
    parser.add_argument("--upper", required=True, type=float, help="horizontal upper cutoff")
    parser.add_argument("--unit", required=True, choices=["C","F"], help="input temperatures and thresholds")
    parser.add_argument("--output-unit", choices=["C","F"], help="degree-day unit, defaults to input unit")
    parser.add_argument("--start", type=parse_day, help="first station date, inclusive")
    parser.add_argument("--end", type=parse_day, help="last station date, inclusive")
    parser.add_argument("--csv", type=Path, help="write one audit row per calendar date")
    parser.add_argument("--json", type=Path, help="write period subtotals, coverage, and paired comparisons")
    args = parser.parse_args(argv)
    try:
        if not (args.daily or args.hourly):
            raise ValueError("supply --daily or --hourly, or both")
        if not all(map(math.isfinite, (args.lower, args.upper))) or args.lower >= args.upper:
            raise ValueError("thresholds must be finite and lower < upper")
        paths = [p.resolve() for p in (args.csv, args.json) if p]
        if len(paths) != len(set(paths)) or any(p.resolve() in paths for p in (args.daily,args.hourly) if p):
            raise ValueError("choose separate input and output file paths")
        daily = read_csv(args.daily) if args.daily else None
        hourly = read_csv(args.hourly, hourly=True) if args.hourly else {}
        first, last = coverage_range(daily or {}, hourly)
        start, end = args.start or first, args.end or last
        if not start or not end or start > end:
            raise ValueError("supply a nonempty date interval with start <= end")
        rows, summary = evaluate(daily, hourly, start, end, args.lower, args.upper,
                                 args.unit, args.output_unit or args.unit)
        if args.csv:
            with args.csv.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, rows[0].keys(), lineterminator="\n")
                writer.writeheader()
                for row in rows:
                    writer.writerow({k: round(v, 8) if isinstance(v, float) else v for k,v in row.items()})
        if args.json:
            args.json.write_text(json.dumps(summary, indent=2, allow_nan=False)+"\n", encoding="utf-8")
        display(rows, summary)
    except (ValueError, OSError, csv.Error, OverflowError) as err:
        parser.exit(2, f"degree-slice: {err}\n")


if __name__ == "__main__":
    main()
