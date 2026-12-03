"""Find a shortest adjacent-swap repair, or replay a saved certificate."""
import argparse
import hashlib
import json
import sys
from itertools import combinations
from pathlib import Path


class Invalid(ValueError):
    """The input is outside the model, or a witness failed a check."""


def unique_keys(pairs):
    values = {}
    for key, value in pairs:
        if key in values:
            raise Invalid(f'duplicate JSON key: {key!r}')
        values[key] = value
    return values


def read_json(path):
    raw = sys.stdin.read() if path == '-' else Path(path).read_text(encoding='utf-8')
    return json.loads(raw, object_pairs_hook=unique_keys)


def validate_profile(data):
    if not isinstance(data, dict) or len(data) not in range(2, 11, 2):
        raise Invalid('provide a JSON object with 2, 4, 6, 8 or 10 participants')
    people = set(data)
    for person, row in data.items():
        if not isinstance(person, str) or not person.strip():
            raise Invalid('participant names must be nonblank strings')
        if (not isinstance(row, list) or len(row) != len(data)-1 or
                not all(isinstance(x, str) for x in row) or set(row) != people - {person}):
            raise Invalid(f'{person!r}: list every other participant exactly once, best first')
    return {p: data[p] for p in sorted(data)}


def validate_matching(profile, matching):
    if not isinstance(matching, list) or not all(isinstance(pair, list) and len(pair) == 2
                                                for pair in matching):
        raise Invalid('matching must be an array of two-person arrays')
    names = [name for pair in matching for name in pair]
    if (not all(isinstance(name, str) for name in names) or len(names) != len(profile)
            or set(names) != set(profile)):
        raise Invalid('matching must cover every participant exactly once')
    return sorted(sorted(pair) for pair in matching)


def matchings(people):
    if not people:
        yield []
        return
    first = people[0]
    for i in range(1, len(people)):
        for rest in matchings(people[1:i] + people[i+1:]):
            yield [[first, people[i]], *rest]


def partners(matching):
    return {a: b for pair in matching for a, b in (pair, pair[::-1])}


def rank_map(profile):
    return {p: {name: i for i, name in enumerate(row)} for p, row in profile.items()}


def blocking_edges(ranks, partner):
    for u, v in combinations(sorted(ranks), 2):
        du = ranks[u][partner[u]] - ranks[u][v]
        dv = ranks[v][partner[v]] - ranks[v][u]
        if du > 0 and dv > 0:
            yield u, v, du, dv


def blocker_list(profile, partner):
    return [[u, v] for u, v, _, _ in blocking_edges(rank_map(profile), partner)]


def best_promotions(edges, names, ceiling, counts):
    """Search for a fixed-matching repair strictly cheaper than the ceiling."""
    height = dict.fromkeys(names, 0)
    best = None

    def search(cost):
        nonlocal ceiling, best
        counts['branch_calls'] += 1
        if cost >= ceiling:
            counts['cost_prunes'] += 1
            return
        for u, v, du, dv in edges:
            if height[u] < du and height[v] < dv:
                # Every feasible extension covers this edge at u or at v.
                for increment, name, needed in sorted(((du-height[u], u, du),
                                                      (dv-height[v], v, dv))):
                    old = height[name]
                    height[name] = needed
                    search(cost + increment)
                    height[name] = old
                return
        best, ceiling = height.copy(), cost

    search(0)
    return best, ceiling


def fingerprint(profile):
    raw = json.dumps(profile, sort_keys=True, ensure_ascii=True, separators=(',', ':'))
    return hashlib.sha256(raw.encode('ascii')).hexdigest()


