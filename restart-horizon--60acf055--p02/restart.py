"""Exact hard-deadline restart comparisons, Python 3.10+ standard library."""
import argparse
import csv
import itertools
import sys
from bisect import bisect_right
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from pathlib import Path


@dataclass(frozen=True)
class Distribution:
    times: tuple
    cumulative: tuple

    def survival(self, ticks):
        """Probability that a fresh attempt has not finished after ticks."""
        i = bisect_right(self.times, ticks)
        return 1 - self.cumulative[i - 1] if i else Fraction(1)


def load_pmf(path):
    with Path(path).open(encoding='utf-8-sig', newline='') as f:
        reader = csv.reader(f, strict=True)
        if next(reader, None) != ['time', 'probability']:
            raise ValueError('expected CSV header time,probability')
        masses = {}
        for row in reader:
            try:
                time_text, probability_text = row
                time = int(time_text)
                probability = Fraction(probability_text)
                if time <= 0 or probability <= 0 or time in masses:
                    raise ValueError
                masses[time] = probability
            except (ValueError, ZeroDivisionError) as err:
                raise ValueError(f'invalid or duplicate time/probability at line {reader.line_num}') from err
    if sum(masses.values()) != 1:
        raise ValueError('probability masses must sum exactly to one')
    times = tuple(sorted(masses))
    return Distribution(times, tuple(itertools.accumulate(masses[t] for t in times)))


def luby(i):
    """One-based i; s(2^k-1)=2^(k-1), other indices fold to a prefix."""
    while True:
        power = 1 << (i.bit_length() - 1)
        if i == 2 * power - 1:
            return power
        i = i - power + 1


def ledger(dist, deadline, cost, caps):
    """Schedule conditional on reaching the attempt. Probability columns are unconditional."""
    remaining = deadline
    alive = Fraction(1)
    for i, cap in enumerate(caps, 1):
        if remaining <= 0 or not alive:
            break
        work = min(cap, remaining)
        next_alive = alive * dist.survival(work)
        charge = min(cost, remaining - work) if next_alive else 0
        yield (i, deadline - remaining, cap, work, charge, alive - next_alive, next_alive)
        remaining -= work + charge
        alive = next_alive


def schedule_score(dist, deadline, cost, caps):
    return sum((r[5] for r in ledger(dist, deadline, cost, caps)), Fraction(0))


def fixed_score(dist, deadline, cost, cut):
    # Charge the full work+cost cycles, then allow work during the residual window.
    cycles, tail = divmod(deadline, cut + cost)
    return 1 - dist.survival(cut) ** cycles * dist.survival(min(tail, cut))


def luby_caps(scale):
    return (scale * luby(i) for i in itertools.count(1))


def compare(dist, deadline, cost, cut, scale):
    scores = {
        'never': 1 - dist.survival(deadline),
        'fixed': fixed_score(dist, deadline, cost, cut),
        'luby': schedule_score(dist, deadline, cost, luby_caps(scale)),
    }
    fixed = [(k, fixed_score(dist, deadline, cost, k)) for k in range(1, deadline + 1)]
    best = max((p for _, p in fixed), default=Fraction(0))
    cuts = [k for k, p in fixed if p == best]
    return scores, best, cuts


def winners(scores):
    best = max(scores.values())
    return [name for name, p in scores.items() if p == best]


def relation(a, b):
    return 'win' if a > b else ('loss' if a < b else 'tie')


FIELDS = ['distribution', 'deadline', 'cost', 'cut', 'scale', 'never', 'fixed', 'luby',
          'winners', 'luby_vs_never', 'fixed_oracle', 'best_cuts']


def grid(path, deadlines, costs, cut, scale):
    dist = load_pmf(path)
    for deadline in deadlines:
        for cost in costs:
            scores, best, cuts = compare(dist, deadline, cost, cut, scale)
            yield dict(distribution=Path(path).stem, deadline=deadline, cost=cost, cut=cut, scale=scale,
                       **scores, winners='|'.join(winners(scores)),
                       luby_vs_never=relation(scores['luby'], scores['never']),
                       fixed_oracle=best, best_cuts='|'.join(map(str, cuts)))


