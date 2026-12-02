"""Model a normalized star on a pixel grid and measure its aperture response."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np


PHASES = [(0.0, 0.0), (0.2, 0.35), (0.49, 0.43)]
CALIBRATORS = [(0.08, 0.41), (0.31, 0.19), (0.46, 0.06)]
BETAS = (1.8, 2.5, 4.765)
WIDTHS = (1.5, 3.0, 5.0)


def alpha2(width, beta):
    return width**2 / (4 * math.expm1(math.log(2)/beta))


def enclosed(radius, width, beta):
    if beta is None:  # Gaussian with the same full width at half maximum.
        return -math.expm1(-4*math.log(2)*(radius/width)**2)
    return -math.expm1((1-beta)*math.log1p(radius**2/alpha2(width, beta)))


def throughput(radii, width, beta):
    r, s, t = radii
    return (enclosed(r, width, beta)
            - r**2/(t**2-s**2)*(enclosed(t, width, beta)-enclosed(s, width, beta)))


def circle_weights(x, y, radius):
    """Exact circle-square intersection, using the oriented quadrant integral."""
    def primitive(x_edge, y_edge):
        u = np.minimum(abs(x_edge), radius)
        v = np.minimum(abs(y_edge), radius)
        h = np.minimum(u, np.sqrt(np.maximum(0, radius**2-v*v)))
        def arc(z):
            return (z*np.sqrt(np.maximum(0, radius**2-z*z))
                    + radius**2*np.arcsin(z/radius))/2
        return np.sign(x_edge)*np.sign(y_edge)*(v*h + arc(u)-arc(h))
    area = (primitive(x+.5, y+.5) - primitive(x-.5, y+.5)
            - primitive(x+.5, y-.5) + primitive(x-.5, y-.5))
    return np.clip(area, 0, 1)


def detector(width, beta, phase, radii, order=6):
    """Pixels contain integrated charge. The image is never renormalized to its stamp."""
    span = math.ceil(radii[2])+2
    centers = np.arange(-span, span+1)
    x, y = np.meshgrid(centers-phase[0], centers-phase[1])
    scale_sq = alpha2(width, beta)
    points, weights = np.polynomial.legendre.leggauss(order)
    star = np.zeros_like(x, dtype=float)
    for i, wi in zip(points/2, weights/2):
        for j, wj in zip(points/2, weights/2):
            star += wi*wj*(1+((x+i)**2+(y+j)**2)/scale_sq)**(-beta)
    star *= (beta-1)/(math.pi*scale_sq)
    aperture, inner, outer = (circle_weights(x, y, radius) for radius in radii)
    annulus = outer - inner
    weight = aperture - aperture.sum()/annulus.sum()*annulus
    return star, weight


def response(width, beta, phase, radii, order=None):
    def integrate(n):
        star, weight = detector(width, beta, phase, radii, n)
        return float(np.sum(weight*star))
    if order is not None:
        return integrate(order)
    # A minimum order tied to the source width prevents two coarse quadratures
    # from both missing the peak of a narrow star centered between their nodes.
    if width < .05:
        raise ValueError('adaptive pixel integration supports FWHM >= 0.05 pixel')
    n = max(6, math.ceil(2/width))
    previous = integrate(n)
    while n < 192:
        n = min(2*n, 192)
        current = integrate(n)
        if abs(current-previous) <= 1e-10+1e-8*abs(current):
            return current
        previous = current
    raise ValueError('pixel response did not converge through order 192')


def evaluate(width, beta, phase, geometry, model_width, model_beta, order=None):
    radii = tuple(width*r for r in geometry)
    actual = response(width, beta, phase, radii, order)
    net = throughput(radii, width, beta)
    ap = enclosed(radii[0], width, beta)
    assumed = throughput(radii, model_width, model_beta)
    calibration = np.mean([response(width, beta, q, radii, order) for q in CALIBRATORS])
    def bias(fraction):
        return None if abs(fraction) <= 1e-12 else float(100*(actual/fraction-1))
    return dict(fwhm_px=width, beta=beta, x_phase=phase[0], y_phase=phase[1],
                aperture_fwhm=geometry[0], inner_fwhm=geometry[1], outer_fwhm=geometry[2],
                assumed_fwhm_px=model_width, assumed_beta=model_beta,
                aperture_fraction=ap, annulus_loss=ap-net, continuum_response=net,
                pixel_response=actual, calibration_response=float(calibration),
                raw_bias_pct=bias(1), gaussian_bias_pct=bias(throughput(radii, width, None)),
                aperture_only_bias_pct=bias(ap), moffat_bias_pct=bias(net),
                assumed_bias_pct=bias(assumed), calibrated_bias_pct=bias(calibration))


def write_table(path, rows):
    with path.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def sweep(out):
    out.mkdir(parents=True, exist_ok=True)
    rows = [evaluate(w, b, phase, (1., s, t), w, b, order=6)
            for w in WIDTHS for b in BETAS for s, t in [(1.5, 2.5), (3., 4.)]
            for phase in PHASES]
    write_table(out/'grid.csv', rows)
    mismatch = [evaluate(3., 2.5, PHASES[1], (1., 1.5, 2.5), 3.*factor, beta, order=6)
                for factor in (.9, 1., 1.1) for beta in (1.8, 2.5, 4.765)]
    write_table(out/'mismatch.csv', mismatch)
    checks = []
    for w in WIDTHS:
        radii = (w, 1.5*w, 2.5*w)
        star, weights = detector(w, 2.5, PHASES[1], radii)
        ref = response(w, 2.5, PHASES[1], radii, order=10)
        checks.append(dict(fwhm_px=w, flat_residual=float(np.sum(weights*73.0)),
                           quadrature_delta=abs(float(np.sum(star*weights))-ref)))
    assert max(abs(c['flat_residual']) for c in checks) < 1e-9
    assert max(c['quadrature_delta'] for c in checks) < 1e-6
    (out/'checks.json').write_text(json.dumps(checks, indent=2)+'\n')
    print(f'{len(rows)} grid rows, {len(mismatch)} mismatch rows, {len(checks)} controls')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    grid = commands.add_parser('grid', help='Reproduce the frozen experiment')
    grid.add_argument('--out', type=Path, default=Path('results'))
    case = commands.add_parser('case', help='Evaluate an individual synthetic star')
    case.add_argument('--fwhm', type=float, default=3.)
    case.add_argument('--beta', type=float, default=2.5)
    case.add_argument('--phase', type=float, nargs=2, default=PHASES[1], metavar=('X','Y'))
    case.add_argument('--radii', type=float, nargs=3, default=[1.,1.5,2.5],
                      metavar=('AP','INNER','OUTER'), help='Multiples of true FWHM')
    case.add_argument('--assume-fwhm', type=float)
    case.add_argument('--assume-beta', type=float)
    args = parser.parse_args()
    if args.command == 'grid':
        sweep(args.out)
        return
    aw = args.fwhm if args.assume_fwhm is None else args.assume_fwhm
    ab = args.beta if args.assume_beta is None else args.assume_beta
    params = [args.fwhm, args.beta, aw, ab, *args.phase, *args.radii]
    if not all(math.isfinite(v) for v in params):
        parser.error('all inputs must be finite')
    if min(args.fwhm, aw) <= 0 or min(args.beta, ab) <= 1:
        parser.error('width must be positive and beta must exceed 1')
    if not 0 < args.radii[0] <= args.radii[1] < args.radii[2]:
        parser.error('radii must satisfy 0 < AP <= INNER < OUTER')
    if any(abs(v) > .5 for v in args.phase):
        parser.error('pixel phases must lie in [-0.5, 0.5]')
    if args.fwhm*args.radii[-1] > 200:
        parser.error('outer radius exceeds the supported 200 pixel stamp radius')
    try:
        with np.errstate(over='raise', invalid='raise', divide='raise'):
            result = evaluate(args.fwhm, args.beta, args.phase, args.radii, aw, ab)
        result['integration'] = 'adaptive flux convergence'
        result['signal_resolved'] = abs(result['pixel_response']) > 1e-10
        print(json.dumps(result, indent=2, allow_nan=False))
    except (ValueError, ArithmeticError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
