#!/usr/bin/env python3
"""Locate missing measurements and depth discontinuities in numeric LAS 2.0 logs."""
import argparse
import csv
import hashlib
import json
import re
import sys
from dataclasses import asdict, dataclass
from decimal import localcontext
from pathlib import Path
from tempfile import TemporaryDirectory

from records import LogError, number, records


@dataclass
class Curve:
    column: int
    mnemonic: str
    unit: str
    description: str
    header_line: int


HEADER = re.compile(r"\s*([^.:\s]+)\s*\.([^\s:]*)(?:\s+(.*))?$")
INTERVAL_FIELDS = ("column", "mnemonic", "curve_unit", "depth_unit", "start_depth",
                   "end_depth", "samples", "first_record_line", "last_record_line",
                   "first_value_line", "last_value_line")
ISSUE_FIELDS = ("code", "line", "previous_line", "depth", "previous_depth", "observed",
                "declared", "depth_unit", "skipped_steps")


def read_header(lines):
    fields, curves, seen = {}, [], set()
    section = None
    for n, raw in lines:
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        if s.startswith("~"):
            section = s[1:2].upper()
            if not section:
                raise LogError(f"line {n}: empty section identifier")
            if section in ("V", "W", "C", "A") and section in seen:
                raise LogError(f"line {n}: repeated ~{section} section")
            seen.add(section)
            if section == "A":
                break
            continue
        if section not in {"V", "W", "C"}:
            continue
        left, colon, description = raw.rstrip().rpartition(":")
        found = HEADER.fullmatch(left)
        if not colon or not found:
            raise LogError(f"line {n}: expected mnemonic.unit value : description")
        mnemonic, unit, value = found.groups()
        key = mnemonic.upper()
        if section == "C":
            curves.append(Curve(len(curves) + 1, mnemonic, unit, description.strip(), n))
        elif (section, key) in {("V", "VERS"), ("V", "WRAP"), ("W", "STEP"),
                              ("W", "STRT"), ("W", "STOP"), ("W", "NULL")}:
            if key in fields:
                raise LogError(f"line {n}: repeated {key} header")
            fields[key] = (unit, (value or "").strip(), n)
    if "A" not in seen:
        raise LogError("missing ~A data section")
    for name in ("VERS", "WRAP", "STRT", "STOP", "STEP", "NULL"):
        if name not in fields:
            raise LogError(f"missing {name} header")
    if number(fields["VERS"][1], fields["VERS"][2]) != 2:
        raise LogError("only numeric LAS 2.0 files are supported")
    wrap = fields["WRAP"][1].upper()
    if wrap not in {"YES", "NO"}:
        raise LogError(f"line {fields['WRAP'][2]}: WRAP requires YES or NO")
    if len(curves) < 2 or curves[0].mnemonic.upper() not in {"DEPT", "DEPTH"}:
        raise LogError("expected DEPT or DEPTH followed by at least one measurement in ~C")
    depth_unit = curves[0].unit.upper()
    if depth_unit not in {"M", "F", "FT"}:
        raise LogError(f"line {curves[0].header_line}: unsupported depth unit {depth_unit!r}")
    meta = {}
    for key in ("STRT", "STOP", "STEP", "NULL"):
        unit, value, lineno = fields[key]
        if key != "NULL" and unit.upper() != depth_unit:
            raise LogError(f"line {lineno}: {key} unit {unit!r} differs from depth unit {depth_unit!r}")
        meta[key] = number(value, lineno)
    return curves, meta, wrap == "YES"


def text_decimal(value):
    if value == 0:
        return "0"
    return format(value.normalize(), "f")


def read_lines(stream, digest):
    for lineno, raw in enumerate(stream, 1):
        digest.update(raw)
        try:
            yield lineno, raw.decode("utf-8-sig" if lineno == 1 else "utf-8")
        except UnicodeDecodeError as exc:
            raise LogError(f"line {lineno}: input must be ASCII or UTF-8") from exc


def depth_issue(previous, sample, step, direction):
    delta = sample.depth - previous.depth
    if delta == 0:
        return "duplicate_depth", None
    if direction and ((delta > 0) != (direction > 0)):
        return "reversed_depth", None
    if step and delta != step:
        ratio = delta / step
        if ratio > 1 and ratio == ratio.to_integral_value():
            return "depth_gap", int(ratio) - 1
        return "off_step", None
    return None, None


