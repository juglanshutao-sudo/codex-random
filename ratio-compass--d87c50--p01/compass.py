"""CLI for Fieller sets, delta intervals, and the paired simulation."""
import argparse
import json
from pathlib import Path
from statistics import NormalDist

import numpy as np

from ratio import DISCONNECTED, delta, fieller
from study import run


def endpoint(x):
    return str(x) if np.isfinite(x) else None


def describe(x, y, sx, sy, corr, confidence):
    if not 0 < confidence < 1:
        raise ValueError("confidence must be strictly between zero and one")
    # Evaluate the lower tail; adding to 1 can prematurely round up to one.
    z = -NormalDist().inv_cdf((1-confidence)/2)
    args = dict(sx=sx, sy=sy, corr=corr, z=z)
    result = fieller(x, y, **args)
    lo, hi = endpoint(result.lower), endpoint(result.upper)
    components = [[None, lo], [hi, None]] if result.kind == DISCONNECTED else [[lo, hi]]
    a, b = delta(x, y, **args)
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
