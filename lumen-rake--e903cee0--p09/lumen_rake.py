#!/usr/bin/env python3
"""Integrate Type C IES photometry over vertical angular zones."""
import argparse
from dataclasses import dataclass
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sys
import tempfile


EDITIONS = {"IESNA91": 1991, "IESNA95": 1995, "IESNA:LM-63-1995": 1995,
            "IESNA:LM-63-2002": 2002, "IES:LM-63-2019": 2019}
DEFAULT_BOUNDS = list(range(0, 181, 10))


@dataclass
class Web:
    edition: int
    labels: dict
    vertical: list
    horizontal: list
    average_cd: list
    symmetry: str
    lamp_count: int
    lumens_per_lamp: float
    factors: dict
    warnings: list
    coverage: dict
    poles: dict


def increasing(values, label):
    if any(b <= a for a, b in zip(values, values[1:])):
        raise ValueError(f"{label} must be strictly increasing")


def parse(raw, assume_periodic=False):
    # Numbers and field markers use ASCII. Preserve old fixture metadata as Latin-1.
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("latin-1")
    lines = text.splitlines()
    edition = EDITIONS.get(lines[0].strip().upper()) if lines else None
    if edition is None:
        raise ValueError("unrecognized LM-63 header; use a 1991, 1995, 2002 or 2019 IES file")
    labels = {}
    for i, line in enumerate(lines[1:], start=1):
        if re.match(r'^\s*TILT\s*=', line, re.I):
            if line.split("=", 1)[1].strip().upper() != "NONE":
                raise ValueError("tilt data present; export a TILT=NONE distribution for the desired orientation")
            break
        match = re.match(r'^\s*\[([^]]+)\]\s*(.*)', line)
        if match and match[1].upper() in {"TEST", "MANUFAC", "LUMCAT", "LUMINAIRE"}:
            labels[match[1].upper()] = match[2].strip()
    else:
        raise ValueError("missing TILT=NONE marker")
    try:
        numbers = [float(token) for token in " ".join(lines[i + 1:]).replace(",", " ").split()]
    except ValueError:
        raise ValueError("non-numeric data after TILT marker; check the angle and candela tables") from None
    if len(numbers) < 13 or not all(map(math.isfinite, numbers)):
        raise ValueError("expected a complete numeric header and finite photometric values")
    lamps, rated, multiplier, nv, nh, kind, unit = numbers[:7]
    if kind != 1:
        raise ValueError(f"photometric type {kind:g}; select a Type C (1) file")
    if unit not in (1, 2) or lamps < 1 or not lamps.is_integer() or (rated != -1 and rated <= 0):
        raise ValueError("invalid unit, lamp count or lumens per lamp in numeric header")
    if not nv.is_integer() or not nh.is_integer() or nv < 2 or nh < 1:
        raise ValueError("expected integral angle counts, vertical >= 2 and horizontal >= 1")
    nv, nh = int(nv), int(nh)
    required = 13 + nv + nh + nv*nh
    if len(numbers) != required:
        raise ValueError(f"table length mismatch: expected {required} numeric values, received {len(numbers)}")
    v, h = numbers[13:13+nv], numbers[13+nv:13+nv+nh]
    increasing(v, "vertical angles")
    increasing(h, "horizontal angles")
    if (v[0], v[-1]) not in {(0, 90), (90, 180), (0, 180)}:
        raise ValueError("vertical coverage must be 0–90, 90–180 or 0–180 degrees")
    rows = numbers[13+nv+nh:]
    if min(rows) < 0:
        raise ValueError("candela readings must be nonnegative")
    rows = [rows[j:j+nv] for j in range(0, len(rows), nv)]
    ballast, second = numbers[10:12]
    factors = {"candela_multiplier": multiplier, "ballast_factor": ballast,
               "legacy_ballast_lamp_factor": second if edition == 1991 else 1.0}
    if any(f <= 0 for f in factors.values()):
        raise ValueError("applied intensity multipliers must be positive")
    scale = math.prod(factors.values())
    warnings = []
    if (v[0], v[-1]) != (0, 180):
        horizon = -1 if v[0] == 0 else 0
        warnings.append("Unmeasured hemisphere assumed dark.")
        if any(row[horizon] > 0 for row in rows):
            warnings.append("Nonzero horizon intensity; confirm hemisphere coverage with the fixture supplier.")
    coverage = {"measured_span_deg": h[-1]-h[0], "inferred_seam_deg": 0.0}
    interval = h[0], h[-1]
    if interval == (0, 0):
        symmetry, avg = "axisymmetric", list(rows[0])
    else:
        if interval == (0, 90):
            symmetry = "quarter"
        elif interval in ((0, 180), (90, 270)):
            symmetry = "half"
        elif h[0] == 0 and 180 < h[-1] <= 360:
            symmetry = "full"
        else:
            raise ValueError("unsupported horizontal coverage; use 0, 0–90, 0–180, 90–270 or a full circle")
        azimuth = list(h)
        if symmetry == "full" and h[-1] < 360:
            gap = 360 - h[-1]
            if edition == 2019 and not assume_periodic:
                raise ValueError(f"2019 open azimuth web has a {gap:g} degree seam; verify source or use --assume-periodic")
            coverage["inferred_seam_deg"] = gap
            azimuth.append(360.0)
            rows.append(rows[0])
            warnings.append(f"Open azimuth grid closed periodically through {gap:g} unmeasured degrees using plane 0.")
        elif symmetry == "full" and rows[0] != rows[-1]:
            warnings.append("0 and 360 degree planes differ; each supplied endpoint retained.")
        width = azimuth[-1] - azimuth[0]
        # Integral of a linear angular cell uses one half of its width at each endpoint.
        weights = [(b-a) / width * 0.5 for a,b in zip(azimuth, azimuth[1:])]
        avg = [math.fsum(w*rows[j][k] + w*rows[j+1][k] for j,w in enumerate(weights))
               for k in range(nv)]
    avg = [sample*scale for sample in avg]
    if not all(map(math.isfinite, avg)) or not math.isfinite(scale):
        raise ValueError("scaled candela exceeds finite numeric range")
    coverage["model"] = "periodic_interpolation" if coverage["inferred_seam_deg"] else symmetry
    poles = {}
    for k in (0, -1):
        if v[k] in (0, 180):
            values = [row[k] * scale for row in rows]
            low, high = min(values), max(values)
            if not math.isfinite(high):
                raise ValueError("scaled pole intensity exceeds finite numeric range")
            poles[str(int(v[k]))] = {"min": low, "max": high}
            if low != high:
                warnings.append(f"Pole {v[k]:g}° varies by C-plane: {low:g}–{high:g} cd.")
    factors["effective_multiplier"] = scale
    return Web(edition, labels, v, h, avg, symmetry, int(lamps), rated, factors, warnings, coverage, poles)


