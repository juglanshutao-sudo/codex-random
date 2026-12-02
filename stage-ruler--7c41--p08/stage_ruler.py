"""Fit a stage micrometer and measure line segments in orthogonal image axes."""
import argparse
import csv
import hashlib
import io
import json
import math
import os
import sys
import tempfile
from collections import defaultdict
from decimal import Decimal, InvalidOperation, MAX_EMAX, MIN_EMIN, ROUND_05UP, localcontext
from pathlib import Path

MARK = ("config", "axis", "index", "pitch", "unit", "px")
REFERENCE = ("config", "reference", "pitch", "expanded_u", "k", "unit")
LINE = ("config", "image", "segment", "x1", "y1", "x2", "y2")
UNITS = {"nm": 0.001, "um": 1.0, "µm": 1.0, "μm": 1.0, "mm": 1000.0}
LEDGER = "stage-ruler/calibration/1"
LEDGER_WITH_REFERENCE = "stage-ruler/calibration/2"
OLD_REPORT = "stage-ruler/measurements/1"
REPORT = "stage-ruler/measurements/2"


def number(value):
    x = float(value)
    if not math.isfinite(x):
        raise ValueError(f"non-finite number {value!r}")
    return x


def checked_rows(rows, fields):
    if not isinstance(rows, list) or not rows:
        raise ValueError("expected at least one data row")
    for idx, row in enumerate(rows, 2):
        if not isinstance(row, dict) or set(row) != set(fields):
            raise ValueError(f"row {idx}: missing or extra columns")
        if any(not isinstance(v, str) or not v.strip() or not v.isprintable() for v in row.values()):
            raise ValueError(f"row {idx}: expected non-empty text in every field")
        yield idx, {k: v.strip() for k, v in row.items()}


def read_csv(path, fields):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if sorted(reader.fieldnames or []) != sorted(fields):
            raise ValueError(f"{path}: expected columns {','.join(fields)}")
        return list(reader)


def axis_fit(points):
    points.sort()
    indices, pitches, pixels = zip(*points)
    if len(points) < 2:
        raise ValueError("need at least two marks")
    if len(set(indices)) != len(indices):
        raise ValueError("duplicate mark index")
    if any(not math.isclose(p, pitches[0], rel_tol=1e-12) for p in pitches):
        raise ValueError("inconsistent mark pitch on one axis")
    direction = 1 if pixels[-1] > pixels[0] else -1
    if any(direction * (b - a) <= 0 for a, b in zip(pixels, pixels[1:])):
        raise ValueError("pixel positions must increase or decrease with mark index")
    span = abs(pixels[-1] - pixels[0])
    if span <= 64 * math.ulp(max(1.0, *map(abs, pixels))):
        raise ValueError("pixel span too small to resolve slope")

    # Work around the first mark to preserve small displacements at high coordinates.
    x = [(i - indices[0]) * pitches[0] for i in indices]
    y = [p - pixels[0] for p in pixels]
    x_bar, y_bar = math.fsum(x) / len(x), math.fsum(y) / len(y)
    xc = [v - x_bar for v in x]
    sxx = math.fsum(v * v for v in xc)
    slope = number(math.fsum(v * (p - y_bar) for v, p in zip(xc, y)) / sxx)
    scale = number(1 / abs(slope))
    residuals = [number((p - y_bar) - slope * v) for p, v in zip(y, xc)]
    dof = len(points) - 2
    slope_se = number(math.hypot(*residuals) / math.sqrt(dof) / math.sqrt(sxx)) if dof else None
    scale_u = number((slope_se / abs(slope)) * scale) if dof else None
    intercept = number(pixels[0] + y_bar - slope * (indices[0] * pitches[0] + x_bar))
    return {"slope_px_per_um": slope, "intercept_px": intercept, "um_per_px": scale,
            "slope_se_px_per_um": slope_se, "u_um_per_px": scale_u, "dof": dof,
            "residuals_px": [{"index": i, "observed_minus_fitted": v} for i, v in zip(indices, residuals)]}


