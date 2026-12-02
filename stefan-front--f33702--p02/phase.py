#!/usr/bin/env python3
"""Probe the strongest registered example over one coarse-cell front crossing."""
import argparse
from pathlib import Path
from bench import csv_rows, TOL
from model import Similarity, simulate


def sample_crossing():
    # Exploratory V3: anchor the interval to the V1 witness, then fix it for all three grids.
    ste = 3.
    sharp = Similarity.solve(ste, 0.)
    rows = []
    for n in (32, 64, 128):
        for sample in range(65):
            coordinate = 5. + sample/64
            x = coordinate/32
            t = (x/(2*sharp.b))**2
            # A separate trajectory for each endpoint avoids changing its time integration
            # through insertion of preceding output times.
            wide = simulate(ste, .025, n, 1., .25, [t])[0][0]
            narrow = simulate(ste, .0125, n, 1., .25, [t])[0][0]
            error_w = wide["half_total_error"]
            error_n = narrow["half_total_error"]
            diff = abs(error_n)-abs(error_w)
            rows.append(dict(cells=n, coarse_cell_coordinate=coordinate, sample=sample, time=t,
                             sharp_front=x, wide_half=wide["half"], narrow_half=narrow["half"],
                             wide_signed_error=error_w, narrow_signed_error=error_n,
                             abs_error_change=diff, verdict="worse" if diff > TOL
                             else "better" if diff < -TOL else "tie"))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="destination CSV file")
    args = parser.parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    rows = sample_crossing()
    csv_rows(args.out, rows)
    for n in (32, 64, 128):
        subset = [r for r in rows if r["cells"] == n]
        worse = sum(r["verdict"] == "worse" for r in subset)
        print(f"{n} cells: {worse} / {len(subset)} positions worsen")


if __name__ == "__main__":
    main()
