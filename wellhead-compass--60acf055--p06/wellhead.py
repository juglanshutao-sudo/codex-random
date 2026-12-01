#!/usr/bin/env python3
"""Compensate an absolute pressure series using a co-located station barometer."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import re
import sys
from bisect import bisect_left
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional


VERSION = "1.0"
GRAVITY = 9.80665
FACTORS = {"Pa": 1.0, "hPa": 100.0, "mbar": 100.0, "kPa": 1000.0,
           "bar": 100000.0, "psi": 6894.757293168}
STAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}[T ][0-9]{2}:[0-9]{2}:[0-9]{2}"
                   r"(?:\.[0-9]{1,6})?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])")
ROW_FIELDS = ["water_record", "water_time_raw", "water_pressure_raw", "utc", "water_pa",
              "water_group_records", "status", "flags", "left_utc", "left_records", "left_pa",
              "right_utc", "right_records", "right_pa", "span_s", "right_weight", "air_pa",
              "differential_pa", "head_m"]
AIR_FIELDS = ["record", "time_raw", "pressure_raw", "utc", "air_pa", "status", "group_records"]


class InputError(ValueError):
    pass


def utc_time(value):
    value = value.strip()
    if not STAMP.fullmatch(value) or value.endswith("-00:00"):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)
    except (ValueError, OverflowError):
        return None


def utc_text(stamp):
    return stamp.isoformat().replace("+00:00", "Z") if stamp else ""


def pressure_pa(value, factor):
    try:
        pressure = float(value) * factor
    except (ValueError, OverflowError):
        return None
    return pressure if math.isfinite(pressure) and pressure > 0 else None


def object_keys(obj, keys, name):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise InputError(f"{name}: expected keys {', '.join(keys)}")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def unique_keys(pairs):
    result = {}
    for key, val in pairs:
        if key in result:
            raise InputError(f"duplicate config key: {key}")
        result[key] = val
    return result


def read_config(path):
    data = path.read_bytes()
    cfg = json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique_keys)
    object_keys(cfg, ["water", "air", "density_kg_m3", "max_gap_s"], "config")
    expected_reference = {"water": "submerged_absolute", "air": "station_absolute"}
    for role, reference in expected_reference.items():
        src = cfg[role]
        object_keys(src, ["file", "time_column", "pressure_column", "unit", "reference", "site"], role)
        if not all(isinstance(v, str) and v.strip() for v in src.values()):
            raise InputError(f"{role}: every source field requires nonempty text")
        if src["reference"] != reference:
            raise InputError(f"{role}.reference must be {reference}; verify instrument metadata")
        if src["unit"] not in FACTORS:
            raise InputError(f"{role}.unit: expected one of {', '.join(FACTORS)}")
        if src["time_column"] == src["pressure_column"]:
            raise InputError(f"{role}: time and pressure columns must differ")
    if cfg["water"]["site"] != cfg["air"]["site"]:
        raise InputError("site mismatch: use a barometer at the deployment site")
    for key in ["density_kg_m3", "max_gap_s"]:
        value = cfg[key]
        if type(value) not in (int, float) or not math.isfinite(value):
            raise InputError(f"{key}: expected finite number")
    if cfg["density_kg_m3"] <= 0 or not math.isfinite(cfg["density_kg_m3"] * GRAVITY):
        raise InputError("density_kg_m3 must be positive and representable")
    if cfg["max_gap_s"] < 0:
        raise InputError("max_gap_s must be nonnegative")
    return cfg, digest(data)


@dataclass
class Sample:
    number: int
    time_raw: str
    pressure_raw: str
    utc: Optional[datetime]
    pa: Optional[float]


@dataclass
class Group:
    records: str
    pa: Optional[float]
    issue: str
    count: int


def read_csv(path, spec):
    data = path.read_bytes()
    reader = csv.reader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    header = next(reader, None)
    if not header or len(set(header)) != len(header) or any(not h.strip() for h in header):
        raise InputError(f"{path}: missing, empty or duplicate column names")
    try:
        ti = header.index(spec["time_column"])
        pi = header.index(spec["pressure_column"])
    except ValueError as exc:
        raise InputError(f"{path}: mapped column missing from {header}") from exc
    records = []
    for number, row in enumerate(reader, start=1):
        if len(row) != len(header):
            raise InputError(f"{path}: data record {number} has {len(row)} fields, expected {len(header)}")
        raw_time, raw_value = row[ti], row[pi]
        records.append(Sample(number, raw_time, raw_value, utc_time(raw_time),
                              pressure_pa(raw_value, FACTORS[spec["unit"]])))
    return records, digest(data)


def group_by_time(samples):
    buckets = defaultdict(list)
    for row in samples:
        if row.utc is not None:
            buckets[row.utc].append(row)
    groups = {}
    for stamp, rows in buckets.items():
        values = {r.pa for r in rows}
        if None in values:
            issue = "invalid_pressure"
        elif len(values) > 1:
            issue = "conflict"
        else:
            issue = ""
        groups[stamp] = Group("|".join(str(r.number) for r in rows),
                              None if issue else rows[0].pa, issue, len(rows))
    return groups


def air_ledger(rows, groups):
    for row in rows:
        g = groups.get(row.utc)
        yield {"record": row.number, "time_raw": row.time_raw, "pressure_raw": row.pressure_raw,
               "utc": utc_text(row.utc), "air_pa": row.pa,
               "status": (g.issue or ("duplicate" if g.count > 1 else "ok")) if g else "invalid_time",
               "group_records": g.records if g else ""}


def match_air(stamp, times, groups, max_gap, result, flags):
    i = bisect_left(times, stamp)
    exact = i < len(times) and times[i] == stamp
    left = times[i] if exact else (times[i-1] if i else None)
    right = times[i] if i < len(times) else None
    for side, t in (("left", left), ("right", right)):
        if t is not None:
            g = groups[t]
            result.update({f"{side}_utc": utc_text(t), f"{side}_records": g.records, f"{side}_pa": g.pa})
            if g.count > 1 and "air_duplicate" not in flags:
                flags.append("air_duplicate")
    if not times:
        return "no_air_times", None
    if left is None or right is None:
        return "outside_coverage", None
    span = (right - left).total_seconds()
    result["span_s"] = span
    for t in (left, right):
        if groups[t].issue:
            return "air_" + groups[t].issue, None
    if span > max_gap:
        return "gap_too_wide", None
    a, b = groups[left].pa, groups[right].pa
    if exact:
        result["right_weight"] = 0
        return "exact", a
    weight = (stamp - left) / (right - left)
    result["right_weight"] = weight
    return "interpolated", a + (b - a) * weight


def compensate(row, waters, times, groups, cfg):
    result = {"water_record": row.number, "water_time_raw": row.time_raw,
              "water_pressure_raw": row.pressure_raw, "utc": utc_text(row.utc), "water_pa": row.pa}
    if row.utc is None:
        result["status"] = "water_invalid_time"
        return result
    water = waters[row.utc]
    result["water_group_records"] = water.records
    flags = ["water_duplicate"] if water.count > 1 else []
    if water.issue:
        status = "water_" + water.issue
    else:
        status, air = match_air(row.utc, times, groups, cfg["max_gap_s"], result, flags)
        if air is not None:
            diff = row.pa - air
            head = diff / (cfg["density_kg_m3"] * GRAVITY)
            result.update(air_pa=air, differential_pa=diff)
            if math.isfinite(head):
                result["head_m"] = head
                if head < 0:
                    flags.append("negative_head")
            else:
                status = "head_out_of_range"
    result.update(status=status, flags="|".join(flags))
    return result


def write_table(path, fields, rows):
    with path.open("x", encoding="utf-8", newline="") as fh:
        out = csv.DictWriter(fh, fields, lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def run(config_path, dest):
    cfg, config_hash = read_config(config_path)
    paths = {role: config_path.parent / cfg[role]["file"] for role in ("water", "air")}
    if paths["water"].samefile(paths["air"]):
        raise InputError("water and air must be independent input files")
    water, whash = read_csv(paths["water"], cfg["water"])
    air, ahash = read_csv(paths["air"], cfg["air"])
    waters, groups = group_by_time(water), group_by_time(air)
    times = sorted(groups)
    counts, flags = Counter(), Counter()
    air_counts = Counter()

    def water_output():
        for row in water:
            item = compensate(row, waters, times, groups, cfg)
            counts[item["status"]] += 1
            flags.update(filter(None, item.get("flags", "").split("|")))
            yield item

    def air_output():
        for item in air_ledger(air, groups):
            air_counts[item["status"]] += 1
            yield item

    # mkdir is the exclusive reservation for the bundle; no existing path is reused.
    dest.mkdir()
    try:
        write_table(dest / "heads.csv", ROW_FIELDS, water_output())
        write_table(dest / "barometer.csv", AIR_FIELDS, air_output())
        computed = counts["exact"] + counts["interpolated"]
        summary = {"version": VERSION, "configuration": cfg, "gravity_m_s2": GRAVITY,
                   "input_sha256": {"config": config_hash, "water": whash, "air": ahash},
                   "water_rows": len(water), "computed_rows": computed,
                   "uncomputed_rows": len(water)-computed, "water_status": dict(sorted(counts.items())),
                   "water_flags": dict(sorted(flags.items())), "air_rows": len(air),
                   "air_status": dict(sorted(air_counts.items()))}
        with (dest / "summary.json").open("x", encoding="utf-8") as fh:
            json.dump(summary, fh, indent=2, ensure_ascii=False, allow_nan=False)
            fh.write("\n")
    except BaseException:
        for name in ("heads.csv", "barometer.csv", "summary.json"):
            (dest / name).unlink(missing_ok=True)
        dest.rmdir()
        raise
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path, help="JSON mapping and deployment settings")
    parser.add_argument("--out", type=Path, required=True, help="new output directory in an existing parent")
    args = parser.parse_args()
    try:
        summary = run(args.config, args.out)
    except (ValueError, OverflowError, csv.Error, OSError) as exc:
        parser.exit(2, f"wellhead: {exc}\n")
    print(f"Water records: {summary['water_rows']} | computed: {summary['computed_rows']} | "
          f"missing: {summary['uncomputed_rows']}")
    for status, count in summary["water_status"].items():
        print(f"  {status:<24} {count}")
    print(f"Bundle: {args.out} (heads.csv, barometer.csv, summary.json)")


if __name__ == "__main__":
    main()
