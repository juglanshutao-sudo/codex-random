"""Independent power-set oracle. Operates on sets of names, without integer masks."""
from itertools import combinations


def names(node):
    if isinstance(node, str):
        return {node}
    return set().union(*(names(child) for child in node['of']))


def accepts(node, live):
    if isinstance(node, str):
        return node in live
    return sum(accepts(child, live) for child in node['of']) >= node['k']


def enumerate_sets(policy):
    universe = sorted(set.union(*(names(node) for node in policy.values())))
    if len(universe) > 14:
        raise ValueError("oracle supports at most 14 replicas")
    result = {}
    for role, tree in policy.items():
        available, cuts = [], []
        for size in range(len(universe) + 1):
            for members in combinations(universe, size):
                selected = frozenset(members)
                if accepts(tree, selected) and not any(s <= selected for s in available):
                    available.append(selected)
                if not accepts(tree, set(universe) - selected) and not any(s <= selected for s in cuts):
                    cuts.append(selected)
        result[role] = (set(available), set(cuts))
    return result


if __name__ == '__main__':
    import argparse
    import json
    import sys
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('policy', nargs='?')
    parser.add_argument('certificate', nargs='?')
    args = parser.parse_args()
    if args.policy or args.certificate:
        if not args.policy or not args.certificate:
            parser.error('provide policy and certificate, or omit both for the V0 probe')
        try:
            policy = json.loads(Path(args.policy).read_text(encoding='utf-8'))
            text = sys.stdin.read() if args.certificate == '-' else Path(args.certificate).read_text(encoding='utf-8')
            report = json.loads(text)
            truth = enumerate_sets(policy)
            for role, families in truth.items():
                for field, expected in zip(('minimal_quorums', 'minimal_failure_cuts'), families):
                    rows = report['roles'][role][field]
                    if (any(not isinstance(row, list) or len(row) != len(set(row)) for row in rows)
                        or len(rows) != len(expected) or set(map(frozenset, rows)) != expected):
                        raise ValueError(f'{role} {field} mismatch')
                if report['roles'][role]['tolerates_any_failures'] != min(map(len, families[1])) - 1:
                    raise ValueError(f'{role} tolerance mismatch')
            for a,b in [('read','write'),('write','write'),('read','read')]:
                left,right = truth[a][0],truth[b][0]
                ok = all(x & y for x in left for y in right)
                got = report['intersections'][f'{a}/{b}']
                if got['all_intersect'] is not ok:
                    raise ValueError(f'{a}/{b} status mismatch')
                if ok:
                    if got['witness'] is not None:
                        raise ValueError(f'{a}/{b} unexpected witness')
                else:
                    x,y = map(frozenset,got['witness'])
                    if x not in left or y not in right or x & y:
                        raise ValueError(f'{a}/{b} bad witness')
            print('all minimal families, failure tolerances, intersections and witnesses verified by power set')
        except (ValueError,TypeError,KeyError,OSError) as e:
            sys.exit(f'oracle: {e}')
        sys.exit(0)
    policy = json.loads((Path(__file__).resolve().parents[1] / 'examples/shared.json').read_text())
    families = enumerate_sets(policy)
    assert families['read'][0] == {frozenset(['bridge']), frozenset(['east', 'west'])}
    assert families['read'][1] == {frozenset(['bridge','east']), frozenset(['bridge','west'])}
    for role, (quorums, cuts) in families.items():
        print(role, 'quorums', sorted(sorted(s) for s in quorums), 'cuts', sorted(sorted(s) for s in cuts))
    print('disjoint witness verified:', not frozenset(['bridge']) & frozenset(['east', 'west']))