def measure(path, required=()):
    digest = hashlib.sha256()
    with path.open("rb") as stream, localcontext() as ctx:
        ctx.prec = 512
        lines = iter(read_lines(stream, digest))
        curves, meta, wrapped = read_header(lines)
        if len(set(required)) != len(required) or any(c < 2 or c > len(curves) for c in required):
            raise LogError(f"required columns must be distinct measurement columns from 2 to {len(curves)}")
        usable = []
        run_start = None
        unit = curves[0].unit
        intervals, issues = [], []
        open_runs = {}
        missing = [0] * len(curves)
        step = meta["STEP"]
        direction = step or meta["STOP"] - meta["STRT"]
        previous = first = None
        count = 0
        grid_indices = set()
        span = (meta["STOP"] - meta["STRT"]) / step if step else None
        on_grid = span is not None and span >= 0 and span == span.to_integral_value()

        def close(column):
            run = open_runs.pop(column, None)
            if run is not None:
                intervals.append(run)

        def boundary(code, sample, header, other=None, skipped=None):
            issues.append(dict(code=code, line=sample.lines[0],
                               previous_line=other.lines[0] if other else None,
                               depth=text_decimal(sample.depth),
                               previous_depth=text_decimal(other.depth) if other else None,
                               observed=text_decimal(sample.depth - other.depth if other else sample.depth),
                               declared=text_decimal(meta[header]), depth_unit=unit, skipped_steps=skipped))

        for sample in records(lines, len(curves), wrapped):
            count += 1
            if sample.depth == meta["NULL"]:
                raise LogError(f"line {sample.lines[0]}: NULL index cannot locate a sample")
            if on_grid:
                pos = (sample.depth - meta["STRT"]) / step
                if 0 <= pos <= span and pos == pos.to_integral_value():
                    grid_indices.add(int(pos))
            if first is None:
                first = sample
                if sample.depth != meta["STRT"]:
                    boundary("start_mismatch", sample, "STRT")
            code = None
            if previous is not None:
                code, skipped = depth_issue(previous, sample, step, direction)
                if not direction:
                    direction = sample.depth - previous.depth
                if code:
                    boundary(code, sample, "STEP", previous, skipped)
                    for column in list(open_runs):
                        close(column)
            # A window represents a contiguous acquisition run where all chosen curves exist.
            if required:
                if code:
                    run_start = None
                if all(sample.values[c - 1] != meta["NULL"] for c in required):
                    if run_start is None:
                        run_start = sample.depth
                        usable.append(dict(start_depth=text_decimal(run_start), first_line=sample.lines[0], samples=0))
                    window = usable[-1]
                    window.update(end_depth=text_decimal(sample.depth), last_line=sample.lines[0],
                                  span=text_decimal(abs(sample.depth - run_start)), samples=window["samples"] + 1)
                else:
                    run_start = None
            for col, curve in enumerate(curves[1:], 1):
                if sample.values[col] != meta["NULL"]:
                    close(col)
                    continue
                missing[col] += 1
                if col not in open_runs:
                    open_runs[col] = dict(column=curve.column, mnemonic=curve.mnemonic,
                                          curve_unit=curve.unit, depth_unit=unit,
                                          start_depth=text_decimal(sample.depth), samples=0,
                                          first_record_line=sample.lines[0], first_value_line=sample.lines[col])
                run = open_runs[col]
                run.update(end_depth=text_decimal(sample.depth), last_record_line=sample.lines[0],
                           last_value_line=sample.lines[col], samples=run["samples"] + 1)
            previous = sample

        if previous is None:
            raise LogError("ASCII section has no samples")
        if previous.depth != meta["STOP"]:
            boundary("stop_mismatch", previous, "STOP")
        for col in list(open_runs):
            close(col)
        intervals.sort(key=lambda r: (r["column"], r["first_record_line"]))
        coverage = {"available": on_grid, "absent_ranges": []}
        if on_grid:
            last_index = int(span)
            start = 0
            for seen_index in [*sorted(grid_indices), last_index + 1]:
                if seen_index > start:
                    coverage["absent_ranges"].append({
                        "start_depth": text_decimal(meta["STRT"] + start * step),
                        "end_depth": text_decimal(meta["STRT"] + (seen_index - 1) * step),
                        "samples": seen_index - start,
                    })
                start = seen_index + 1
            coverage.update(expected=last_index + 1, observed=len(grid_indices),
                            absent=last_index + 1 - len(grid_indices))
        return dict(required_columns=list(required), usable_windows=usable, grid_coverage=coverage, source=path.name, sha256=digest.hexdigest(), wrapped=wrapped,
                    declared={k: text_decimal(v) for k, v in meta.items()},
                    depth_unit=unit, first_depth=text_decimal(first.depth), last_depth=text_decimal(previous.depth),
                    samples=count, curves=[dict(**asdict(c), null_samples=missing[i]) for i, c in enumerate(curves)],
                    null_readings=sum(missing), intervals=intervals, issues=issues)