def solve(profile, fixed=None):
    profile = validate_profile(profile)
    names = tuple(profile)
    ranks = rank_map(profile)
    candidates = [validate_matching(profile, fixed)] if fixed is not None else matchings(names)
    counts = dict(matchings_examined=0, branch_calls=0, cost_prunes=0)
    best_cost = float('inf')
    for matching in candidates:
        counts['matchings_examined'] += 1
        edges = list(blocking_edges(ranks, partners(matching)))
        heights, cost = best_promotions(edges, names, best_cost, counts)
        if heights is not None:
            chosen, best_heights, best_cost = matching, heights, cost
            if best_cost == 0:
                break
    mate = partners(chosen)
    revised = {p: row.copy() for p, row in profile.items()}
    swaps = []
    for p, row in revised.items():
        at = row.index(mate[p])
        for i in range(at, at-best_heights[p], -1):
            swaps.append(dict(person=p, left=row[i-1], right=row[i]))
            row[i-1], row[i] = row[i], row[i-1]
    return dict(format='roommate-repair/v1', scope='fixed' if fixed is not None else 'any',
                profile_sha256=fingerprint(profile), cost=best_cost, matching=chosen,
                blockers_before=blocker_list(profile, mate), swaps=swaps,
                repaired_preferences=revised, blockers_after=blocker_list(revised, mate),
                search=counts)


def verify(profile, cert, fixed=None, optimal=False):
    profile = validate_profile(profile)
    scope = 'fixed' if fixed is not None else 'any'
    if (not isinstance(cert, dict) or cert.get('format') != 'roommate-repair/v1'
            or cert.get('scope') != scope or cert.get('profile_sha256') != fingerprint(profile)):
        raise Invalid('certificate format, input fingerprint or scope does not match')
    matching = validate_matching(profile, cert.get('matching'))
    if fixed is not None and matching != validate_matching(profile, fixed):
        raise Invalid('certificate matching differs from requested fixed matching')
    mate = partners(matching)
    if cert.get('blockers_before') != blocker_list(profile, mate):
        raise Invalid('original blocking pairs differ')
    swaps = cert.get('swaps')
    if not isinstance(swaps, list) or type(cert.get('cost')) is not int or len(swaps) != cert['cost']:
        raise Invalid('cost must equal the number of saved unit swaps')
    revised = {p: row.copy() for p, row in profile.items()}
    for i, swap in enumerate(swaps, 1):
        if not isinstance(swap, dict) or not all(isinstance(swap.get(k), str)
                                                 for k in ('person', 'left', 'right')):
            raise Invalid(f'swap {i}: expected person, left and right names')
        row = revised.get(swap['person'], [])
        if swap['left'] not in row:
            raise Invalid(f'swap {i}: unknown row or left name')
        left = row.index(swap['left'])
        if left+1 >= len(row) or row[left+1] != swap['right']:
            raise Invalid(f'swap {i}: names are not adjacent in the stated order')
        row[left:left+2] = [swap['right'], swap['left']]
    if revised != cert.get('repaired_preferences'):
        raise Invalid('replayed preference table differs')
    if blocker_list(revised, mate) or cert.get('blockers_after') != []:
        raise Invalid('repaired matching must have zero blocking pairs')
    if optimal and solve(profile, fixed)['cost'] != len(swaps):
        raise Invalid('a lower-cost repair exists')
    return dict(scope=scope, verified_swaps=len(swaps), stable=True, optimality_checked=optimal)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    for name in ('solve', 'verify'):
        cli = commands.add_parser(name)
        cli.add_argument('profile', help='UTF-8 preference JSON, or - for stdin')
        if name == 'verify':
            cli.add_argument('certificate', help='saved JSON returned by solve')
            cli.add_argument('--optimal', action='store_true', help='repeat exact search to check cost')
        cli.add_argument('--matching', help='target perfect matching JSON for fixed-scope repairs')
    args = parser.parse_args()
    try:
        paths = [args.profile, args.matching, getattr(args, 'certificate', None)]
        if paths.count('-') > 1:
            raise Invalid('only one input may be read from stdin')
        profile = validate_profile(read_json(args.profile))
        fixed = validate_matching(profile, read_json(args.matching)) if args.matching else None
        if args.command == 'solve':
            result = solve(profile, fixed)
        else:
            result = verify(profile, read_json(args.certificate), fixed, args.optimal)
        print(json.dumps(result, indent=2, ensure_ascii=False))
    except (OSError, ValueError, UnicodeError) as error:
        parser.exit(2, f'error: {error}\n')


if __name__ == '__main__':
    main()
