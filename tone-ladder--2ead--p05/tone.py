#!/usr/bin/env python3
"""墨阶回正 • single-process-ink press compensation, offline CSV."""
import argparse
import bisect
import csv
import hashlib
import io
import json
import math
import os
from pathlib import Path
import shutil
import sys
import tempfile
from collections import defaultdict
from statistics import fmean

META = ("condition", "paper", "ink", "screen", "measurement")
READING = (*META, "batch", "sheet", "nominal_pct", "plate_pct", "density_D")
TARGET = ("nominal_pct", "target_pct")
REVISION = "3.0"
# A tiny tolerance for printed decimal area and plateau node serialization.
AREA_EPS = 1e-8
PLATE_TOL = 0.00501


class InputError(ValueError):
    pass


def csv_input(path, columns):
    payload = path.read_bytes()
    reader = csv.DictReader(io.StringIO(payload.decode("utf-8-sig"), newline=""), strict=True)
    if not reader.fieldnames or sorted(reader.fieldnames) != sorted(columns):
        raise InputError(f"{path}: required header columns {','.join(columns)}")
    rows = []
    for row in reader:
        if None in row or any(v is None or not v.strip() for v in row.values()):
            raise InputError(f"{path}:{reader.line_num}: empty field or wrong field count")
        rows.append((reader.line_num, {k: v.strip() for k, v in row.items()}))
    if not rows:
        raise InputError(f"{path}: CSV has no readings")
    return rows, {"filename": path.name, "sha256": hashlib.sha256(payload).hexdigest()}


def number(value, limit, where):
    try:
        n = float(value)
    except ValueError:
        raise InputError(f"{where}: invalid number {value!r}") from None
    if not math.isfinite(n) or not 0 <= n <= limit:
        raise InputError(f"{where}: expected 0 through {limit}, got {value!r}")
    return n


def read_run(path, baseline=False):
    rows, source = csv_input(path, READING)
    first = rows[0][1]
    identity = {k: first[k] for k in META}
    batch = first["batch"]
    sheets = defaultdict(list)
    for line, row in rows:
        where = f"{path}:{line}"
        for key in (*META, "batch"):
            if row[key] != first[key]:
                raise InputError(f"{where}: mixed {key} within run")
        nominal = number(row["nominal_pct"], 100, where + " nominal_pct")
        plate = number(row["plate_pct"], 100, where + " plate_pct")
        density = number(row["density_D"], 6, where + " density_D")
        if baseline and nominal != plate:
            raise InputError(f"{where}: baseline requires uncompensated plate_pct = nominal_pct")
        if nominal in (0, 100) and nominal != plate:
            raise InputError(f"{where}: paper and solid references require matching plate_pct")
        sheets[row["sheet"]].append((nominal, plate, density))
    grouped = defaultdict(list)
    records, anchors, warnings = [], {}, []
    for sheet, patches in sorted(sheets.items()):
        limits = []
        for end in (0, 100):
            values = [10 ** (-d) for x, _, d in patches if x == end]
            if not values:
                raise InputError(f"{path}: sheet {sheet!r} missing {end}% reference")
            limits.append(fmean(values))
        white, solid = limits
        if white <= solid:
            raise InputError(f"{path}: sheet {sheet!r} needs solid density above paper density")
        anchors[sheet] = {"paper_D": -math.log10(white), "solid_D": -math.log10(solid)}
        for x, plate, d in patches:
            area = 100 * (white - 10 ** (-d)) / (white - solid)
            grouped[x].append(area)
            records.append((batch, sheet, x, plate, d, area))
            if area < -AREA_EPS or area > 100 + AREA_EPS:
                warnings.append(f"{batch}/{sheet} at {x:g}%: apparent area {area:.3f}% outside 0..100; inspect anchors/patch")
    if len(grouped) < 3:
        raise InputError(f"{path}: at least one interior patch is required")
    return dict(identity=identity, batch=batch, sheets=anchors, groups=grouped,
                records=records, warnings=warnings, source=source)


def fitted_curve(groups):
    xs = sorted(groups)
    raw = [fmean(groups[x]) for x in xs]
    # Pooled adjacent violators, weighted by the number of observed patches.
    pools = []
    for i in range(1, len(xs) - 1):
        weight = len(groups[xs[i]])
        pool = [i, i, weight, raw[i] * weight]
        pools.append(pool)
        while len(pools) > 1:
            a, b = pools[-2:]
            if a[3] / a[2] <= b[3] / b[2]:
                break
            pools[-2:] = [[a[0], b[1], a[2] + b[2], a[3] + b[3]]]
    fitted = [0.0] * len(xs)
    fitted[-1] = 100.0
    for start, end, count, total in pools:
        fitted[start:end + 1] = [min(100, max(0, total / count))] * (end - start + 1)
    return xs, raw, fitted