def write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def export(report, output):
    if output.exists():
        raise LogError(f"output already exists: {output}")
    with TemporaryDirectory(dir=output.parent, prefix=".logstride-") as scratch:
        bundle = Path(scratch) / "report"
        bundle.mkdir()
        (bundle / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        write_csv(bundle / "missing.csv", INTERVAL_FIELDS, report["intervals"])
        write_csv(bundle / "diagnostics.csv", ISSUE_FIELDS, report["issues"])
        write_csv(bundle / "absent-depths.csv", ("start_depth", "end_depth", "samples"),
                  report["grid_coverage"]["absent_ranges"])
        if report["required_columns"]:
            write_csv(bundle / "usable.csv", ("start_depth", "end_depth", "span", "samples",
                      "first_line", "last_line"), report["usable_windows"])
        bundle.rename(output)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("las", type=Path)
    p.add_argument("--require", nargs="+", type=int, metavar="COLUMN", default=[],
                   help="report contiguous usable intervals for all selected 1-based curve columns")
    p.add_argument("--out", type=Path, help="write audit JSON and CSV tables into a new directory")
    p.add_argument("--fail-on-findings", action="store_true", help="exit 1 when any NULL reading or depth finding is present")
    p.add_argument("--json", action="store_true", help="print the complete machine-readable report")
    args = p.parse_args(argv)
    try:
        report = measure(args.las, args.require)
        if args.out:
            export(report, args.out)
    except (LogError, OSError) as exc:
        print(f"logstride: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"{report['source']}  {report['samples']} samples, {len(report['curves']) - 1} measurement curves")
        print(f"Depth {report['first_depth']} → {report['last_depth']} {report['depth_unit']}   "
              f"declared STEP {report['declared']['STEP']}  WRAP {'YES' if report['wrapped'] else 'NO'}")
        print(f"{report['null_readings']} NULL readings in {len(report['intervals'])} runs. "
              f"{len(report['issues'])} depth findings.")
        for window in report["usable_windows"]:
            print(f"  usable {window['start_depth']} → {window['end_depth']} {report['depth_unit']}: "
                  f"{window['samples']} jointly observed samples, span {window['span']} {report['depth_unit']}")
        coverage = report["grid_coverage"]
        if coverage["available"]:
            print(f"Declared grid: {coverage['observed']}/{coverage['expected']} depth positions present; "
                  f"{coverage['absent']} absent across the complete file.")
        else:
            print("Declared grid coverage unavailable (variable step or incompatible endpoints).")
        for row in report["issues"][:8]:
            print(f"  line {row['line']}  {row['code']}  observed {row['observed']} / declared {row['declared']} {row['depth_unit']}")
        for row in report["intervals"][:8]:
            print(f"  column {row['column']} {row['mnemonic']}  {row['start_depth']} → {row['end_depth']} "
                  f"{row['depth_unit']}  {row['samples']} NULL  value lines {row['first_value_line']}–{row['last_value_line']}")
        if len(report["issues"]) > 8 or len(report["intervals"]) > 8:
            print("First 8 findings per table shown. Use --json or --out for all findings.")
    return int(args.fail_on_findings and bool(report["null_readings"] or report["issues"]))


if __name__ == "__main__":
    raise SystemExit(main())