def exact_text(probability):
    """Decimal(int) is exact and avoids the interpreter's int-to-string digit limit."""
    numerator = str(Decimal(probability.numerator))
    if probability.denominator == 1:
        return numerator
    return numerator + '/' + str(Decimal(probability.denominator))


def csv_output(rows):
    writer = csv.DictWriter(sys.stdout, FIELDS, lineterminator='\n')
    writer.writeheader()
    for row in rows:
        writer.writerow({k: exact_text(v) if isinstance(v, Fraction) else v for k, v in row.items()})


def show_case(path, deadline, cost, cut, scale):
    dist = load_pmf(path)
    scores, best, cuts = compare(dist, deadline, cost, cut, scale)
    print(f'{Path(path).stem}   deadline={deadline}   restart cost={cost}   fixed cut={cut}   Luby scale={scale}')
    print(f'{"policy":<17} {"P(finish)":>14} {"percent":>12}')
    for name, score in scores.items():
        print(f'{name:<17} {exact_text(score):>14} {float(score):>11.3%}')
    print('preset winner(s):', ', '.join(winners(scores)))
    print(f'fixed-family oracle: {exact_text(best)}   tied cuts in 1..D: {",".join(map(str, cuts)) or "empty"}')
    for name, caps in [('never', [deadline]), ('fixed', itertools.repeat(cut)), ('luby', luby_caps(scale))]:
        print(f'\n{name}    try   start     cap    work   cost*        P(first hit)        P(still out)')
        for i, start, cap, work, charge, hit, miss in ledger(dist, deadline, cost, caps):
            print(f'       {i:4} {start:7} {cap:7} {work:7} {charge:7} {exact_text(hit):>19} {exact_text(miss):>19}')
    print('\n* Wall ticks charged if this attempt fails, clipped at deadline. Work is the available window.')


def nonnegative(s):
    t = int(s)
    if t < 0:
        raise argparse.ArgumentTypeError('expected a non-negative integer')
    return t


def positive(s):
    t = nonnegative(s)
    if t == 0:
        raise argparse.ArgumentTypeError('expected a positive integer')
    return t


def inclusive(s):
    try:
        parts = s.split(':')
        if len(parts) not in (1, 2):
            raise ValueError
        lo, hi = nonnegative(parts[0]), nonnegative(parts[-1])
        if hi < lo:
            raise ValueError
        return range(lo, hi + 1)
    except (ValueError, argparse.ArgumentTypeError) as err:
        raise argparse.ArgumentTypeError('expected N or ascending A:B (inclusive)') from err


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='command', required=True)
    case = sub.add_parser('case', help='compare strategies and print per-attempt ledger')
    sweep = sub.add_parser('scan', help='write exact probabilities and crossover grid to stdout (CSV)')
    case.add_argument('--deadline', type=nonnegative, required=True)
    case.add_argument('--cost', type=nonnegative, required=True)
    sweep.add_argument('--deadlines', type=inclusive, required=True, metavar='A:B')
    sweep.add_argument('--costs', type=inclusive, required=True, metavar='A:B')
    for cmd in (case, sweep):
        cmd.add_argument('pmf', type=Path)
        cmd.add_argument('--cut', type=positive, default=4)
        cmd.add_argument('--scale', type=positive, default=2)
    args = p.parse_args()
    try:
        if args.command == 'case':
            show_case(args.pmf, args.deadline, args.cost, args.cut, args.scale)
        else:
            csv_output(grid(args.pmf, args.deadlines, args.costs, args.cut, args.scale))
    except (OSError, ValueError, csv.Error) as err:
        p.exit(2, f'error: {err}\n')


if __name__ == '__main__':
    main()