def interpolate(xs, ys, x):
    j = bisect.bisect_left(xs, x)
    if xs[j] == x:
        return ys[j]
    ratio = (x - xs[j-1]) / (xs[j] - xs[j-1])
    return ys[j-1] + ratio * (ys[j] - ys[j-1])


def inverse(xs, ys, goal):
    # Keep the entire equal-valued section; decimal CSVs can round its value.
    lo = bisect.bisect_left(ys, goal - AREA_EPS)
    hi = bisect.bisect_right(ys, goal + AREA_EPS)
    if lo < hi:
        return xs[lo], xs[hi-1]
    j = bisect.bisect_left(ys, goal)
    ratio = (goal - ys[j-1]) / (ys[j] - ys[j-1])
    value = xs[j-1] + ratio * (xs[j] - xs[j-1])
    return value, value


def targets(path, xs):
    if path is None:
        return [(x, x) for x in xs], {"name": "linear", "source": "baseline nominal nodes"}
    rows, source = csv_input(path, TARGET)
    pairs = sorted((number(row["nominal_pct"], 100, f"{path}:{line} nominal_pct"),
                    number(row["target_pct"], 100, f"{path}:{line} target_pct")) for line, row in rows)
    if pairs[0] != (0, 0) or pairs[-1] != (100, 100) or len(pairs) < 3:
        raise InputError(f"{path}: target must include (0,0), (100,100) and an interior node")
    for (x, y), (u, v) in zip(pairs, pairs[1:]):
        if x == u or y > v:
            raise InputError(f"{path}: nominal positions must be unique and target nondecreasing")
    return pairs, source


def brief(run):
    return {k: run[k] for k in ("batch", "sheets", "source")}


def write_csv(path, header, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header)
        for row in rows:
            writer.writerow(row)  # float.__str__ preserves distinct binary64 CSV nodes.


def metrics(differences):
    return dict(count=len(differences), max_abs_pp=max(map(abs, differences)),
                mean_abs_pp=fmean(map(abs, differences)))


def plate_node(xs, fit, x, y):
    low, high = inverse(xs, fit, y)
    plate = (low + high) / 2 if x not in (0, 100) else x
    predicted = interpolate(xs, fit, plate)
    if abs(predicted - y) > AREA_EPS + 1e-12:
        raise InputError(f"target {y!r}% at {x!r}%: plate spacing cannot resolve inverse in binary64")
    return x, y, plate, low, high, predicted


def sheet_sensitivity(base, goals, plates):
    """Omit a whole sheet. Compare selected plates only on an unchanged grid."""
    rows, folds = [], []
    worst = None
    full_grid = set(base["groups"])
    for held_out in base["sheets"]:
        retained = defaultdict(list)
        for _, sheet, nominal, _, _, area in base["records"]:
            if sheet != held_out:
                retained[nominal].append(area)
        missing = sorted(full_grid - retained.keys())
        if not retained:
            status = "no remaining sheet"
        elif len(retained) < 3:
            status = "no remaining interior"
        elif missing:
            status = "reduced grid"
        else:
            status = "full grid"
        folds.append(dict(held_out=held_out, coverage=status, missing_baseline_nodes=missing))
        enough = len(retained) >= 3
        if enough:
            xs, _, fit = fitted_curve(retained)
        for x, y in goals:
            refit = low = high = delta = None
            note = status
            if enough:
                try:
                    _, _, refit, low, high, _ = plate_node(xs, fit, x, y)
                except InputError:
                    note = "unresolvable inverse"
                else:
                    delta = refit - plates[x]
                    if status == "full grid" and 0 < x < 100:
                        if worst is None or abs(delta) > abs(worst["delta_plate_pp"]):
                            worst = dict(held_out=held_out, nominal_pct=x, delta_plate_pp=delta)
            rows.append((held_out, note, x, y, plates[x], refit, low, high, delta))
    return rows, dict(folds=folds, worst_full_grid_interior=worst)


