#!/usr/bin/env python3
"""Audit equally spaced sprinkler catch cans. Python standard library."""
import argparse
import csv
import hashlib
import io
import os
import re
import sys
import tempfile
import zipfile
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

from core import low_group


MEASURE_FIELDS = ("zone", "can_id", "volume_ml", "area_cm2", "run_min")
SUMMARY_FIELDS = (
    "zone", "run_min", "valid_cans", "excluded_cans", "cohort", "mass_cans",
    "mean_depth_mm", "uniformity_pct", "rate_mm_h", "target_mm", "target_min", "quality",
)
LEDGER_FIELDS = (
    "record", *MEASURE_FIELDS, "depth_mm", "quarter_weight", "half_weight", "excluded_because",
)


def number(raw):
    raw = raw.strip()
    if len(raw) > 32 or not re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)", raw):
        raise ValueError("expected a decimal number (up to 32 characters)")
    return Fraction(raw)


def display(value):
    if value is None:
        return ""
    if isinstance(value, (int, Fraction)):
        value = Fraction(value)
        decimal = Decimal(value.numerator) / Decimal(value.denominator)
        if decimal and abs(decimal) < Decimal("0.000001"):
            return format(decimal, ".6E")
        return format(decimal, ".6f").rstrip("0").rstrip(".")
    return str(value)


@dataclass
class Can:
    record: int
    zone: str
    ident: str
    volume: str
    area: str
    runtime: Fraction
    depth: Fraction | None
    reason: str


def load(raw):
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    header = next(reader, [])
    if len(set(header)) != len(header) or not set(MEASURE_FIELDS).issubset(header):
        raise ValueError("expected unique headers including " + ",".join(MEASURE_FIELDS))
    zones = defaultdict(list)
    times = {}
    identities = set()
    for record, cells in enumerate(reader, 2):
        if not cells:
            continue
        if len(cells) != len(header):
            raise ValueError(f"record {record}: {len(cells)} cells for {len(header)} headers")
        row = dict(zip(header, cells))
        zone, ident = row["zone"].strip(), row["can_id"].strip()
        if not zone or not ident:
            raise ValueError(f"record {record}: zone and can_id are required")
        if (zone, ident) in identities:
            raise ValueError(f"record {record}: duplicate can {ident!r} in zone {zone!r}")
        identities.add((zone, ident))
        try:
            runtime = number(row["run_min"])
            if runtime <= 0:
                raise ValueError()
        except ValueError:
            raise ValueError(f"record {record}: run_min must be a positive decimal") from None
        if times.setdefault(zone, runtime) != runtime:
            raise ValueError(f"record {record}: conflicting run_min in zone {zone!r}; split distinct runs")
        reason = row.get("exclude_reason", "").strip()
        depth = None
        if not reason:
            problems = []
            for field, strictly_positive in (("volume_ml", False), ("area_cm2", True)):
                try:
                    value = number(row[field])
                    if value < 0 or (strictly_positive and value == 0):
                        raise ValueError()
                except ValueError:
                    problems.append("invalid " + field)
            if problems:
                reason = ", ".join(problems)
            else:
                depth = 10 * number(row["volume_ml"]) / number(row["area_cm2"])
        zones[zone].append(Can(record, zone, ident, row["volume_ml"], row["area_cm2"],
                               runtime, depth, reason))
    if not zones:
        raise ValueError("the CSV contains no can records")
    return zones


