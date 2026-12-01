"""Three-candidate majority tournaments under IC and IAC. Python standard library."""
import argparse
import json
from collections import Counter
from fractions import Fraction
from itertools import combinations, pairwise
from math import comb, factorial, prod

RANKINGS = ('ABC', 'ACB', 'BAC', 'BCA', 'CAB', 'CBA')
CATEGORIES = ('cycle', 'strict_winner', 'unresolved_tie')


def counts_from_bars(n, bars):
    """Return one weak composition via the five separator positions among n+5."""
    return tuple(right - left - 1 for left, right in pairwise((-1, *bars, n + 5)))


def profiles(n):
    for bars in combinations(range(n + 5), 5):
        yield counts_from_bars(n, bars)


def classify(counts):
    """Return event, strict winner (if any), and signed margins AB, BC, CA."""
    a, b, c, d, e, f = counts
    n = sum(counts)
    ab = 2 * (a + b + e) - n
    bc = 2 * (a + c + d) - n
    ca = 2 * (d + e + f) - n
    edges = ab, bc, ca
    if min(edges) > 0 or max(edges) < 0:
        return 'cycle', None, edges
    if ab > 0 and ca < 0:
        return 'strict_winner', 'A', edges
    if bc > 0 and ab < 0:
        return 'strict_winner', 'B', edges
    if ca > 0 and bc < 0:
        return 'strict_winner', 'C', edges
    return 'unresolved_tie', None, edges


def describe(counts):
    if len(counts) != 6 or any(type(v) is not int or v < 0 for v in counts) or not sum(counts):
        raise ValueError('Supply six nonnegative integer counts totalling at least one ballot.')
    event, winner, edges = classify(counts)
    first = dict(zip('ABC', (counts[0]+counts[1], counts[2]+counts[3], counts[4]+counts[5])))
    return {'ballots': dict(zip(RANKINGS, counts)), 'margins': dict(zip(('AB', 'BC', 'CA'), edges)),
            'event': event, 'strict_winner': winner, 'first_places': first,
            'plurality_leaders': [x for x in 'ABC' if first[x] == max(first.values())]}


def census(n):
    if type(n) is not int or n < 1:
        raise ValueError('The number of voters must be a positive integer.')
    facts = [factorial(i) for i in range(n+1)]
    masses = {culture: Counter() for culture in ('IC', 'IAC')}
    witness = None
    for counts in profiles(n):
        category, winner, edges = classify(counts)
        events = [category]
        if category == 'cycle':
            events.append('forward_cycle' if edges[0] > 0 else 'reverse_cycle')
            if witness is None:
                witness = describe(counts)
        if winner:
            first = (counts[0]+counts[1], counts[2]+counts[3], counts[4]+counts[5])
            if first['ABC'.index(winner)] < max(first):
                events.append('winner_below_plurality_max')
        weight = facts[n] // prod(facts[value] for value in counts)
        for event in events:
            masses['IC'][event] += weight
            masses['IAC'][event] += 1
    result = []
    for culture, denominator in [('IC', 6**n), ('IAC', comb(n+5, 5))]:
        count = masses[culture]
        if sum(count[key] for key in CATEGORIES) != denominator:
            raise ArithmeticError('Event masses fail to exhaust probability space')
        result.append({'n': n, 'culture': culture, 'total': denominator,
                       **{key: count[key] for key in (*CATEGORIES, 'forward_cycle', 'reverse_cycle',
                                                      'winner_below_plurality_max')},
                       'cycle_probability': str(Fraction(count['cycle'], denominator))})
    return result, witness


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest='action', required=True)
    inspect = actions.add_parser('profile', help='Inspect one profile. Counts in ABC ACB BAC BCA CAB CBA order.')
    inspect.add_argument('counts', type=int, nargs=6)
    exact = actions.add_parser('census', help='Enumerate C(n+5,5) profiles. Running time grows as n^5.')
    exact.add_argument('n', type=int)
    args = parser.parse_args()
    try:
        if args.action == 'profile':
            output = describe(args.counts)
        else:
            rows, witness = census(args.n)
            output = {'event_masses': rows, 'example_cycle': witness}
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(output, indent=2))
