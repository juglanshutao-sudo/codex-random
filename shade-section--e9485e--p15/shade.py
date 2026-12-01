"""Estimate direct-beam exposure of a vertical window. See README.md."""
import argparse
import csv
from datetime import date, datetime, time, timedelta, timezone
import json
from math import isfinite
from pathlib import Path
import sys
import tempfile

from model import Geometry, exposure, solar_position
from drawing import diagram

FIELDS = ["local_time", "altitude_deg", "azimuth_deg", "state", "overhang_shadow_m2",
          "direct_sun_m2", "direct_fraction"]
KEYS = {"site", "latitude", "longitude", "utc_offset_hours", "dates",
        "step_minutes", "section_time", *Geometry.__annotations__}


def read_input(path):
    values = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(values, dict) or set(values) != KEYS:
        raise ValueError(f"input requires exactly these keys: {', '.join(sorted(KEYS))}")
    if not isinstance(values["site"], str) or not values["site"].strip():
        raise ValueError("site requires a name")
    for key in {"latitude", "longitude", "utc_offset_hours", *Geometry.__annotations__}:
        val = values[key]
        if type(val) not in (float, int) or not isfinite(val):
            raise ValueError(f"{key} requires a finite number")
    for key, lower, upper in (("latitude", -90, 90), ("longitude", -180, 180),
                              ("utc_offset_hours", -14, 14), ("facade_azimuth_deg", 0, 360)):
        if not lower <= values[key] <= upper:
            raise ValueError(f"{key} must lie between {lower} and {upper}")
    for key in ("height_m", "width_m", "overhang_width_m"):
        if not 0.001 <= values[key] <= 1000:
            raise ValueError(f"{key} must be between 0.001 and 1000 metres")
    for key in ("depth_m", "gap_m"):
        if not 0 <= values[key] <= 1000:
            raise ValueError(f"{key} must be between 0 and 1000 metres")
    if abs(values["center_offset_m"]) > 1000:
        raise ValueError("absolute center_offset_m exceeds 1000 metres")
    step = values["step_minutes"]
    if type(step) is not int or not 1 <= step <= 120 or 1440 % step:
        raise ValueError("step_minutes must divide 1440 and lie between 1 and 120")
    if not isinstance(values["dates"], list) or not values["dates"]:
        raise ValueError("dates requires at least one date")
    dates = [date.fromisoformat(d) for d in values["dates"]]
    if len(set(dates)) != len(dates) or any(not 1900 <= d.year <= 2100 for d in dates):
        raise ValueError("use distinct dates between 1900 and 2100")
    section = time.fromisoformat(values["section_time"])
    if section.tzinfo or section.second or section.microsecond:
        raise ValueError("section_time must be local HH:MM")
    zone = timezone(timedelta(hours=values["utc_offset_hours"]))
    return values, Geometry(**{k: values[k] for k in Geometry.__annotations__}), dates, section, zone


def observe(g, instant, v):
    alt, az = solar_position(instant, v["latitude"], v["longitude"])
    result = exposure(g, alt, az)
    return alt, az, result


def locate_direct_intervals(midnight, direct_at):
    """Bracket state changes on a one-minute grid; bisect to a quarter second."""
    def transition(first, last, previous):
        while (last - first).total_seconds() > .25:
            mid = first + (last - first) / 2
            if direct_at(mid) == previous:
                first = mid
            else:
                last = mid
        return first + (last - first) / 2

    previous = direct_at(midnight)
    start = midnight if previous else None
    intervals = []
    last = midnight
    for minute in range(1, 1441):
        instant = midnight + timedelta(minutes=minute)
        current = direct_at(instant)
        if current != previous:
            boundary = transition(last, instant, previous)
            if current:
                start = boundary
            else:
                intervals.append((start, boundary))
                start = None
        previous, last = current, instant
    if start is not None:
        intervals.append((start, last))
    return intervals


def render_bundle(settings, output):
    v, g, dates, section, zone = settings
    summaries = []
    step = v["step_minutes"]
    area = g.width_m * g.height_m
    for day in dates:
        midnight = datetime.combine(day, time(), zone)
        records = []
        fractions = []
        for minute in range(0, 1440, step):
            instant = midnight + timedelta(minutes=minute + step / 2)
            alt, az, result = observe(g, instant, v)
            fraction = result.sunlit / area
            fractions.append(fraction)
            records.append([instant.isoformat(), round(alt, 6), round(az, 6), result.state,
                            round(result.shaded, 8), round(result.sunlit, 8), round(fraction, 8)])
        with (output / f"{day}.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(FIELDS)
            writer.writerows(records)
        snap = datetime.combine(day, section, zone)
        alt, az, result = observe(g, snap, v)
        diagram(output / f"{day}.svg", v, g, snap, alt, az, result, fractions)
        intervals = []
        start = None
        for i, fraction in enumerate(fractions + [0]):
            if fraction > 0 and start is None:
                start = i
            if fraction == 0 and start is not None:
                bounds = [midnight + timedelta(minutes=k * step) for k in (start, i)]
                intervals.append([instant.isoformat() for instant in bounds])
                start = None
        item = {"sampled_direct_intervals": intervals, "date": str(day), "midpoint_step_minutes": step,
                "front_facing_h": round(sum(r[3] not in ("night", "back_or_parallel") for r in records) * step / 60, 6),
                "any_direct_h": round(sum(f > 0 for f in fractions) * step / 60, 6),
                "equivalent_full_sun_h": round(sum(fractions) * step / 60, 6),
                "snapshot": {"local_time": snap.isoformat(), "altitude_deg": round(alt, 6),
                             "azimuth_deg": round(az, 6), "state": result.state,
                             "sunlit_m2": round(result.sunlit, 8),
                             "shadow_polygon_xz_m": [[round(x, 8), round(z, 8)] for x, z in result.polygon]}}
        refined = locate_direct_intervals(midnight, lambda instant: observe(g, instant, v)[2].sunlit > 0)
        item["refined_direct_intervals"] = [
            [s.isoformat(timespec="milliseconds"), e.isoformat(timespec="milliseconds")] for s, e in refined
        ]
        item["refined_any_direct_h"] = round(sum((e-s).total_seconds() for s, e in refined) / 3600, 6)
        summaries.append(item)
    (output / "summary.json").write_text(json.dumps({"inputs": v, "days": summaries}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


    return summaries


def run(config, output):
    settings = read_input(config)
    if output.is_symlink() or (output.exists() and (not output.is_dir() or any(output.iterdir()))):
        raise ValueError(f"choose a new or empty output directory: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        staged = Path(temp) / "report"
        staged.mkdir()
        summaries = render_bundle(settings, staged)
        # Same filesystem. A concurrent publisher or new user file makes the
        # destination nonempty, so the directory rename fails without merging.
        staged.rename(output)
    for item in summaries:
        print(f"{item['date']}   any direct {item['any_direct_h']:.2f} h   refined {item['refined_any_direct_h']:.2f} h   equivalent full sun {item['equivalent_full_sun_h']:.2f} h")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        run(args.config, args.out)
    except (ValueError, TypeError, OSError, OverflowError) as exc:
        parser.exit(2, f"shade: {exc}\n")
