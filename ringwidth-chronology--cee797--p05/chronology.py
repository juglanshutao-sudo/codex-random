#!/usr/bin/env python3
"""Build an auditable site chronology from cross-dated Tucson RWL widths."""
import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
from collections import defaultdict
from dataclasses import dataclass
from math import fsum
from pathlib import Path
from statistics import median


class InvalidData(ValueError):
    """Input violates the supported fixed-column measurement format."""


@dataclass(frozen=True)
class Observation:
    raw: int
    line: int


@dataclass
class Core:
    name: str
    precision: int  # Number of raw units per mm.
    obs: dict
    first: int
    last: int


def parse(data, skip_header=0):
    try:
        lines = data.decode("ascii").splitlines()
    except UnicodeDecodeError as exc:
        raise InvalidData("Expected ASCII Tucson fixed-column text") from exc
    if skip_header < 0 or skip_header >= len(lines):
        raise InvalidData("Header count leaves no measurement rows")
    series = defaultdict(list)
    for number, line in enumerate(lines[skip_header:], skip_header + 1):
        if not line.strip():
            continue
        name = line[:8].strip()
        year_cell = line[8:12].strip()
        if (not re.fullmatch(r"[!-~]+", name) or not re.fullmatch(r"[0-9]{1,4}", year_cell)
                or int(year_cell) == 0 or "\t" in line):
            raise InvalidData(f"Line {number}: invalid ID/year columns (use --skip-header for an optional header)")
        year = int(year_cell)
        if line[72:73].strip() or line[78:].strip():
            raise InvalidData(f"Line {number}: unexpected text outside measurement and optional site-ID columns")
        cells = []
        for slot in range(10):
            field = line[12 + slot * 6:18 + slot * 6]
            cell = field.strip()
            if not cell:
                continue
            if len(field) != 6 or not re.fullmatch(r"-?[0-9]+", cell):
                raise InvalidData(f"Line {number}: invalid six-column integer in slot {slot + 1}")
            cells.append((year + slot, Observation(int(cell), number)))
        if not cells and len(line) < 18:
            raise InvalidData(f"Line {number}: row has no six-column fields")
        populated_slots = min(10, (len(line) - 12) // 6)
        series[name].append((year, cells, number, populated_slots))

    cores = []
    events = []
    for name, rows in sorted(series.items()):
        fields = {}
        starts = set()
        explicit_blanks = {}
        latest = max((year for _, cells, _, _ in rows for year, _ in cells), default=None)
        if latest is None:
            raise InvalidData(f"{name}: no terminal marker")
        for start, cells, number, slots in sorted(rows, key=lambda r: r[0]):
            if start in starts:
                raise InvalidData(f"Line {number}: duplicate row for {name} {start}")
            starts.add(start)
            decade_end = start - start % 10 + 9
            dates = {year for year, _ in cells}
            for year in range(start, min(start + slots, decade_end + 1)):
                if year not in dates:
                    explicit_blanks[year] = number
            for year, obs in cells:
                if year in fields:
                    raise InvalidData(f"Line {number}: duplicate {name} {year}")
                if year > decade_end:
                    adjacent_terminal = (year == latest == decade_end + 1 and
                                         decade_end in dates and obs.raw in (999, -9999))
                    if not adjacent_terminal:
                        raise InvalidData(f"Line {number}: field for {year} extends past decade ending {decade_end}")
                fields[year] = obs
        stop = max(fields)
        terminal = fields.pop(stop)
        first = min(starts)
        if terminal.raw not in (999, -9999) or stop <= first:
            raise InvalidData(f"{name}: expected a final 999 or -9999 after at least one data field")
        precision = 100 if terminal.raw == 999 else 1000
        events.append((name, stop, "terminator", terminal.line, terminal.raw))
        obs_by_year = {}
        for year in range(first, stop):
            obs = fields.get(year)
            if obs is None:
                events.append((name, year, "blank_or_unrecorded", explicit_blanks.get(year, ""), ""))
                continue
            if obs.raw == -9999 or (obs.raw == 999 and precision == 100):
                raise InvalidData(f"Line {obs.line}: early terminator in {name} before final record")
            if obs.raw < 0:
                events.append((name, year, "negative_missing", obs.line, obs.raw))
                continue
            obs_by_year[year] = obs
            if obs.raw == 0:
                events.append((name, year, "zero_width", obs.line, 0))
        cores.append(Core(name, precision, obs_by_year, first, stop - 1))
    if not cores:
        raise InvalidData("No series found")
    return cores, events


def biweight(values):
    if not values:
        return None, None, None, [], "empty"
    center = median(values)
    mad = median(abs(x - center) for x in values)
    denominator = 9 * mad + 1e-6
    u = [(x - center) / denominator for x in values]
    weights = [(1 - z*z)**2 if abs(z) < 1 else 0.0 for z in u]
    index = fsum(x*w for x, w in zip(values, weights)) / fsum(weights)
    if len(values) == 1:
        method = "single"
    elif mad == 0:
        method = "zero_mad_epsilon"
    else:
        method = "biweight"
    return index, center, mad, weights, method


def analyze(cores, events):
    by_year = defaultdict(list)
    baselines = []
    anomalies = list(events)
    for core in cores:
        count = len(core.obs)
        total = sum(o.raw for o in core.obs.values())
        mean = total / count / core.precision if count else None
        reason = "included" if total else ("all_zero" if count else "no_widths")
        baselines.append((core.name, core.first, core.last, count, 1/core.precision, mean, reason))
        if not total:
            anomalies.append((core.name, "", reason, "", ""))
            continue
        for year, obs in core.obs.items():
            by_year[year].append((core.name, obs, obs.raw/core.precision, obs.raw*count/total))

    annual, ledger = [], []
    for year in range(min(c.first for c in cores), max(c.last for c in cores) + 1):
        group = sorted(by_year[year], key=lambda item: item[0])
        values = [item[3] for item in group]
        robust, center, mad, weights, method = biweight(values)
        depth = len(values)
        arithmetic = fsum(values)/depth if depth else None
        annual.append((year, robust, arithmetic, depth, sum(w > 0 for w in weights), center, mad, method))
        mass = fsum(weights)
        for (name, obs, width, index), weight in zip(group, weights):
            share = weight / mass
            ledger.append((year, name, obs.line, obs.raw, width, index, weight, share, index*share))
            if weight == 0:
                anomalies.append((name, year, "rejected_by_biweight", obs.line, obs.raw))
    return {
        "annual": (("year", "robust_index", "arithmetic_index", "depth", "positive_weights", "median", "mad", "method"), annual),
        "cores": (("core", "first_year", "last_year", "measured_count", "precision_mm", "baseline_mm", "status"), baselines),
        "weights": (("year", "core", "source_line", "raw_width", "width_mm", "index", "weight", "weight_share", "contribution"), ledger),
        "events": (("core", "year", "event", "source_line", "raw_field"), anomalies),
    }


def build(source, dest, skip_header):
    data = source.read_bytes()
    cores, events = parse(data, skip_header)
    reports = analyze(cores, events)
    if dest.exists():
        raise InvalidData(f"Output already exists: {dest}. Choose a new directory.")
    dest.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=".rwl-", dir=dest.parent))
    try:
        for name, (columns, rows) in reports.items():
            with (stage / (name + ".csv")).open("w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f, lineterminator="\n")
                writer.writerow(columns)
                writer.writerows(rows)
        manifest = dict(input=source.name, sha256=hashlib.sha256(data).hexdigest(), bytes=len(data),
                        years=len(reports["annual"][1]), series=len(cores), skipped_header_lines=skip_header,
                        zero_width="retained", biweight_c=9, epsilon=1e-6)
        (stage / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        os.rename(stage, dest)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    return manifest


def read_year(dest, name, year):
    with (dest / (name + ".csv")).open(newline="", encoding="utf-8") as handle:
        return [r for r in csv.DictReader(handle) if int(r["year"]) == year]


def inspect_year(dest, year):
    annual = read_year(dest, "annual", year)
    if not annual:
        raise InvalidData(f"Year {year} outside chronology")
    row = annual[0]
    print(f"{year}  robust={row['robust_index']}  arithmetic={row['arithmetic_index']}  "
          f"depth={row['depth']}  method={row['method']}")
    weights = read_year(dest, "weights", year)
    print("core       width(mm)     index    weight   weight-share  contribution  source-line")
    for r in sorted(weights, key=lambda r: (-float(r["contribution"]), r["core"])):
        print(f"{r['core']:<10} {float(r['width_mm']):>8.3f}  {float(r['index']):>8.4f}"
              f"  {float(r['weight']):>8.4f}  {float(r['weight_share']):>11.2%}"
              f"  {float(r['contribution']):>12.5f}  {r['source_line']:>11}")


def leave_one_out(names, values):
    """Refit the annual robust estimator for each possible single-core omission."""
    full, _, _, _, _ = biweight(values)
    results = []
    for pos, core in enumerate(names):
        without, _, _, _, method = biweight(values[:pos] + values[pos+1:])
        delta = None if without is None else without - full
        results.append((core, full, without, delta, method))
    return sorted(results, key=lambda result: (-abs(result[3] or 0.0), result[0]))


def influence_year(dest, year, as_csv):
    annual = read_year(dest, "annual", year)
    if not annual:
        raise InvalidData(f"Year {year} outside chronology")
    ledger = read_year(dest, "weights", year)
    if len(ledger) != int(annual[0]["depth"]):
        raise InvalidData(f"Year {year}: weight ledger and annual depth disagree")
    names = [row["core"] for row in ledger]
    values = [float(row["index"]) for row in ledger]
    ranked = leave_one_out(names, values)
    if as_csv:
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(("year", "core", "full_index", "without_index", "delta_without_minus_full", "remaining_depth", "method_without"))
        for core, full, without, delta, method in ranked:
            writer.writerow((year, core, full, without, delta, len(ledger)-1, method))
        return
    print(f"{year}  full={annual[0]['robust_index']}  depth={len(names)}")
    if not ranked:
        print("No measured cores in this year.")
        return
    print("omitted      refit index   change from full   remaining   refit method")
    for core, _, without, delta, method in ranked:
        estimate = "NA" if without is None else f"{without:.6f}"
        change = "NA" if delta is None else f"{delta:+.6f}"
        print(f"{core:<12} {estimate:>11}   {change:>16}   {len(names)-1:>9}   {method}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="Create fresh CSV output directory")
    b.add_argument("input", type=Path)
    b.add_argument("out", type=Path)
    b.add_argument("--skip-header", type=int, default=0, metavar="N", help="Skip N initial metadata lines")
    s = sub.add_parser("year", help="Rank contributions to one annual estimate")
    s.add_argument("out", type=Path)
    s.add_argument("year", type=int)
    i = sub.add_parser("influence", help="Refit one year after omitting each observed core")
    i.add_argument("out", type=Path)
    i.add_argument("year", type=int)
    i.add_argument("--csv", action="store_true", help="Write full-precision sensitivity rows to stdout")
    args = parser.parse_args()
    try:
        if args.cmd == "build":
            print(json.dumps(build(args.input, args.out, args.skip_header), indent=2))
        elif args.cmd == "year":
            inspect_year(args.out, args.year)
        else:
            influence_year(args.out, args.year, args.csv)
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(2, f"chronology: {exc}\n")


if __name__ == "__main__":
    main()
