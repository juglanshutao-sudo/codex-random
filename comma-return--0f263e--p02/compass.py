"""Command-line interface to the comma-return experiment."""
import argparse
import json
import sys
from pathlib import Path

from experiment import study
from listening import render_pair
from origins import scan_origins
from tuning import parse_score, solve


def main():
    parser = argparse.ArgumentParser(description='Compare closed-loop five-limit tunings (cents).')
    actions = parser.add_subparsers(dest='action', required=True)
    single = actions.add_parser('solve', help='find pitches and lower bound for one score')
    single.add_argument('score', type=Path, help='JSON list of triads, e.g. ["C","Am","C"]')
    single.add_argument('--budget', type=float, default=8., help='absolute root deviation in cents')
    single.add_argument('--mode', choices=('adaptive', 'fixed'), default='adaptive')
    single.add_argument('--anchor-event', type=int, default=1, help='1-based event whose root is fixed at 0 cents')
    render = actions.add_parser('render', help='write matched fixed and adaptive WAVs and note-event CSVs')
    render.add_argument('score', type=Path)
    render.add_argument('--budget', type=float, default=8.)
    render.add_argument('--anchor-event', type=int, default=1)
    render.add_argument('--out', type=Path, required=True)
    origins = actions.add_parser('origins', help='post-hoc scan over each distinct cut of the nine loops')
    origins.add_argument('--out', type=Path, required=True)
    full = actions.add_parser('study', help='reproduce all nine paired loops at seven budgets')
    full.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.action == 'study':
            report = study(args.out)
            print(f"{report['passing_loops']} / 9 loops meet 20%; hypothesis met = {report['hypothesis_met']}")
        elif args.action == 'origins':
            report = scan_origins(args.out)
            print(f"{report['cuts']} cuts; largest unchanged-anchor difference: "
                  f"{report['max_same_anchor_error_cents']:.9g} cents")
        elif args.action == 'render':
            score = parse_score(json.loads(args.score.read_text(encoding='utf-8')))
            record = render_pair(score, args.budget, args.anchor_event-1, args.out)
            print(f"{record['frames']/record['sample_rate']:.2f} seconds per file; "
                  f"matched WAVs and event ledgers in {args.out}")
        else:
            score = parse_score(json.loads(args.score.read_text(encoding='utf-8')))
            result = solve(score, args.budget, args.mode, args.anchor_event-1)
            result['anchor_event'] = args.anchor_event
            print(json.dumps(result, indent=2, allow_nan=False))
    except (OSError, ValueError) as exc:
        parser.exit(2, f'error: {exc}\n')


if __name__ == '__main__':
    main()
