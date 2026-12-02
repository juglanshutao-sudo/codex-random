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
import tempfile
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from pathlib import Path
from typing import Optional


VERSION = "3.0"
GRAVITY = 9.80665
G_EXACT = Fraction("9.80665")
MICROSECOND = timedelta(microseconds=1)
FACTORS = {"Pa": 1, "hPa": 100, "mbar": 100, "kPa": 1000,
           "bar": 100000, "psi": Fraction("6894.757293168")}
STAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}[T ][0-9]{2}:[0-9]{2}:[0-9]{2}"
                   r"(?:\.[0-9]{1,6})?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])")
ROW_FIELDS = ["water_record", "water_time_raw", "water_pressure_raw", "utc", "water_pa",
              "water_group_records", "status", "flags", "left_utc", "left_records", "left_pa",
              "right_utc", "right_records", "right_pa", "span_s", "right_weight", "air_pa",
              "differential_pa", "head_m"]
BUNDLE_FILES = ("heads.csv", "barometer.csv", "coverage.csv", "summary.json")
COVERAGE_FIELDS = ["interval", "left_utc", "left_records", "right_utc", "right_records",
                   "span_s", "support", "water_rows_inside", "first_water_utc", "last_water_utc"]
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
        number = Decimal(value.strip())
        if not number.is_finite() or number <= 0:
            return None
        approximate = float(number) * float(factor)
        if not math.isfinite(approximate) or approximate <= 0:
            return None
        return Fraction(number) * factor
    except (ValueError, OverflowError, InvalidOperation):
        return None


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
    pa: Optional[Fraction]


@dataclass
class Group:
    records: str
    pa: Optional[Fraction]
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


def interval_issue(left, right, span, max_gap):
    if left.issue or right.issue:
        return "air_" + (left.issue or right.issue)
    return "gap_too_wide" if span > max_gap else ""


def coverage_ledger(water, times, groups, max_gap):
    """Open intervals describe the barometer's support between exact observations."""
    water_times = sorted(row.utc for row in water if row.utc is not None)
    boundaries = [None, *times, None]
    for left, right in zip(boundaries, boundaries[1:]):
        start = bisect_right(water_times, left) if left else 0
        end = bisect_left(water_times, right) if right else len(water_times)
        span = None
        if left is None and right is None:
            kind, support = "all", "no_air_times"
        elif left is None or right is None:
            kind = "before_first" if left is None else "after_last"
            support = "outside_coverage"
        else:
            kind = "between"
            span = (right - left).total_seconds()
            support = interval_issue(groups[left], groups[right], span, max_gap) or "interpolatable"
        yield {"interval": kind, "left_utc": utc_text(left), "left_records": groups[left].records if left else "",
               "right_utc": utc_text(right), "right_records": groups[right].records if right else "",
               "span_s": span, "support": support, "water_rows_inside": end - start,
               "first_water_utc": utc_text(water_times[start]) if end > start else "",
               "last_water_utc": utc_text(water_times[end-1]) if end > start else ""}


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
    issue = interval_issue(groups[left], groups[right], span, max_gap)
    if issue:
        return issue, None
    a, b = groups[left].pa, groups[right].pa
    if exact:
        result["right_weight"] = 0
        return "exact", a
    weight = Fraction((stamp - left) // MICROSECOND, (right - left) // MICROSECOND)
    result["right_weight"] = weight
    return "interpolated", a + (b - a) * weight


def compensate(row, waters, times, groups, max_gap, weight_density):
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
        status, air = match_air(row.utc, times, groups, max_gap, result, flags)
        if air is not None:
            diff = row.pa - air
            head = diff / weight_density
            result.update(air_pa=air, differential_pa=diff)
            if abs(head) <= sys.float_info.max:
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
        for row in rows:
            # Rational arithmetic determines signs and equality. Round only for CSV display.
            for key, value in row.items():
                if isinstance(value, Fraction):
                    row[key] = Decimal(value.numerator) / Decimal(value.denominator)
            out.writerow(row)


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

    weight_density = Fraction(str(cfg["density_kg_m3"])) * G_EXACT

    def water_output():
        for row in water:
            item = compensate(row, waters, times, groups, cfg["max_gap_s"], weight_density)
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
        write_table(dest / "coverage.csv", COVERAGE_FIELDS, coverage_ledger(water, times, groups, cfg["max_gap_s"]))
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
        for name in BUNDLE_FILES:
            (dest / name).unlink(missing_ok=True)
        dest.rmdir()
        raise
    return summary


def file_hash(path):
    hasher = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1024 * 1024), b""):
            hasher.update(block)
    return hasher.digest()


def verify(config, bundle):
    recorded = json.loads((bundle / "summary.json").read_text(encoding="utf-8"))
    if not isinstance(recorded, dict) or recorded.get("version") != VERSION:
        raise InputError(f"use the original software version; this verifier expects {VERSION}")
    with tempfile.TemporaryDirectory(prefix="wellhead-verify-") as tmp:
        replay = Path(tmp) / "replay"
        expected = run(config, replay)
        recorded_hashes = recorded.get("input_sha256")
        if not isinstance(recorded_hashes, dict):
            raise InputError("summary.json has no valid input_sha256 object")
        sources = [key for key, h in expected["input_sha256"].items() if recorded_hashes.get(key) != h]
        if sources:
            raise InputError(f"input hash differs from summary.json: {', '.join(sources)}")
        changed = [name for name in BUNDLE_FILES if file_hash(replay / name) != file_hash(bundle / name)]
        if changed:
            raise InputError(f"saved files differ from replay: {', '.join(changed)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path, help="JSON mapping and deployment settings")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--out", type=Path, help="new output directory in an existing parent")
    action.add_argument("--verify", type=Path, help="replay and compare an existing bundle without modifying it")
    args = parser.parse_args()
    try:
        if args.verify:
            verify(args.config, args.verify)
            print(f"Verified 3 source hashes and {len(BUNDLE_FILES)} reproduced files: {args.verify}")
            return
        summary = run(args.config, args.out)
    except (ValueError, OverflowError, csv.Error, OSError) as exc:
        parser.exit(2, f"wellhead: {exc}\n")
    print(f"Water records: {summary['water_rows']} | computed: {summary['computed_rows']} | "
          f"missing: {summary['uncomputed_rows']}")
    for status, count in summary["water_status"].items():
        print(f"  {status:<24} {count}")
    print(f"Bundle: {args.out} ({', '.join(BUNDLE_FILES)})")


if __name__ == "__main__":
    main()
