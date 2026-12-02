"""Compare arithmetic, circular and selective bearing estimates."""
import argparse
import json
import sys
from pathlib import Path

from bearings import estimate
from study import run
from membership import run as run_membership


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    single = commands.add_parser('estimate', help='analyze a JSON batch, returning angles and errors in degrees')
    single.add_argument('input', help='JSON file with angles, unit (deg/rad), optional target; use - for stdin')
    single.add_argument('--cutoff', type=float, default=.25, help='minimum resultant length for reporting (default 0.25)')
    study = commands.add_parser('study', help='rerun the registered experiment and descriptive grid')
    study.add_argument('--out', type=Path, required=True, help='directory for trials.csv, grid.csv and summary.json')
    membership = commands.add_parser('membership', help='compare fixed and IID opposing memberships across sample sizes')
    membership.add_argument('--out', type=Path, required=True, help='directory for membership_summary.csv and membership_trials.csv.gz')
    args = parser.parse_args()
    try:
        if args.command == 'membership':
            result = run_membership(args.out)
        elif args.command == 'study':
            result = run(args.out)
        else:
            body = sys.stdin.read() if args.input == '-' else Path(args.input).read_text(encoding='utf-8')
            data = json.loads(body)
            if not isinstance(data, dict) or not {'unit', 'angles'} <= data.keys():
                raise ValueError('supply an object containing unit and angles, with optional target')
            unknown = data.keys() - {'unit', 'angles', 'target'}
            if unknown:
                raise ValueError(f'unknown fields: {", ".join(sorted(unknown))}')
            result = estimate(data['angles'], data['unit'], args.cutoff, data.get('target'))
        print(json.dumps(result, indent=2, allow_nan=False))
        return 0 if args.command != 'study' or all(result['gates'].values()) else 1
    except (OSError, ValueError) as exc:
        parser.exit(2, f'compass: {exc}\n')


if __name__ == '__main__':
    sys.exit(main())
