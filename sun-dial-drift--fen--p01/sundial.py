#!/usr/bin/env python3
"""Compare equation-of-time estimates at 12 UT on a Gregorian date."""
import argparse
import calendar
import csv
from datetime import date, timedelta
import gzip
import io
import json
import math
from pathlib import Path
from statistics import fmean

ROOT = Path(__file__).resolve().parent
EPOCH = date(2000, 1, 1)
ECC = 0.01671


def harmonic(day):
    days = 366 if calendar.isleap(day.year) else 365
    phase = math.tau * (day - date(day.year, 1, 1)).days / days
    return 229.18 * (0.000075 + 0.001868 * math.cos(phase) - 0.032077 * math.sin(phase)
                     - 0.014615 * math.cos(2 * phase) - 0.040849 * math.sin(2 * phase))


def eccentric_anomaly(mean, e):
    """Compute the unique elliptic Kepler root for a principal mean anomaly."""
    angle = mean
    for _ in range(40):
        step = (angle - e * math.sin(angle) - mean) / (1 - e * math.cos(angle))
        angle -= step
        if abs(step) < 2e-14:
            return angle
    raise ArithmeticError("Kepler iteration did not converge")


def solar_model(day, e=ECC, tilt=None):
    if not 1800 <= day.year <= 2199:
        raise ValueError("choose a date in 1800–2199 (solar-coordinate model window)")
    if not 0 <= e <= 0.8 or (tilt is not None and not 0 <= tilt <= 85):
        raise ValueError("eccentricity must be in [0, 0.8] and tilt in [0, 85] degrees")
    days = (day - EPOCH).days
    mean = math.radians(math.remainder(357.529 + 0.98560028 * days, 360))
    mean_lon = math.radians((280.459 + 0.98564736 * days) % 360)
    obliquity = math.radians(23.439 - 0.00000036 * days if tilt is None else tilt)
    anomaly = eccentric_anomaly(mean, e)
    true = math.atan2(math.sqrt(1-e*e) * math.sin(anomaly), math.cos(anomaly) - e)
    longitude = mean_lon + true - mean
    ra = math.atan2(math.cos(obliquity) * math.sin(longitude), math.cos(longitude))
    correction = math.remainder(mean_lon - ra, math.tau)
    return 4 * math.degrees(correction)


def evaluate(day, e=ECC, tilt=None):
    base = harmonic(day)
    model = solar_model(day, e, tilt)
    return dict(date=day.isoformat(), harmonic_min=base, orbital_min=model,
                harmonic_minus_orbital_s=60 * (base - model))


def days_between(first, last):
    for offset in range((last-first).days + 1):
        yield first + timedelta(days=offset)


def reference_rows(path):
    raw = path.read_text().split("$$SOE\n")[1].split("$$EOE")[0]
    months = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
    for row in csv.reader(raw.splitlines()):
        stamp = row[0].strip().split()[0]
        yr, month, dy = stamp.split("-")
        day = date(int(yr), months.index(month)+1, int(dy))
        angle_hours, dut1_seconds = float(row[3]), float(row[4])
        yield day, angle_hours * 3600 - dut1_seconds


def summarize(rows):
    errors = [row["harmonic_minus_orbital_s"] for row in rows]
    peak = max(rows, key=lambda row: abs(row["harmonic_minus_orbital_s"]))
    return dict(days=len(rows), bias_s=fmean(errors), rms_s=math.sqrt(fmean(e*e for e in errors)),
                worst_date=peak["date"], max_abs_s=abs(peak["harmonic_minus_orbital_s"]),
                days_over_30s=sum(abs(e) > 30 for e in errors))


def write_csv(stream, rows):
    writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


def run_study(out, start=2000, end=2039):
    if not 1800 <= start <= end <= 2199:
        raise ValueError("choose an ordered year interval in 1800–2199")
    out.mkdir(parents=True, exist_ok=True)
    rows = [evaluate(day) for day in days_between(date(start, 1, 1), date(end, 12, 31))]
    with (out / "daily.csv.gz").open("wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as packed:
            with io.TextIOWrapper(packed, encoding="utf-8", newline="") as stream:
                write_csv(stream, rows)
    reference = []
    for day, expected in reference_rows(ROOT / "data/horizons-monthly.txt"):
        row = evaluate(day)
        reference.append(dict(date=day.isoformat(), horizons_s=expected,
                              harmonic_residual_s=60*row["harmonic_min"]-expected,
                              orbital_residual_s=60*row["orbital_min"]-expected))
    with (out / "ephemeris.csv").open("w", newline="") as stream:
        write_csv(stream, reference)
    report = summarize(rows)
    report.update(start_year=start, end_year=end,
                  jpl_dates=len(reference),
                  jpl_orbital_max_abs_s=max(abs(row["orbital_residual_s"]) for row in reference),
                  jpl_harmonic_max_abs_s=max(abs(row["harmonic_residual_s"]) for row in reference))
    report["H1_supported_on_interval"] = report["max_abs_s"] <= 30
    report["H2_supported_on_monthly_sample"] = report["jpl_orbital_max_abs_s"] <= 5
    (out / "summary.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="action", required=True)
    lookup = subs.add_parser("date", help="compare models at noon UT")
    lookup.add_argument("day", type=date.fromisoformat)
    lookup.add_argument("--eccentricity", type=float, default=ECC)
    lookup.add_argument("--tilt", type=float, help="fixed obliquity in degrees")
    study = subs.add_parser("study", help="run the daily comparison and monthly JPL check")
    study.add_argument("--start", type=int, default=2000)
    study.add_argument("--end", type=int, default=2039)
    study.add_argument("--out", type=Path, required=True)
    opts = parser.parse_args()
    try:
        if opts.action == "date":
            result = evaluate(opts.day, opts.eccentricity, opts.tilt)
        else:
            result = run_study(opts.out, opts.start, opts.end)
    except (ValueError, OSError) as err:
        parser.error(str(err))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