def calibrate(rows, references=None):
    groups = defaultdict(lambda: defaultdict(list))
    for idx, row in checked_rows(rows, MARK):
        axis, unit = row["axis"], row["unit"]
        if axis not in ("x", "y") or unit not in UNITS:
            raise ValueError(f"row {idx}: axis must be x/y and unit one of nm, um, µm, mm")
        try:
            pitch = number(number(row["pitch"]) * UNITS[unit])
            if pitch <= 0:
                raise ValueError("pitch must be positive")
            groups[row["config"]][axis].append((int(row["index"]), pitch, number(row["px"])))
        except ValueError as exc:
            raise ValueError(f"mark row {idx}: {exc}") from exc
    profiles = {}
    for config, axes in groups.items():
        profiles[config] = {}
        for axis in ("x", "y"):
            try:
                profiles[config][axis] = axis_fit(axes[axis])
            except (ValueError, ArithmeticError) as exc:
                raise ValueError(f"{config}/{axis}: {exc}") from exc
    ledger = {"schema": LEDGER, "marks": rows, "profiles": profiles}
    if references is not None:
        by_config = {}
        for idx, row in checked_rows(references, REFERENCE):
            config, unit = row["config"], row["unit"]
            if config not in groups or config in by_config or unit not in UNITS:
                raise ValueError(f"reference row {idx}: unknown/duplicate config or invalid unit")
            pitch = number(row["pitch"])
            expanded, k = number(row["expanded_u"]), number(row["k"])
            if pitch <= 0 or expanded < 0 or k <= 0:
                raise ValueError(f"reference row {idx}: expected positive pitch and k, nonnegative uncertainty")
            pitch_um = number(pitch * UNITS[unit])
            for axis in ("x", "y"):
                if not math.isclose(groups[config][axis][0][1], pitch_um, rel_tol=1e-12):
                    raise ValueError(f"{config}/{axis}: reference pitch differs from mark pitch")
            by_config[config] = {"reference": row["reference"], "relative_standard_u": number(expanded / k / pitch)}
        ledger.update(schema=LEDGER_WITH_REFERENCE, reference_rows=references, shared_pitch=by_config)
    return ledger


def json_text(obj):
    return json.dumps(obj, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + "\n"


def digest(obj):
    return hashlib.sha256(json_text(obj).encode()).hexdigest()


def verify_ledger(ledger):
    if not isinstance(ledger, dict) or ledger.get("schema") not in (LEDGER, LEDGER_WITH_REFERENCE):
        raise ValueError("expected a Stage Ruler calibration ledger")
    rebuilt = calibrate(ledger.get("marks"), ledger.get("reference_rows"))
    if digest(ledger) != digest(rebuilt):
        raise ValueError("stored calibration disagrees with its mark observations")
    return rebuilt


def pixel_delta(start, end):
    try:
        left, right = Decimal(start), Decimal(end)
    except InvalidOperation as exc:
        raise ValueError(f"invalid decimal pixel endpoint in {start!r}, {end!r}") from exc
    if not left.is_finite() or not right.is_finite():
        raise ValueError("non-finite pixel endpoint")
    with localcontext() as ctx:
        # Even half the smallest binary64 subnormal is exact in 1,075 decimal
        # places. 1,100 significant digits suffice for every conversion midpoint.
        # ROUND_05UP keeps an inexact difference on its original side of such a
        # midpoint, even for endpoints whose exponents are thousands apart.
        ctx.prec, ctx.rounding = 1100, ROUND_05UP
        ctx.Emax, ctx.Emin = MAX_EMAX, MIN_EMIN
        displacement = number(right - left)
    if displacement == 0 and left != right:
        raise ValueError("pixel displacement too small to represent")
    return displacement


def measure(ledger, rows, schema=REPORT):
    ledger = verify_ledger(ledger)
    if schema not in (OLD_REPORT, REPORT):
        raise ValueError("unknown measurement report schema")
    if schema == OLD_REPORT and ledger["schema"] != LEDGER:
        raise ValueError("historical reports require a v1 calibration")
    results, seen = [], set()
    for idx, row in checked_rows(rows, LINE):
        key = (row["config"], row["image"], row["segment"])
        if key in seen:
            raise ValueError(f"row {idx}: duplicate config/image/segment")
        seen.add(key)
        if key[0] not in ledger["profiles"]:
            raise ValueError(f"row {idx}: no calibration for configuration {key[0]!r}")
        profile = ledger["profiles"][key[0]]
        if schema == OLD_REPORT:
            d = [number(number(row[a + "2"]) - number(row[a + "1"])) for a in ("x", "y")]
        else:
            d = [pixel_delta(row[a + "1"], row[a + "2"]) for a in ("x", "y")]
        physical = [number(px * profile[a]["um_per_px"]) for a, px in zip(("x", "y"), d)]
        if schema == REPORT and any(px and um == 0 for px, um in zip(d, physical)):
            raise ValueError(f"row {idx}: physical displacement too small to represent")
        length = number(math.hypot(*physical))
        u, status = None, "zero-length"
        if length > 0:
            # Ignore unused axes; an unavailable SE there cannot affect this segment.
            terms = []
            status = "fit-only"
            for a, px, um in zip(("x", "y"), d, physical):
                if px == 0:
                    continue
                u_scale = profile[a]["u_um_per_px"]
                if u_scale is None:
                    status = "insufficient-dof"
                    break
                terms.append(number((um / length) * px * u_scale))
            if status == "fit-only":
                u = number(math.hypot(*terms))
        result = {**row, "dx_um": physical[0], "dy_um": physical[1],
                  "length_um": length, "u_fit_um": u, "u_status": status}
        if "shared_pitch" in ledger:
            source = ledger["shared_pitch"].get(key[0])
            pitch_u = number(length * source["relative_standard_u"]) if source else None
            combined = number(math.hypot(u, pitch_u)) if u is not None and pitch_u is not None else None
            result.update(pitch_reference=source["reference"] if source else None,
                          u_shared_pitch_um=pitch_u, u_fit_and_pitch_um=combined)
        results.append(result)
    return {"schema": schema, "calibration": ledger, "calibration_sha256": digest(ledger),
            "segments": rows, "results": results}


def replay(report):
    if not isinstance(report, dict) or report.get("schema") not in (OLD_REPORT, REPORT):
        raise ValueError("expected a Stage Ruler measurement report")
    rebuilt = measure(report.get("calibration"), report.get("segments"), report["schema"])
    if digest(rebuilt) != digest(report):
        raise ValueError("stored report disagrees with replay of original inputs")
    return rebuilt


def export_csv(report):
    results = replay(report)["results"]
    stream = io.StringIO(newline="")
    fields = [*LINE, "dx_um", "dy_um", "length_um", "u_fit_um", "u_status"]
    if "shared_pitch" in report["calibration"]:
        fields.extend(["pitch_reference", "u_shared_pitch_um", "u_fit_and_pitch_um"])
    writer = csv.DictWriter(stream, fieldnames=[*fields, "calibration_sha256"])
    writer.writeheader()
    for r in results:
        writer.writerow({**r, "calibration_sha256": report["calibration_sha256"]})
    return stream.getvalue()


def read_json(path):
    def unique(pairs):
        fields = dict(pairs)
        if len(fields) != len(pairs):
            raise ValueError("duplicate key in JSON document")
        return fields
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)


