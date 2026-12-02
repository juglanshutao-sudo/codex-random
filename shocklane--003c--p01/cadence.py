"""Sensitivity of stationary-shock error to observation cadence and alignment."""
import argparse
from pathlib import Path

from solver import exact_shock, l1_error, step
from study import FINAL_TIME, GRIDS, write_csv


def trajectory(n, shift, cadence):
    dx = 2 / n
    position = shift * dx
    initial = exact_shock(n, .25, .75, 0, origin=position)
    values = initial
    macros = round(FINAL_TIME / (.5 * dx))
    cuts = 0
    for index in range(macros):
        split = (cadence == 'first' and index == 0) or (
            isinstance(cadence, int) and index % cadence == 0)
        fractions = (.001, .999) if split else (1.,)
        cuts += int(split)
        for fraction in fractions:
            values, _, _ = step(values, .25, .75, .5 * fraction, 'classical_lf')
    return l1_error(values, initial, dx), cuts


def sweep(path):
    rows = []
    for n in GRIDS:
        for shift in (0, .25, .5, .75):
            baseline, _ = trajectory(n, shift, 'none')
            for cadence in ('first', 8, 4, 2, 1):
                error, cuts = trajectory(n, shift, cadence)
                rows.append(dict(n=n, origin_cell_fraction=shift, cadence=cadence, cuts=cuts,
                                 unsplit_l1=baseline, split_l1=error, ratio=error/baseline))
    write_csv(path, rows)
    print(f'{len(rows)} comparisons; {min(r["ratio"] for r in rows):.6f} to '
          f'{max(r["ratio"] for r in rows):.6f}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    sweep(parser.parse_args().out)
