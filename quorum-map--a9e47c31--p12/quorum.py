#!/usr/bin/env python3
"""Exact quorum analysis for nested, static threshold expressions."""
import argparse
import hashlib
import itertools
import json
import sys

DEFAULT_WORK = 2_000_000
MAX_CANDIDATES = 40_000
MAX_FILE = 64 * 1024 * 1024
PAIRS = (('read', 'write'), ('write', 'write'), ('read', 'read'))


class LimitError(ValueError):
    pass


class Budget:
    def __init__(self, work):
        if type(work) is not int or work < 1:
            raise ValueError('work budget must be a positive integer')
        self.remaining = work

    def spend(self, cost=1):
        self.remaining -= cost
        if self.remaining < 0:
            raise LimitError('work budget exhausted; increase --work or simplify policy')


def canonical(data):
    return json.dumps(data, ensure_ascii=True, separators=(',', ':'), sort_keys=True, allow_nan=False)


def inventory(policy):
    if not isinstance(policy, dict) or set(policy) != {'read', 'write'}:
        raise ValueError('expected exactly read and write rules')
    unique = set()
    count = 0

    def visit(node, depth):
        nonlocal count
        count += 1
        if depth > 32 or count > 2048:
            raise LimitError('policy exceeds 32 levels or 2048 expression nodes')
        if isinstance(node, str):
            if not node or len(node) > 96 or not node.isprintable():
                raise ValueError('replica names need 1..96 printable characters')
            unique.add(node)
            return
        if not isinstance(node, dict) or set(node) != {'k', 'of'}:
            raise ValueError('rule must be a replica name or an object with k and of')
        k, children = node['k'], node['of']
        if type(k) is not int or not isinstance(children, list) or not 1 <= k <= len(children):
            raise ValueError('threshold requires 1 <= integer k <= number of children')
        if len(children) > 128:
            raise LimitError('at most 128 children per threshold')
        for child in children:
            visit(child, depth + 1)

    for node in policy.values():
        visit(node, 1)
    if len(unique) > 256:
        raise LimitError('at most 256 different replicas')
    return sorted(unique)


def minimal(candidates, budget):
    retained = []
    for candidate in sorted(candidates, key=lambda x: (x.bit_count(), x)):
        for previous in retained:
            budget.spend()
            if previous & candidate == previous:
                break
        else:
            retained.append(candidate)
    return retained


def enumerate_family(node, bits, dual, budget):
    if isinstance(node, str):
        return [bits[node]]
    children = [enumerate_family(child, bits, dual, budget) for child in node['of']]
    k = len(children) - node['k'] + 1 if dual else node['k']
    candidates = set()
    for chosen in itertools.combinations(children, k):
        for row in itertools.product(*chosen):
            budget.spend()
            mask = 0
            for member in row:
                mask |= member
            candidates.add(mask)
            if len(candidates) > MAX_CANDIDATES:
                raise LimitError('distinct intermediate candidates exceed 40000')
    return minimal(candidates, budget)


def intersection(first, second, budget):
    for a in first:
        for b in second:
            budget.spend()
            if not a & b:
                return (a, b)
    return None


def analyze(policy, work=DEFAULT_WORK):
    names = inventory(policy)
    bits = {name: 1 << i for i, name in enumerate(names)}
    budget = Budget(work)

    def decode(mask):
        return [name for name in names if mask & bits[name]]

    families, roles = {}, {}
    for role in ('read', 'write'):
        quorums = enumerate_family(policy[role], bits, False, budget)
        cuts = enumerate_family(policy[role], bits, True, budget)
        families[role] = quorums
        roles[role] = {
            'minimal_quorums': list(map(decode, quorums)),
            'minimal_failure_cuts': list(map(decode, cuts)),
            'tolerates_any_failures': min(cut.bit_count() for cut in cuts) - 1,
        }
    intersections = {}
    for left, right in PAIRS:
        pair = intersection(families[left], families[right], budget)
        intersections[f'{left}/{right}'] = {
            'all_intersect': pair is None,
            'witness': None if pair is None else list(map(decode, pair)),
        }
    return {
        'format': 'quorum-map/1',
        'policy_sha256': hashlib.sha256(canonical(policy).encode('ascii')).hexdigest(),
        'replicas': names, 'roles': roles, 'intersections': intersections,
    }


def verify(policy, certificate, work=DEFAULT_WORK):
    expected = analyze(policy, work)
    if canonical(certificate) != canonical(expected):
        raise ValueError('certificate disagrees with the deterministic replay')


def reject_duplicates(pairs):
    data = {}
    for key, value in pairs:
        if key in data:
            raise ValueError(f'duplicate JSON key {key!r}')
        data[key] = value
    return data


def load(path):
    def read(stream):
        data = stream.read(MAX_FILE + 1)
        if len(data) > MAX_FILE:
            raise LimitError('input exceeds 64 MiB')
        return json.loads(data.decode('utf-8'), object_pairs_hook=reject_duplicates)
    if path == '-':
        return read(sys.stdin.buffer)
    with open(path, 'rb') as stream:
        return read(stream)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    for action in ('analyze', 'verify'):
        sub = commands.add_parser(action)
        sub.add_argument('policy', help='UTF-8 policy JSON or - for stdin')
        if action == 'verify':
            sub.add_argument('certificate', help='saved JSON or - for stdin')
        sub.add_argument('--work', type=int, default=DEFAULT_WORK, help='exact search work limit')
    args = parser.parse_args()
    try:
        policy = load(args.policy)
        if args.command == 'analyze':
            print(json.dumps(analyze(policy, args.work), indent=2))
        else:
            if args.policy == args.certificate == '-':
                raise ValueError('only one input may use stdin')
            verify(policy, load(args.certificate), args.work)
            print('certificate verified')
    except (OSError, ValueError, RecursionError) as error:
        print(f'quorum-map: {error}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
