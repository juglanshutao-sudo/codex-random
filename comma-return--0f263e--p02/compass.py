"""Command-line interface to the comma-return experiment."""
import argparse
import json
import sys
from pathlib import Path

from experiment import study
from tuning import parse_score, solve


def main():
    parser = argparse.ArgumentParser(description='Compare closed-loop five-limit tunings (cents).')
    actions = parser.add_subparsers(dest='action', required=True)
    single = actions.add_parser('solve', help='find pitches and lower bound for one score')
    single.add_argument('score', type=Path, help='JSON list of triads, e.g. ["C","Am","C"]')
    single.add_argument('--budget', type=float, default=8., help='absolute root deviation in cents')
    single.add_argument('--mode', choices=('adaptive', 'fixed'), default='adaptive')
    full = actions.add_parser('study', help='reproduce all nine paired loops at seven budgets')
    full.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.action == 'study':
            report = study(args.out)
            print(f"{report['passing_loops']} / 9 loops meet 20%; hypothesis met = {report['hypothesis_met']}")
        else:
            score = parse_score(json.loads(args.score.read_text(encoding='utf-8')))
            print(json.dumps(solve(score, args.budget, args.mode), indent=2, allow_nan=False))
    except (OSError, ValueError) as exc:
        parser.exit(2, f'error: {exc}\n')


if __name__ == '__main__':
    main()
