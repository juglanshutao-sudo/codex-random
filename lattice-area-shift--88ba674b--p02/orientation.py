"""Analytical orientation response of a randomly translated square sampling grid."""
import argparse
import csv
import math
import sys
from area import Case


def rectangle_variance(case):
    """Integrate the two-point inclusion probability over one lattice phase."""
    if case.shape != "rect":
        raise ValueError("expected a rectangle")
    c, s = case.cs
    m, w, h = case.m, case.width, case.height
    # Only lattice differences shorter than the rectangle's axis-aligned extents contribute.
    nx = math.ceil(m * (w*abs(c) + h*abs(s)))
    ny = math.ceil(m * (w*abs(s) + h*abs(c)))

    def terms():
        for i in range(-nx, nx + 1):
            for j in range(-ny, ny + 1):
                u = (c*i + s*j) / m
                v = (c*j - s*i) / m
                yield max(0., w-abs(u)) * max(0., h-abs(v))

    return max(0., math.fsum(terms()) / m**2 - case.area**2)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--grid', required=True, type=int)
    cli.add_argument('--rect', required=True, nargs=2, type=float, metavar=('WIDTH', 'HEIGHT'))
    cli.add_argument('--angles', nargs='+', type=float, default=list(range(91)))
    args = cli.parse_args()
    try:
        rows = []
        for angle in args.angles:
            case = Case(args.grid, 'rect', *args.rect, angle)
            var = rectangle_variance(case)
            iid = case.area * (1-case.area)/case.m**2
            rows.append([case.m, case.width, case.height, angle, var, iid, var/iid if iid else ''])
        writer = csv.writer(sys.stdout, lineterminator='\n')
        writer.writerow(['grid','width','height','angle_deg','shift_variance','iid_variance','ratio'])
        writer.writerows(rows)
    except ValueError as exc:
        cli.exit(2, f'error: {exc}\n')


if __name__ == '__main__':
    main()
