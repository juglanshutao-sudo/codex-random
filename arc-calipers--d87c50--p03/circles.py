"""Two circle estimators sharing a coordinate frame. All outputs use the input units."""
import argparse
import csv
from dataclasses import asdict, dataclass
import json
import math
import sys

import numpy as np
from scipy.optimize import least_squares


@dataclass
class Fit:
    method: str
    status: str
    x: float | None = None
    y: float | None = None
    radius: float | None = None
    rms: float | None = None
    jac_condition: float | None = None
    nfev: int = 0
    line_rms: float | None = None
    diagnostics: tuple[str, ...] = ()


def distances(points, center):
    """Radial distances as |center| + shifts, avoiding far-center subtraction."""
    delta = center - points
    lengths = np.hypot(delta[:, 0], delta[:, 1])
    base = np.hypot(*center)
    denom = lengths + base
    shifts = np.divide(
        np.sum(points * (points - 2 * center), axis=1), denom,
        out=np.zeros_like(denom), where=denom > 0,
    )
    unit = np.divide(delta, lengths[:, None], out=np.zeros_like(delta),
                     where=lengths[:, None] > 0)
    return base, shifts, unit


def fit_circles(observations):
    points = np.asarray(observations, dtype=float)
    if points.ndim != 2 or points.shape[1] != 2 or len(points) < 3:
        raise ValueError("supply at least three 2-D points")
    if not np.isfinite(points).all():
        raise ValueError("coordinates must be finite")
    # Apply an exact binary unit change before offsets and reductions can overflow.
    # Subtracting an observed reference then retains small differences at large offsets.
    exponent = math.frexp(float(np.max(np.abs(points))))[1]
    points = np.ldexp(points, -exponent)
    anchor = points[0]
    offsets = points - anchor
    mean = offsets.mean(axis=0)
    local = offsets - mean
    scale = np.hypot(local[:, 0], local[:, 1]).max()
    if scale == 0 or np.linalg.matrix_rank(local) < 2:
        return [Fit(method, "degenerate") for method in ("kasa", "geometric")]
    local /= scale

    # Orthogonal least-squares distance to the best unconstrained straight line.
    line_rms = np.linalg.svd(local, compute_uv=False)[-1] / np.sqrt(len(local))
    squared = np.einsum("ij,ij->i", local, local)
    design = np.column_stack((2 * local, np.ones(len(points))))
    abc, _, rank, _ = np.linalg.lstsq(design, squared, rcond=None)
    if rank < 3:
        return [Fit(method, "degenerate") for method in ("kasa", "geometric")]
    initial = abc[:2]
    algebraic_radius = np.sqrt(initial @ initial + abc[2])

    def result(method, center, radius, radial_residual, unit, nfev):
        jac = np.column_stack((unit, -np.ones(len(points))))
        condition = np.linalg.cond(jac)
        rms = np.sqrt(np.mean(radial_residual**2))
        diagnostics = []
        if condition >= 1 / np.sqrt(np.finfo(float).eps):
            diagnostics.append("weak_radius")
        if line_rms <= rms * (1 + 1e-8):
            diagnostics.append("line_competitive")
        x, y = anchor + (mean + scale * center)
        with np.errstate(over="ignore", under="ignore"):
            physical = np.ldexp([x, y, scale * radius, scale * rms, scale * line_rms], exponent)
        if not np.isfinite(physical).all() or physical[2] == 0:
            return Fit(method, "outside_float_range", nfev=nfev)
        x, y, radius_out, rms_out, line_rms_out = map(float, physical)
        return Fit(method, "ok", x, y, radius_out, rms_out,
                   float(condition) if np.isfinite(condition) else None, nfev,
                   line_rms_out, tuple(diagnostics))

    base, shifts, unit = distances(local, initial)
    kasa = result("kasa", initial, algebraic_radius, shifts + (base - algebraic_radius),
                  unit, 0)

    def residual(center):
        _, shifts, _ = distances(local, center)
        return shifts - shifts.mean()

    def jacobian(center):
        _, _, unit = distances(local, center)
        return unit - unit.mean(axis=0)

    # For a fixed center, mean distance is the least-squares optimal radius.
    opt = least_squares(residual, initial, jac=jacobian, method="trf",
                        ftol=1e-12, xtol=1e-12, gtol=1e-12, max_nfev=200)
    if not opt.success:
        return [kasa, Fit("geometric", "iteration_limit", nfev=opt.nfev)]
    base, shifts, unit = distances(local, opt.x)
    radius = base + shifts.mean()
    return [kasa, result("geometric", opt.x, radius, shifts - shifts.mean(), unit, opt.nfev)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_file", help="CSV containing x,y header and numeric coordinates")
    args = parser.parse_args()
    try:
        with open(args.csv_file, newline="") as handle:
            reader = csv.DictReader(handle)
            if not {"x", "y"}.issubset(reader.fieldnames or []):
                raise ValueError("CSV header must contain x,y")
            points = [[float(row["x"]), float(row["y"])] for row in reader]
        fits = fit_circles(points)
    except (OSError, ValueError, TypeError, np.linalg.LinAlgError) as err:
        parser.exit(2, f"input or numerical error: {err}\n")
    print(json.dumps([asdict(f) for f in fits], indent=2, allow_nan=False))
    return 0 if all(f.status == "ok" for f in fits) else 1


if __name__ == "__main__":
    sys.exit(main())