def audit(zones, target):
    summary, ledger = [], []
    for zone, cans in zones.items():
        depths = [c.depth for c in cans if c.depth is not None]
        n = len(depths)
        excluded = len(cans) - n
        runtime = cans[0].runtime
        overall = sum(depths) / n if n else None
        issues = []
        if not n:
            issues.append("no valid cans")
        elif n < 24:
            issues.append("fewer than 24 valid cans")
        if excluded:
            issues.append(f"{excluded} excluded")
        if overall == 0:
            issues.append("all valid cans dry; uniformity undefined")
        weights = {}
        for cohort, divisor in (("all", 1), ("low_quarter", 4), ("low_half", 2)):
            mean = overall
            if n and divisor != 1:
                mean, weights[divisor] = low_group(depths, divisor)
            rate = mean * 60 / runtime if n else None
            ratio = mean / overall * 100 if divisor != 1 and overall else None
            minutes = None
            local_issues = issues.copy()
            if target is not None and n:
                if target == 0:
                    minutes = 0
                elif rate:
                    minutes = target * 60 / rate
                else:
                    local_issues.append("positive target unreachable at zero rate")
            summary.append(dict(zip(SUMMARY_FIELDS, (
                zone, runtime, n, excluded, cohort, str(Fraction(n, divisor)),
                mean, ratio, rate, target, minutes, " | ".join(local_issues),
            ))))
        for c in cans:
            valid = c.depth is not None
            ledger.append(dict(zip(LEDGER_FIELDS, (
                c.record, zone, c.ident, c.volume, c.area, runtime, c.depth,
                str(weights[4][c.depth]) if valid else "",
                str(weights[2][c.depth]) if valid else "", c.reason,
            ))))
    return summary, sorted(ledger, key=lambda row: row["record"])


def csv_bytes(fields, rows):
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows({k: display(v) for k, v in row.items()} for row in rows)
    return buf.getvalue().encode("utf-8")


def save_bundle(path, raw, summary, ledger):
    files = {
        "source.csv": raw,
        "summary.csv": csv_bytes(SUMMARY_FIELDS, summary),
        "ledger.csv": csv_bytes(LEDGER_FIELDS, ledger),
    }
    manifest = "".join(f"{hashlib.sha256(data).hexdigest()}  {name}\n" for name, data in files.items())
    files["SHA256SUMS"] = manifest.encode()
    # Link a complete archive into place without replacing an existing audit or input.
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".catchcan-") as staged:
        with zipfile.ZipFile(staged, "w") as archive:
            for name, data in files.items():
                archive.writestr(zipfile.ZipInfo(name), data, compress_type=zipfile.ZIP_DEFLATED)
        staged.flush()
        try:
            os.link(staged.name, path)
        except FileExistsError:
            raise ValueError(f"destination exists: {path}; choose a new report filename") from None


def report(summary, ledger, members):
    for row in summary:
        if row["cohort"] == "all":
            print(f"\n{row['zone']}  |  run {display(row['run_min'])} min  |  "
                  f"{row['valid_cans']} valid, {row['excluded_cans']} excluded")
            print("cohort       can mass | mean mm | uniformity % | mm/h | target min")
        fields = ("mass_cans", "mean_depth_mm", "uniformity_pct", "rate_mm_h", "target_min")
        print(f"{row['cohort']:<12} " + " | ".join(display(row[k]) or "—" for k in fields))
        if row["quality"] and (row["cohort"] == "all" or "unreachable" in row["quality"]):
            print("  " + row["quality"])
    if members:
        print("\nPer-can depths and dry-group membership (1 = full contribution)")
        for row in ledger:
            label = f"{row['zone']} / {row['can_id']}"
            if row["excluded_because"]:
                print(f"{label}: excluded ({row['excluded_because']})")
            else:
                print(f"{label}: {display(row['depth_mm'])} mm   "
                      f"quarter {row['quarter_weight']}   half {row['half_weight']}")


def main(args=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("csv", type=Path, help="UTF-8 catch-can field sheet")
    cli.add_argument("--target-mm", help="user-specified catch depth to model")
    cli.add_argument("--members", action="store_true", help="show weights or exclusion for each can")
    cli.add_argument("--save", type=Path, metavar="REPORT.zip", help="save source, summary and per-can CSVs in a new archive")
    options = cli.parse_args(args)
    try:
        target = number(options.target_mm) if options.target_mm is not None else None
        if target is not None and target < 0:
            raise ValueError("target depth must be nonnegative")
        raw = options.csv.read_bytes()
        summary, ledger = audit(load(raw), target)
        if options.save:
            save_bundle(options.save, raw, summary, ledger)
    except (OSError, ValueError, csv.Error) as error:
        cli.exit(2, f"catchcan: {error}\n")
    print("Catch-can audit" + (f"  |  target {display(target)} mm" if target is not None else ""))
    report(summary, ledger, options.members)
    if options.save:
        print(f"\nSaved {options.save}")


if __name__ == "__main__":
    main()
