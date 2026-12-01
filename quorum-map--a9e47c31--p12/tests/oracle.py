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
    import json
    from pathlib import Path
    policy = json.loads((Path(__file__).resolve().parents[1] / 'examples/shared.json').read_text())
    families = enumerate_sets(policy)
    assert families['read'][0] == {frozenset(['bridge']), frozenset(['east', 'west'])}
    assert families['read'][1] == {frozenset(['bridge','east']), frozenset(['bridge','west'])}
    for role, (quorums, cuts) in families.items():
        print(role, 'quorums', sorted(sorted(s) for s in quorums), 'cuts', sorted(sorted(s) for s in cuts))
    print('disjoint witness verified:', not frozenset(['bridge']) & frozenset(['east', 'west']))
