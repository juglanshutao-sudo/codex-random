"""Finite-deadline optimum when a fresh cutoff is allowed for each attempt."""
import argparse
import csv
import sys
from fractions import Fraction
from pathlib import Path

from restart import exact_text, fixed_score, ledger, load_pmf, nonnegative


def optimal_schedule(dist, deadline, cost):
    """Return optimal success probability and a witnessing failure-path schedule."""
    # miss[d] is the least attainable survival probability with d ticks remaining.
    miss = [Fraction(1)]
    first = [0]
    at_atoms = [(k, dist.survival(k)) for k in dist.times]
    for d in range(1, deadline + 1):
        best, cut = dist.survival(d), d
        if best:
            for k, survival in at_atoms:
                if k + cost >= d:
                    break
                candidate = survival * miss[d - k - cost]
                if candidate < best:
                    best, cut = candidate, k
        miss.append(best)
        first.append(cut)

    caps = []
    left = deadline
    while left > 0:
        cut = first[left]
        caps.append(cut)
        left -= cut + cost
    return 1 - miss[deadline], caps


def comparison(dist, deadline, cost):
    fixed = max((fixed_score(dist, deadline, cost, k) for k in range(1, deadline + 1)),
                default=Fraction(0))
    variable, caps = optimal_schedule(dist, deadline, cost)
    return fixed, variable, caps


def show(path, deadline, cost):
    dist = load_pmf(path)
    fixed, variable, caps = comparison(dist, deadline, cost)
    print(f'{path.stem}   deadline={deadline}   restart cost={cost}')
    print('best fixed:', exact_text(fixed))
    print('best varying:', exact_text(variable))
    print('absolute gain:', exact_text(variable - fixed))
    print('optimal caps if still running:', ' '.join(map(str, caps)) or '(empty)')
    print('try  start  work  cost_if_failed  P(first_hit)  P(still_out)')
    for i, start, _, work, charge, hit, miss in ledger(dist, deadline, cost, caps):
        print(i, start, work, charge, exact_text(hit), exact_text(miss), sep='  ')


def study():
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['distribution', 'deadline', 'cost', 'fixed_best', 'varying_best',
                     'absolute_gain', 'one_optimal_schedule'])
    examples = Path(__file__).resolve().parent / 'examples'
    for name in ('bimodal', 'constant', 'geometric', 'mixed', 'mixed_cost'):
        dist = load_pmf(examples / (name + '.csv'))
        for d in range(1, 21):
            for c in range(11):
                fixed, variable, caps = comparison(dist, d, c)
                writer.writerow([name, d, c, exact_text(fixed), exact_text(variable),
                                 exact_text(variable - fixed), '|'.join(map(str, caps))])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    case = commands.add_parser('case', help='compare fixed and varying cutoffs; show a witness')
    case.add_argument('pmf', type=Path)
    case.add_argument('--deadline', required=True, type=nonnegative)
    case.add_argument('--cost', required=True, type=nonnegative)
    commands.add_parser('study', help='print the five-distribution follow-up grid as CSV')
    args = parser.parse_args()
    try:
        if args.command == 'study':
            study()
        else:
            show(args.pmf, args.deadline, args.cost)
    except (OSError, ValueError, csv.Error) as err:
        parser.exit(2, f'error: {err}\n')


if __name__ == '__main__':
    main()