def ring(angle_a, angle_b, intensity_a, intensity_b):
    """Integral of a linear-in-theta intensity times sin(theta) around a complete ring."""
    half = math.radians((angle_b-angle_a)/2)
    mid = math.radians((angle_a+angle_b)/2)
    # sin(h)/h - cos(h) loses precision near zero.
    slope_weight = (half**2*(1/3-half**2/30) if half < 1e-3
                    else math.sin(half)/half-math.cos(half))
    area_weight = math.sin(mid)*math.sin(half)
    return math.tau*(intensity_a*(area_weight-math.cos(mid)*slope_weight)
                     + intensity_b*(area_weight+math.cos(mid)*slope_weight))


def flux_cones(web, percentages):
    """Invert cumulative emitted flux using the same continuous angular interpolant."""
    if any(not math.isfinite(q) or not 0 < q < 100 for q in percentages):
        raise ValueError("cone percentages must be strictly between 0 and 100")
    segments = list(zip(web.vertical, web.vertical[1:], web.average_cd, web.average_cd[1:]))
    fluxes = [ring(*segment) for segment in segments]
    total = math.fsum(fluxes)
    cones = []
    for q in percentages:
        target = total * (q/100)
        cumulative = 0.0
        angle = None
        for (a,b,ia,ib), flux in zip(segments, fluxes):
            if total and flux > 0 and cumulative + flux >= target:
                lo, hi = a, b
                for _ in range(60):
                    mid = (lo + hi) / 2
                    t = (mid-a)/(b-a)
                    if cumulative + ring(a,mid,ia,(1-t)*ia+t*ib) >= target:
                        hi = mid
                    else:
                        lo = mid
                angle = hi
                break
            cumulative += flux
        cones.append({"percent": q, "half_angle_deg": angle})
    return cones