def save(path, content, inputs):
    for source in inputs:
        if path.resolve() == source.resolve() or (path.exists() and path.samefile(source)):
            raise ValueError("output must be separate from the input files")
    with tempfile.NamedTemporaryFile(mode="w", newline="", encoding="utf-8",
                                     dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
    try:
        with tmp.open("w", encoding="utf-8", newline="") as f:
            f.write(content)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    for name, args, help_text in [
            ("calibrate", ["marks"], "fit both axes for each configuration in a marks CSV"),
            ("measure", ["ledger", "segments"], "measure pixel endpoints from a CSV"),
            ("remeasure", ["report"], "verify a report and compute it again using current arithmetic"),
            ("export", ["report"], "export measured lengths with their calibration source"),
            ("replay", ["report"], "recompute all fits and lengths from one report")]:
        cmd = sub.add_parser(name, help=help_text)
        for arg in args:
            cmd.add_argument(arg, type=Path)
        if name == "calibrate":
            cmd.add_argument("--references", type=Path, help="optional per-config shared ruler pitch budgets (CSV)")
        if name != "replay":
            cmd.add_argument("-o", "--output", required=True, type=Path)
    a = p.parse_args(argv)
    try:
        if a.action == "calibrate":
            inputs = [a.marks]
            refs = None
            if a.references is not None:
                inputs.append(a.references)
                refs = read_csv(a.references, REFERENCE)
            result = calibrate(read_csv(a.marks, MARK), refs)
            output = json_text(result)
            message = f"{len(result['profiles'])} configuration(s) calibrated"
        elif a.action == "measure":
            inputs = [a.ledger, a.segments]
            result = measure(read_json(a.ledger), read_csv(a.segments, LINE))
            output = json_text(result)
            message = f"{len(result['results'])} segment(s) measured"
        else:
            inputs = [a.report]
            source = read_json(a.report)
            if isinstance(source, dict) and source.get("schema") == OLD_REPORT:
                print("Historical v1 uses binary endpoint subtraction. Use remeasure to obtain current lengths.",
                      file=sys.stderr)
            if a.action == "export":
                output = export_csv(source)
                message = "measurements exported"
            else:
                result = replay(source)
                if a.action == "replay":
                    print(f"VERIFIED {result['schema']}, {len(result['results'])} segment(s), "
                          f"calibration {result['calibration_sha256']}")
                    return 0
                output = json_text(measure(result["calibration"], result["segments"]))
                message = "remeasured from verified source inputs"
        save(a.output, output, inputs)
        print(f"{message} -> {a.output}")
        return 0
    except (ValueError, OSError, ArithmeticError, csv.Error) as exc:
        print(f"stage-ruler: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
