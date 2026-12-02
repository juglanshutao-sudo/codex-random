"""Supplementary ellipse-tangency checks with an exact rational oracle."""
import argparse
import csv
from fractions import Fraction
import math
from pathlib import Path

from ratio import fieller


def neighbors(x):
    return (math.nextafter(x, -math.inf), x, math.nextafter(x, math.inf))


def make_panel():
    cs = [0., -.8, .8, math.nextafter(1., 0.), math.nextafter(-1., 0.)]
    xs = sorted(set([-.875, -.5, 0., .5, .875, *neighbors(-1.), *neighbors(1.)]))
    cases = set()
    for corr in cs:
        for x in xs:
            offset = math.sqrt(max(0., (1-corr)*(1+corr)*(1-x)*(1+x)))
            for middle in (corr*x-offset, corr*x+offset):
                for y in neighbors(middle):
                    cases.add((1., corr, x, y))
    for x in (-3., 3.):
        for middle in (-4., 4.):
            for y in neighbors(middle):
                cases.add((5., 0., x, y))
    scales = [(1., 1.), (2.**-20, 2.**20), (2.**20, 2.**-20)]
    physical = set()
    for z, corr, x, y in cases:
        for sx, sy in scales:
            px, py = x*sx, y*sy
            # Near zero binary64 rescaling may underflow; count represented inputs.
            physical.add((z, corr, px, py, sx, sy))
    return sorted(physical)


def exact_geometry(z, corr, x, y, sx, sy):
    """Ellipse/origin and vertical-axis intersections using physical units."""
    z, corr, x, y, sx, sy = map(Fraction, (z, corr, x, y, sx, sy))
    vx, vy, cov = sx*sx, sy*sy, corr*sx*sy
    determinant = vx*vy-cov*cov
    inside = vy*x*x-2*cov*x*y+vx*y*y <= z*z*determinant
    if inside:
        kind = 'all'
    elif x*x > z*z*vx:
        kind = 'bounded'
    elif x*x < z*z*vx:
        kind = 'disconnected'
    else:
        kind = 'right_ray' if x*y-z*z*cov > 0 else 'left_ray'
    checks = []
    for p in (-10, -1, 0, 1, 10):
        slope = p*sy/sx
        # Score in observed numerator units; captures boundary equality exactly.
        residual = (y-slope*x)**2 - z*z*(vy-2*slope*cov+slope*slope*vx)
        checks.append((float(slope), (residual > 0)-(residual < 0)))
    return kind, checks


def audit(out):
    out.mkdir(parents=True, exist_ok=True)
    totals = dict(cases=0, topology_mismatches=0, strict_probes=0,
                  strict_mismatches=0, boundary_probes=0, boundary_mismatches=0)
    with (out/'panel.csv').open('w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['z','corr','x','y','sx','sy','expected','actual','strict_misses','boundary_misses'])
        for inputs in make_panel():
            z, corr, x, y, sx, sy = inputs
            expected, checks = exact_geometry(*inputs)
            fitted = fieller(x, y, sx=sx, sy=sy, corr=corr, z=z)
            actual = fitted.names.item()
            totals['cases'] += 1
            totals['topology_mismatches'] += actual != expected
            misses = {'strict':[], 'boundary':[]}
            for slope, sign in checks:
                group = 'boundary' if sign == 0 else 'strict'
                totals[group+'_probes'] += 1
                if bool(fitted.contains(slope)) != (sign <= 0):
                    misses[group].append(str(slope))
                    totals[group+'_mismatches'] += 1
            writer.writerow([*inputs, expected, actual, ' '.join(misses['strict']), ' '.join(misses['boundary'])])
    return totals


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    totals = audit(parser.parse_args().out)
    for key, value in totals.items():
        print(key, value)
    if any(totals[key] for key in ('topology_mismatches', 'strict_mismatches', 'boundary_mismatches')):
        raise SystemExit(1)