def ledger(raw, filename, bounds, *, assume_periodic=False, percentiles=()):
    if len(bounds) < 2 or not all(map(math.isfinite, bounds)) or bounds[0] != 0 or bounds[-1] != 180:
        raise ValueError("zone boundaries must be finite, starting at 0 and ending at 180")
    increasing(bounds, "zone boundaries")
    web = parse(raw, assume_periodic)
    zones = []
    # Sweep the two sorted partitions; a measurement interval may span multiple requested zones.
    cursor = 0
    for lower, upper in zip(bounds, bounds[1:]):
        parts = []
        while cursor < len(web.vertical)-1:
            a,b = web.vertical[cursor:cursor+2]
            if a >= upper:
                break
            lo, hi = max(a,lower), min(b,upper)
            if lo < hi:
                left, right = web.average_cd[cursor:cursor+2]
                # Interpolation in degrees is equivalent to interpolation in radians.
                def interpolate(x):
                    t = (x-a)/(b-a)
                    return (1-t)*left + t*right
                parts.append(ring(lo, hi, interpolate(lo), interpolate(hi)))
            if b > upper:
                break
            cursor += 1
        zones.append({"from_deg":lower, "to_deg":upper, "solid_angle_sr":ring(lower,upper,1,1),
                      "flux_lm":math.fsum(parts)})
    total = math.fsum(row["flux_lm"] for row in zones)
    if not math.isfinite(total):
        raise ValueError("integrated flux exceeds finite numeric range")
    for zone in zones:
        zone["percent_fixture"] = zone["flux_lm"]/total*100 if total else None
    if not total:
        web.warnings.append("Total flux is zero; percentages are undefined.")
    return {"source":filename, "sha256":hashlib.sha256(raw).hexdigest(), "edition":web.edition,
            "metadata":web.labels, "photometric_type":"C", "symmetry":web.symmetry,
            "horizontal_coverage":web.coverage, "pole_readings_cd":web.poles,
            "flux_cones":flux_cones(web, percentiles), "horizontal_deg":web.horizontal, "vertical_deg":web.vertical,
            "photometry":"absolute" if web.lumens_per_lamp == -1 else "relative",
            "lamp_count":web.lamp_count, "lumens_per_lamp":web.lumens_per_lamp,
            "factors":web.factors, "total_flux_lm":total, "zones":zones, "warnings":web.warnings}


def table(result):
    lines = [f"{result['source']}  |  Type C · {result['symmetry']} · LM-63 {result['edition']}",
             f"{'Zone (deg)':>16}  {'sr':>10}  {'Flux (lm)':>14}  {'Fixture %':>10}"]
    for row in result["zones"]:
        label = f"{row['from_deg']:g}–{row['to_deg']:g}"
        pct = row["percent_fixture"]
        pct = f"{pct:.2f}" if pct is not None else "—"
        lines.append(f"{label:>16}  {row['solid_angle_sr']:10.5f}  {row['flux_lm']:14.3f}  {pct:>10}")
    lines.append(f"Total flux  {result['total_flux_lm']:.3f} lm")
    lines.extend(f"Note  {message}" for message in result["warnings"])
    for cone in result["flux_cones"]:
        angle = cone["half_angle_deg"]
        value = "undefined at zero flux" if angle is None else f"{angle:.4f}° from nadir"
        lines.append(f'{cone["percent"]:g}% flux cone  {value}')
    return "\n".join(lines)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("input", type=Path, help="LM-63 file with TILT=NONE")
    cli.add_argument("--zones", metavar="0,30,...,180", help="increasing boundaries in degrees; default every 10°")
    cli.add_argument("--format", choices=("table","json"), default="table")
    cli.add_argument("-o", "--output", type=Path, help="save the complete result atomically (default stdout)")
    cli.add_argument("--assume-periodic", action="store_true", help="explicitly close an incomplete 2019 azimuth web")
    cli.add_argument("--cones", default="", help="comma-separated flux percentages, e.g. 10,50,90")
    args = cli.parse_args()
    try:
        bounds = DEFAULT_BOUNDS if args.zones is None else [float(x) for x in args.zones.split(",")]
        percentiles = [float(p) for p in args.cones.split(",")] if args.cones else []
        result = ledger(args.input.read_bytes(), args.input.name, bounds,
                        assume_periodic=args.assume_periodic, percentiles=percentiles)
        output = (json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False)
                  if args.format == "json" else table(result)) + "\n"
        if args.output is None:
            sys.stdout.write(output)
        else:
            if args.output.exists() and args.input.samefile(args.output):
                raise ValueError("choose an output path different from the input IES file")
            with tempfile.NamedTemporaryFile(dir=args.output.parent, delete=False) as temp:
                path = Path(temp.name)
                try:
                    temp.write(output.encode("utf-8"))
                    temp.close()
                    os.replace(path,args.output)
                finally:
                    path.unlink(missing_ok=True)
    except (OSError, ValueError, OverflowError) as exc:
        cli.exit(2, f"lumen-rake: {exc}\n")


if __name__ == "__main__":
    main()
