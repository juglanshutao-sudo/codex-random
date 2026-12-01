"""CLI for Fieller sets, delta intervals, and the paired simulation."""
import argparse
import json
import math
from pathlib import Path
from statistics import NormalDist

import numpy as np

from ratio import DISCONNECTED, delta, fieller
from study import run


def endpoint(x):
    return str(x) if np.isfinite(x) else None


def critical_value(confidence):
    """Invert P(-z <= Z <= z) without rounding tiny central masses away."""
    if not 0 < confidence < 1:
        raise ValueError("confidence must be strictly between zero and one")
    if confidence <= .125:
        # erf(z/sqrt(2)) vanishes at zero with slope sqrt(2/pi).
        slope_inverse = math.sqrt(math.pi/2)
        if confidence <= 1e-8:
            # The relative cubic correction is below binary64 roundoff.
            return np.longdouble(confidence)*slope_inverse
        z = confidence*slope_inverse
        for _ in range(3):
            residual = math.erf(z/math.sqrt(2)) - confidence
            z -= residual*slope_inverse*math.exp(z*z/2)
        return z
    return -NormalDist().inv_cdf((1-confidence)/2)


def describe(x, y, sx, sy, corr, confidence):
    z = critical_value(confidence)
    args = dict(sx=sx, sy=sy, corr=corr, z=z)
    result = fieller(x, y, **args)
    lo, hi = endpoint(result.lower), endpoint(result.upper)
    components = [[None, lo], [hi, None]] if result.kind == DISCONNECTED else [[lo, hi]]
    a, b = delta(x, y, **args)
    if result.lower == result.upper or a == b:
        raise ValueError("confidence produces indistinguishable endpoints at the available numerical precision")
    return {'confidence': confidence, 'topology': result.names.item(),
            'fieller': components, 'delta': None if np.isnan(a) else [endpoint(a), endpoint(b)]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True, dest='command')
    case = commands.add_parser('case', help='analyze one pair of Gaussian mean estimates')
    case.add_argument('--x', required=True, type=float, help='denominator mean estimate')
    case.add_argument('--y', required=True, type=float, help='numerator mean estimate')
    case.add_argument('--sx', default=1, type=float, help='SE of denominator estimate')
    case.add_argument('--sy', default=1, type=float, help='SE of numerator estimate')
    case.add_argument('--corr', default=0, type=float, help='correlation of the estimates')
    case.add_argument('--confidence', default=.95, type=float)
    study = commands.add_parser('run', help='reproduce the frozen simulation')
    study.add_argument('--out', type=Path, required=True, help='output directory')
    args = parser.parse_args()
    try:
        if args.command == 'case':
            result = describe(args.x, args.y, args.sx, args.sy, args.corr, args.confidence)
            print(json.dumps(result, indent=2))
        else:
            rows = run(args.out)
            print(f"Wrote {len(rows)} cells × {rows[0]['trials']} trials to {args.out}")
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
