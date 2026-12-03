#!/usr/bin/env python3
"""Offline acid-side Gran F1 notebook. All fitted volumes use mL."""
import argparse
import csv
from dataclasses import dataclass
import hashlib
import io
import json
import math
from pathlib import Path
import shutil
import statistics
import sys
import tempfile

MASS_PER_MEQ = 50.0435
UNITS = {"acid_ml": 1.0, "acid_ul": 1000.0, "acid_counts": None}


@dataclass(frozen=True)
class Point:
    line: int
    reading: str
    volume: float
    ph: float
    f1: float


def unique_fields(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate sample metadata key: {key}")
        obj[key] = value
    return obj


def number(value, label):
    if isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number")
    try:
        result = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{label} must be a finite number") from None
    if not math.isfinite(result):
        raise ValueError(f"{label} must be a finite number")
    return result


def positive(value, label):
    result = number(value, label)
    if result <= 0:
        raise ValueError(f"{label} must be positive")
    return result


def parse_points(meta, source):
    if not isinstance(meta, dict):
        raise ValueError("sample metadata must be a JSON object")
    if not isinstance(meta.get("sample_id"), str) or not meta["sample_id"].strip():
        raise ValueError("sample_id must be a nonempty string")
    if meta.get("sample_type") not in ("filtered", "whole"):
        raise ValueError("sample_type must be filtered or whole")
    sample = positive(meta.get("sample_ml"), "sample_ml")
    concentration = positive(meta.get("acid_eq_per_l"), "acid_eq_per_l")
    factor = positive(meta.get("acid_factor"), "acid_factor")
    reader = csv.reader(io.StringIO(source.decode("utf-8-sig"), newline=""), strict=True)
    header = next(reader, [])
    if len(header) != 2 or header[0] not in UNITS or header[1] != "pH":
        raise ValueError("CSV header must be acid_ml,pH or acid_ul,pH or acid_counts,pH")
    scale = UNITS[header[0]] or positive(meta.get("counts_per_ml"), "counts_per_ml")
    points = []
    for row in reader:
        line = reader.line_num
        if len(row) != 2:
            raise ValueError(f"line {line}: expected two fields")
        raw = number(row[0], f"line {line} cumulative acid")
        v = number(raw / scale, f"line {line} volume in mL")
        ph = number(row[1], f"line {line} pH")
        if v < 0 or (points and v <= points[-1].volume):
            raise ValueError(f"line {line}: cumulative volume must be nonnegative and strictly increasing")
        if not 0 <= ph <= 14:
            raise ValueError(f"line {line}: pH must be in [0,14] for this freshwater workflow")
        f1 = number((sample + v) * 10 ** (-ph), f"line {line} F1")
        points.append(Point(line, row[0], v, ph, f1))
    return points, header[0], scale, positive(concentration * factor * 1000 / sample, "conversion factor")


def fit(points, conv):
    if len(points) < 4:
        raise ValueError("window needs at least four readings")
    if min(p.ph for p in points) == max(p.ph for p in points):
        raise ValueError("no pH response across window")
    x = [p.volume for p in points]
    y = [p.f1 for p in points]
    xbar, ybar = statistics.mean(x), statistics.mean(y)
    xx = sum((v - xbar) ** 2 for v in x)
    yy = sum((v - ybar) ** 2 for v in y)
    if not xx or not yy:
        raise ValueError("constant volume or F1")
    slope = number(sum((p.volume - xbar) * (p.f1 - ybar) for p in points) / xx, "slope")
    if slope <= 0:
        raise ValueError("nonpositive F1 slope")
    endpoint = number(xbar - ybar / slope, "endpoint")
    if endpoint >= x[0]:
        raise ValueError("endpoint must precede acid-side fit window")
    intercept = number(ybar - slope * xbar, "intercept")
    sse = sum((p.f1 - slope * (p.volume - endpoint)) ** 2 for p in points)
    meq = number(endpoint * conv, "meq/L")
    return dict(first_line=points[0].line, last_line=points[-1].line, n=len(x),
                slope=slope, intercept=intercept, endpoint_ml=endpoint, meq_l=meq,
                mg_l_as_caco3=number(meq * MASS_PER_MEQ, "mg/L as CaCO3"),
                r2=number(1 - sse / yy, "R squared"), rmse_f1=math.sqrt(sse / len(x)))


def omit_diagnostics(points, conversion, baseline):
    """Refit the exact selected rows, dropping only the row named in each record."""
    by_line = {}
    for index, point in enumerate(points):
        try:
            model = fit(points[:index] + points[index + 1:], conversion)
            entry = dict(omit_endpoint_ml=model["endpoint_ml"],
                         omit_delta_ml=model["endpoint_ml"] - baseline["endpoint_ml"],
                         omit_delta_meq_l=model["meq_l"] - baseline["meq_l"], omit_issue="")
        except ValueError as exc:
            entry = dict(omit_endpoint_ml="", omit_delta_ml="", omit_delta_meq_l="",
                         omit_issue=str(exc))
        by_line[point.line] = entry
    valid = [line for line, entry in by_line.items() if not entry["omit_issue"]]
    strongest = max(valid, key=lambda line: abs(by_line[line]["omit_delta_ml"]), default=None)
    return by_line, {
        "valid": len(valid), "attempted": len(points), "strongest_source_line": strongest,
        "strongest_delta_ml": by_line[strongest]["omit_delta_ml"] if strongest is not None else None,
        "strongest_delta_meq_l": by_line[strongest]["omit_delta_meq_l"] if strongest is not None else None,
    }


def write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def build(meta, source, ceiling, bounds, reason):
    pts, unit, scale, conv = parse_points(meta, source)
    if not 0 < ceiling <= 4.2:
        raise ValueError("pH ceiling must be >0 and <=4.2")
    if not pts:
        raise ValueError("CSV contains no data")
    if bounds:
        try:
            first, last = map(int, bounds.split(":"))
            lines = [p.line for p in pts]
            lo, hi = lines.index(first), lines.index(last) + 1
        except ValueError:
            raise ValueError("--rows needs two existing CSV line numbers FIRST:LAST") from None
        if not (reason and reason.strip()):
            raise ValueError("--rows requires --reason")
    else:
        # After the last out-of-band reading, use the whole eligible suffix.
        lo = max((i + 1 for i,p in enumerate(pts) if p.ph > ceiling), default=0)
        hi = len(pts)
    sub = pts[lo:hi]
    if any(p.ph > ceiling for p in sub):
        raise ValueError("manual window crosses pH ceiling")
    chosen = fit(sub, conv)
    omissions, influence = omit_diagnostics(sub, conv, chosen)
    windows = []
    for a in range(max(0, lo - 2), min(len(pts), lo + 3)):
        for b in range(max(a + 4, hi - 2), min(len(pts), hi + 2) + 1):
            trial = pts[a:b]
            record = dict(first_line=trial[0].line, last_line=trial[-1].line, n=len(trial))
            if max(p.ph for p in trial) > 4.2:
                record["issue"] = "crosses acid-side screening cap 4.2"
            else:
                try:
                    record.update(fit(trial, conv))
                except ValueError as exc:
                    record["issue"] = str(exc)
            windows.append(record)
    vals = [w["meq_l"] for w in windows if "meq_l" in w]
    warnings = []
    if min(p.ph for p in sub) > 3.5:
        warnings.append("Selected window does not reach pH 3.5; inspect acid-side coverage.")
    if chosen["n"] == 4:
        warnings.append("Only four readings in selected window; sensitivity checks may be limited.")
    if any(p.ph > q.ph for q,p in zip(pts,pts[1:])):
        warnings.append("pH increases at one or more additions; check electrode/field log.")
    if chosen["r2"] < .98:
        warnings.append("R² below local screening threshold 0.98; inspect residuals.")
    if len(vals) < 2:
        warnings.append("No valid alternate window; window sensitivity is untested.")
    result = dict(method="post-equivalence Gran F1, unweighted OLS", sample=meta,
                  quantity="alkalinity" if meta["sample_type"] == "filtered" else "ANC",
                  input_volume=unit, units_per_ml=scale, input_sha256=hashlib.sha256(source).hexdigest(),
                  selected=chosen, leave_one_out=influence, selection=dict(mode="manual" if bounds else "acidic suffix",
                  ph_ceiling=ceiling, reason=reason), window_meq_l_range=[min(vals),max(vals)],
                  valid_windows=len(vals), windows_examined=len(windows), warnings=warnings)
    point_rows = []
    for i,p in enumerate(pts):
        inside = lo <= i < hi
        residual = p.f1 - chosen["slope"] * (p.volume - chosen["endpoint_ml"]) if inside else ""
        point_rows.append(dict(source_line=p.line, raw_reading=p.reading, acid_ml=p.volume, pH=p.ph,
                               f1=p.f1, selected=int(inside), residual_f1=residual,
                               decision="used" if inside else "outside selected rows",
                               **omissions.get(p.line, dict(omit_endpoint_ml="", omit_delta_ml="",
                                                           omit_delta_meq_l="", omit_issue=""))))
    return result, windows, point_rows


def report(r):
    f = r["selected"]
    low, high = r["window_meq_l_range"]
    lines = [str(r["sample"]["sample_id"]), f'{r["quantity"]}  {f["meq_l"]:.5g} meq/L   {f["mg_l_as_caco3"]:.5g} mg/L as CaCO3',
             f'Endpoint  {f["endpoint_ml"]:.7g} mL   ({f["endpoint_ml"]*r["units_per_ml"]:.7g} {r["input_volume"][5:]})',
             f'CSV lines {f["first_line"]}–{f["last_line"]}   n={f["n"]}   R²={f["r2"]:.6f}',
             f'Window sensitivity  {low:.6g} to {high:.6g} meq/L   {r["valid_windows"]}/{r["windows_examined"]} windows',
             'Spread describes alternative fits, not measurement uncertainty.']
    influence = r["leave_one_out"]
    strongest = influence["strongest_source_line"]
    if strongest is None:
        lines.append("Leave-one-out: no valid refit. Inspect omit_issue in points.csv.")
    else:
        lines.append(f'Omitting CSV line {strongest} gives largest absolute endpoint change: '
                     f'{influence["strongest_delta_ml"]:+.6g} mL '
                     f'({influence["strongest_delta_meq_l"]:+.6g} meq/L); '
                     f'{influence["valid"]}/{influence["attempted"]} valid omissions.')
    lines += [f"Check: {w}" for w in r["warnings"]]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sample", type=Path, help="sample parameters JSON")
    parser.add_argument("csv", type=Path, help="cumulative volume and pH")
    parser.add_argument("--out", type=Path, required=True, help="new output directory")
    parser.add_argument("--ph-max", type=float, default=3.8, help="selected pH ceiling, default 3.8")
    parser.add_argument("--rows", help="manual inclusive source CSV line numbers FIRST:LAST")
    parser.add_argument("--reason", help="recorded rationale, required for manual selection")
    args = parser.parse_args()
    stage = None
    try:
        sample_bytes = args.sample.read_bytes()
        csv_bytes = args.csv.read_bytes()
        meta = json.loads(sample_bytes.decode("utf-8-sig"), object_pairs_hook=unique_fields)
        result, wins, pts = build(meta, csv_bytes, args.ph_max, args.rows, args.reason)
        result["sources"] = {
            "metadata": {"filename": args.sample.name, "archive": "source/sample.json",
                         "sha256": hashlib.sha256(sample_bytes).hexdigest()},
            "readings": {"filename": args.csv.name, "archive": "source/readings.csv",
                         "sha256": result["input_sha256"]},
        }
        if args.out.exists():
            raise ValueError("--out already exists; choose a new directory")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        stage = Path(tempfile.mkdtemp(prefix=".gran-", dir=args.out.parent))
        (stage / "source").mkdir()
        (stage / "source/sample.json").write_bytes(sample_bytes)
        (stage / "source/readings.csv").write_bytes(csv_bytes)
        (stage/"result.json").write_text(json.dumps(result,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf-8")
        write_csv(stage/"points.csv", pts[0].keys(), pts)
        write_csv(stage/"windows.csv", [*result["selected"],"issue"], wins)
        summary = report(result)
        (stage/"report.txt").write_text(summary+"\n",encoding="utf-8")
        stage.rename(args.out)
        print(summary)
        return 0
    except (ValueError, OSError, csv.Error, OverflowError) as exc:
        print(f"gran: {exc}",file=sys.stderr)
        return 2
    finally:
        if stage is not None and stage.exists():
            shutil.rmtree(stage)


if __name__ == "__main__":
    sys.exit(main())
