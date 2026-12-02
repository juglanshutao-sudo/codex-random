#!/usr/bin/env python3
"""Post-review study of the separate orbital effects and independent ephemeris errors."""
import argparse
import json
from datetime import date, timedelta
from math import sqrt
from pathlib import Path
from statistics import fmean

from sundial import ROOT, ECC, days_between, harmonic, reference_rows, solar_model, write_csv


def control_rows(year=2024):
    for day in days_between(date(year, 1, 1), date(year, 12, 31)):
        orbital = solar_model(day)
        eccentricity = solar_model(day, ECC, 0)
        obliquity = solar_model(day, 0)
        zero = solar_model(day, 0, 0)
        yield dict(date=day.isoformat(), orbital_min=orbital,
                   eccentricity_only_min=eccentricity, tilt_only_min=obliquity,
                   both_zero_min=zero, interaction_min=orbital-eccentricity-obliquity+zero)


def match_table(name):
    rows = []
    for day, seconds in reference_rows(ROOT / "data" / f"horizons-{name}.txt"):
        h = harmonic(day) * 60
        o = solar_model(day) * 60
        rows.append(dict(date=day.isoformat(), jpl_s=seconds, harmonic_s=h, orbital_s=o,
                         harmonic_minus_jpl_s=h-seconds, orbital_minus_jpl_s=o-seconds))
    return rows


def describe(rows, field):
    worst = max(rows, key=lambda row: abs(row[field]))
    return dict(days=len(rows), bias_s=fmean(row[field] for row in rows),
                rms_s=sqrt(fmean(row[field]**2 for row in rows)),
                max_abs_s=abs(worst[field]), worst_date=worst["date"])


def crossings(rows, key):
    events = []
    for first, last in zip(rows, rows[1:]):
        low, high = first[key], last[key]
        if (low < 0 <= high) or (low > 0 >= high):
            offset = low / (low-high)
            events.append((date.fromisoformat(first["date"]), offset))
    return events


def crossing_table(rows):
    curves = {key: crossings(rows, key) for key in ("jpl_s", "harmonic_s", "orbital_s")}
    records = []
    for day, fraction in curves["jpl_s"]:
        record = dict(jpl_bracket_noon_utc=day.isoformat(), fraction_of_day=fraction)
        for key in ("harmonic_s", "orbital_s"):
            candidates = [(other-day).days + other_f-fraction for other, other_f in curves[key]]
            near = [delta for delta in candidates if abs(delta) <= 7]
            if len(near) != 1:
                raise ValueError(f"unmatched seasonal zero near {day} in {key}")
            record[key.split("_")[0]+"_offset_hours"] = 24 * near[0]
        records.append(record)
    return records


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    controls = list(control_rows())
    daily = match_table("daily")
    peak = match_table("peak")
    expected = [d.isoformat() for d in days_between(date(2023, 1, 1), date(2023, 12, 31))]
    if [row["date"] for row in daily] != expected:
        raise ValueError("incomplete or unordered 2023 holdout")
    if [row["date"] for row in peak] != ["2037-01-11", "2037-01-12"]:
        raise ValueError("unexpected peak sample dates")
    monthly = []
    for month in range(1, 13):
        group = [row for row in daily if int(row["date"][5:7]) == month]
        for model in ("harmonic", "orbital"):
            monthly.append(dict(month=month, model=model, **describe(group, model+"_minus_jpl_s")))
    events = crossing_table(daily)
    for name, rows in (("controls", controls), ("holdout", daily), ("by-month", monthly),
                       ("crossings", events), ("peak", peak)):
        with (out / f"{name}.csv").open("w", newline="") as stream:
            write_csv(stream, rows)
    report = dict(holdout={model: describe(daily, model+"_minus_jpl_s") for model in ("orbital","harmonic")},
                  harmonic_holdout_days_over_30s=sum(abs(r["harmonic_minus_jpl_s"]) > 30 for r in daily),
                  controls_minmax={key: [min(r[key] for r in controls), max(r[key] for r in controls)]
                                   for key in list(controls[0])[1:]}, crossings=events,
                  peak_forecast=peak[0])
    (out / "seasonal.json").write_text(json.dumps(report, indent=2)+"\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.out), indent=2))


if __name__ == "__main__":
    main()
