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
from pathlib import Path

MARK = ("config", "axis", "index", "pitch", "unit", "px")
LINE = ("config", "image", "segment", "x1", "y1", "x2", "y2")
UNITS = {"nm": 0.001, "um": 1.0, "µm": 1.0, "μm": 1.0, "mm": 1000.0}
LEDGER = "stage-ruler/calibration/1"
REPORT = "stage-ruler/measurements/1"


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


def calibrate(rows):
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
    return {"schema": LEDGER, "marks": rows, "profiles": profiles}


def json_text(obj):
    return json.dumps(obj, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + "\n"


def digest(obj):
    return hashlib.sha256(json_text(obj).encode()).hexdigest()


def verify_ledger(ledger):
    if not isinstance(ledger, dict) or ledger.get("schema") != LEDGER:
        raise ValueError("expected a Stage Ruler calibration ledger")
    rebuilt = calibrate(ledger.get("marks"))
    if digest(ledger) != digest(rebuilt):
        raise ValueError("stored calibration disagrees with its mark observations")
    return rebuilt


def measure(ledger, rows):
    ledger = verify_ledger(ledger)
    results, seen = [], set()
    for idx, row in checked_rows(rows, LINE):
        key = (row["config"], row["image"], row["segment"])
        if key in seen:
            raise ValueError(f"row {idx}: duplicate config/image/segment")
        seen.add(key)
        if key[0] not in ledger["profiles"]:
            raise ValueError(f"row {idx}: no calibration for configuration {key[0]!r}")
        profile = ledger["profiles"][key[0]]
        d = [number(number(row[a + "2"]) - number(row[a + "1"])) for a in ("x", "y")]
        physical = [number(px * profile[a]["um_per_px"]) for a, px in zip(("x", "y"), d)]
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
        results.append({**row, "dx_um": physical[0], "dy_um": physical[1],
                        "length_um": length, "u_fit_um": u, "u_status": status})
    return {"schema": REPORT, "calibration": ledger, "calibration_sha256": digest(ledger),
            "segments": rows, "results": results}


def replay(report):
    if not isinstance(report, dict) or report.get("schema") != REPORT:
        raise ValueError("expected a Stage Ruler measurement report")
    rebuilt = measure(report.get("calibration"), report.get("segments"))
    if digest(rebuilt) != digest(report):
        raise ValueError("stored report disagrees with replay of original inputs")
    return rebuilt


def export_csv(report):
    results = replay(report)["results"]
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=(*LINE, "dx_um", "dy_um", "length_um",
                                                 "u_fit_um", "u_status", "calibration_sha256"))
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
            ("export", ["report"], "export measured lengths with their calibration source"),
            ("replay", ["report"], "recompute all fits and lengths from one report")]:
        cmd = sub.add_parser(name, help=help_text)
        for arg in args:
            cmd.add_argument(arg, type=Path)
        if name != "replay":
            cmd.add_argument("-o", "--output", required=True, type=Path)
    a = p.parse_args(argv)
    try:
        if a.action == "calibrate":
            inputs = [a.marks]
            result = calibrate(read_csv(a.marks, MARK))
            output = json_text(result)
            message = f"{len(result['profiles'])} configuration(s) calibrated"
        elif a.action == "measure":
            inputs = [a.ledger, a.segments]
            result = measure(read_json(a.ledger), read_csv(a.segments, LINE))
            output = json_text(result)
            message = f"{len(result['results'])} segment(s) measured"
        elif a.action == "export":
            inputs = [a.report]
            output = export_csv(read_json(a.report))
            message = "measurements exported"
        else:
            result = replay(read_json(a.report))
            print(f"VERIFIED {len(result['results'])} segment(s), calibration {result['calibration_sha256']}")
            return 0
        save(a.output, output, inputs)
        print(f"{message} -> {a.output}")
        return 0
    except (ValueError, OSError, ArithmeticError, csv.Error) as exc:
        print(f"stage-ruler: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
