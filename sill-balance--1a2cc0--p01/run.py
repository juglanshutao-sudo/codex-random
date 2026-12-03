"""Compare matched finite-volume models and export reproducible evidence."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

from water import DEFAULT, LENGTH, SCHEMES, coordinates, evolve, initial, validate

BEDS = [("flat", 0.), ("hill", .8), ("step", .45), ("step", .8), ("step", 1.2)]
AMPLITUDES = (0., .00001, .0001, .001, .01, .05, .2)


def save_rows(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def solution(case, method, frames=1):
    bed, h, q = initial(case)
    return evolve(bed, h, q, case["time"], method, frames)


def fine_delta(case, cells, frames):
    fine = dict(case, cells=cells)
    forced = solution(fine, "reference", frames)
    blank = solution(dict(fine, amplitude=0.), "reference", frames)
    return forced.q - blank.q


def compare(case, delta, frames=1):
    n = case["cells"]
    reference = delta.reshape(n, -1).mean(axis=1)
    signal = float(np.max(np.abs(reference)))
    bed, h0, _ = initial(case)
    rows, profiles = [], []
    for method in SCHEMES[:2]:
        blank = solution(dict(case, amplitude=0.), method, frames)
        forced = solution(case, method, frames)
        floor = float(np.max(np.abs(blank.q)))
        error = float(np.max(np.abs((forced.q - blank.q) - reference)))
        rows.append(dict(**case, method=method, ref_cells=len(delta),
                         signal=signal, background=floor,
                         above_floor=signal > floor + 1e-12,
                         paired_error=error, relative_error=error / signal if signal > 1e-12 else "",
                         blank_peak_q=blank.max_flow, steps=forced.steps,
                         newly_wet_m=np.count_nonzero((h0 <= 1e-6) & (forced.h > 1e-6)) * LENGTH / n,
                         dry_cell_water=np.sum(forced.h[h0 <= 1e-6]) * LENGTH / n,
                         min_h=forced.min_h, mass_drift=forced.mass_drift))
        for (t, h, q), (_, hb, qb) in zip(forced.snapshots, blank.snapshots):
            for i, x in enumerate(coordinates(n)):
                profiles.append(dict(method=method, t=t, x=x, bed=bed[i],
                                     h=h[i], q=q[i], initial_h=h0[i],
                                     blank_h=hb[i], blank_q=qb[i]))
    return rows, profiles


def ritter_average(n, t=.42):
    # Integrate the quadratic fan exactly on each finite-volume cell.
    from water import G
    edges = np.linspace(0., LENGTH, n + 1) - LENGTH / 2
    c = np.sqrt(G)
    left, right = edges[:-1], edges[1:]
    constant = np.maximum(np.minimum(right, -c * t) - left, 0.)
    a, b = np.clip(left, -c*t, 2*c*t), np.clip(right, -c*t, 2*c*t)
    fan = t * ((2*c-a/t)**3 - (2*c-b/t)**3) / (27*G)
    return (constant + fan) / (LENGTH / n)


def benchmark():
    out = []
    for n in (32, 64, 128, 256):
        h0 = (coordinates(n) < LENGTH/2).astype(float)
        bed = np.zeros(n)
        exact = ritter_average(n)
        for method in SCHEMES:
            res = evolve(bed, h0, bed, .42, method)
            out.append(dict(cells=n, method=method, depth_mean_abs=np.mean(abs(res.h-exact)),
                            min_h=res.min_h, mass_drift=res.mass_drift, steps=res.steps))
    return out


def matrix(out):
    rows = []
    for bed, height in BEDS:
        for amp in AMPLITUDES:
            case = dict(DEFAULT, bed=bed, height=height, amplitude=amp)
            delta = fine_delta(case, 512, 1)
            for cells in (32, 64, 128):
                results, _ = compare(dict(case, cells=cells), delta)
                rows.extend(results)
    save_rows(out/"matrix.csv", rows)
    save_rows(out/"ritter.csv", benchmark())
    print(f"{len(rows)} method cases, 12 dry-bed benchmark comparisons in {out}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    case_parser = actions.add_parser("case", help="write snapshots and paired final errors")
    case_parser.add_argument("input", type=Path)
    matrix_parser = actions.add_parser("matrix", help="run the preregistered sweep")
    for p in (case_parser, matrix_parser):
        p.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        args.out.mkdir(parents=True, exist_ok=True)
        if args.action == "matrix":
            matrix(args.out)
            return
        case = json.loads(args.input.read_text())
        validate(case)
        n = case["cells"]
        # Use a nested fine mesh; no interpolation or mismatched final time.
        if n > 1024:
            raise ValueError("case supports at most 1024 cells (4x reference required)")
        fine_cells = 4*n
        delta = fine_delta(case, fine_cells, 8)
        rows, traces = compare(case, delta, frames=8)
        save_rows(args.out/"metrics.csv", rows)
        save_rows(args.out/"profiles.csv", traces)
        for row in rows:
            print(f"{row['method']:12s} S={row['signal']:.6g} B={row['background']:.6g} above_floor={row['above_floor']}")
    except (ValueError, TypeError, OSError, FloatingPointError) as err:
        parser.exit(2, f"sill-balance: {err}\n")


if __name__ == "__main__":
    main()