def calibrate(args):
    base = read_run(args.baseline, baseline=True)
    xs, raw, fit = fitted_curve(base["groups"])
    goals, target_info = targets(args.target, xs)
    warnings = list(base["warnings"])
    rows = [plate_node(xs, fit, x, y) for x, y in goals]
    plates = {row[0]: row[2] for row in rows}
    sensitivity_rows, sensitivity_summary = sheet_sensitivity(base, goals, plates)
    for x, a, b in zip(xs, raw, fit):
        if abs(a - b) > AREA_EPS:
            warnings.append(f"baseline {x:g}%: monotone fit adjusted {a:.3f}% to {b:.3f}%")
    second = None
    if args.reprint:
        second = read_run(args.reprint)
        if base["identity"] != second["identity"]:
            raise InputError("reprint condition, paper, ink, screen and measurement must match baseline")
        if second["batch"] == base["batch"]:
            raise InputError("reprint requires a distinct batch identifier")
        for _, sheet, x, plate, _, _ in second["records"]:
            if x not in plates:
                raise InputError(f"reprint {sheet}: nominal {x:g}% is absent from target")
            if abs(plate - plates[x]) > PLATE_TOL:
                raise InputError(f"reprint {sheet} {x:g}%: applied plate {plate:g}% differs from LUT {plates[x]:.5f}%")
        warnings.extend(second["warnings"])
    comparisons, before_errors, after_errors = [], [], []
    for x, y in goals:
        old = fmean(base["groups"][x]) if x in base["groups"] else None
        new = fmean(second["groups"][x]) if second and x in second["groups"] else None
        d0 = old - y if old is not None else None
        d1 = new - y if new is not None else None
        comparisons.append((x, y, old, d0, new, d1))
        if x not in (0, 100) and d0 is not None and d1 is not None:
            before_errors.append(d0)
            after_errors.append(d1)
    paired = None
    if before_errors:
        a, b = metrics(before_errors), metrics(after_errors)
        delta = a["max_abs_pp"] - b["max_abs_pp"]
        paired = dict(before=a, after=b, max_abs_reduction_pp=delta,
                      result="improved" if delta > AREA_EPS else "worse" if delta < -AREA_EPS else "unchanged")
    summary = dict(version=REVISION, condition=base["identity"], baseline=brief(base),
                   reprint=brief(second) if second else None, target=target_info,
                   units={"density_D": "log10 reflection density", "pct": "percent", "pp": "percentage points"},
                   count_target_interior=len(goals)-2, paired_interior=paired,
                   baseline_sheet_sensitivity=sensitivity_summary,
                   warnings=warnings, status="reprint supplied" if second else "model prediction only")
    out = args.out
    if out.exists() or out.is_symlink():
        raise InputError(f"{out}: destination exists; choose a new output directory")
    out.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=".tone-", dir=out.parent))
    try:
        write_csv(stage/"curve.csv", ("plate_pct","observations","raw_mean_pct","fit_pct","min_pct","max_pct"),
                  [(x,len(base["groups"][x]),a,b,min(base["groups"][x]),max(base["groups"][x]))
                   for x,a,b in zip(xs,raw,fit)])
        write_csv(stage/"lut.csv", ("nominal_pct","target_pct","plate_pct","plate_low_pct","plate_high_pct","predicted_pct"),rows)
        write_csv(stage/"comparison.csv", ("nominal_pct","target_pct","before_pct","before_error_pp","reprint_pct","reprint_error_pp"),comparisons)
        write_csv(stage/"sensitivity.csv", ("held_out_sheet","status","nominal_pct","target_pct","full_plate_pct",
                  "refit_plate_pct","refit_low_pct","refit_high_pct","delta_plate_pp"), sensitivity_rows)
        readings = base["records"] + (second["records"] if second else [])
        write_csv(stage/"normalized.csv", ("batch","sheet","nominal_pct","plate_pct","density_D","apparent_pct"),readings)
        (stage/"run.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False)+"\n", encoding="utf-8")
        os.rename(stage, out)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    print(f"{base['batch']}  |  {len(goals)} nodes  |  {out}/lut.csv")
    if paired:
        before_max = paired["before"]["max_abs_pp"]
        after_max = paired["after"]["max_abs_pp"]
        print(f"Paired interior {len(before_errors)}/{len(goals)-2} • max error {before_max:.3f} → {after_max:.3f} pp ({paired['result']})")
    else:
        print("No paired reprint interior measurements; predicted_pct is model output.")
    worst = sensitivity_summary["worst_full_grid_interior"]
    if worst:
        print(f"Leave-one-sheet-out • largest full-grid plate shift {worst['delta_plate_pp']:+.3f} pp "
              f"at {worst['nominal_pct']:g}% without {worst['held_out']}.")
    else:
        print("No comparable full-grid sheet omission; see sensitivity.csv for coverage.")
    if warnings:
        print(f"{len(warnings)} quality notes in {out}/run.json", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path, help="uncompensated press measurement CSV")
    parser.add_argument("--target", type=Path, help="desired tone CSV (default: linear)")
    parser.add_argument("--reprint", type=Path, help="measurement CSV from the compensated run")
    parser.add_argument("--out", type=Path, required=True, help="new output directory")
    try:
        calibrate(parser.parse_args())
    except (InputError, OSError, UnicodeError, csv.Error) as exc:
        parser.exit(2, f"tone: {exc}\n")


if __name__ == "__main__":
    main()
