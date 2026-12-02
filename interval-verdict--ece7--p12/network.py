"""Input checking and path-consistency closure for Allen networks."""
from itertools import combinations

from algebra import ALL, IDENTITY, NAMES, compose, inverse


def ordered(values):
    return [name for name in NAMES if name in values]


def validate(data):
    if not isinstance(data, dict) or set(data) != {'intervals', 'constraints'}:
        raise ValueError('expected an object with intervals and constraints')
    names, rows = data['intervals'], data['constraints']
    if not isinstance(names, list) or not all(isinstance(n, str) and n.strip() for n in names):
        raise ValueError('intervals must be a list of non-blank names')
    if len(names) != len(set(names)):
        raise ValueError('duplicate interval name')
    index = {name: i for i, name in enumerate(names)}
    if not isinstance(rows, list):
        raise ValueError('constraints must be a list')
    constraints, ids = [], set()
    for i, row in enumerate(rows):
        if not isinstance(row, dict) or set(row) != {'id', 'left', 'right', 'allow'}:
            raise ValueError(f'constraint {i}: expected id, left, right, allow')
        tag, left, right, allow = (row[k] for k in ('id','left','right','allow'))
        if not isinstance(tag, str) or not tag.strip() or tag in ids:
            raise ValueError(f'constraint {i}: invalid or duplicate id')
        if not all(isinstance(n, str) and n in index for n in (left, right)):
            raise ValueError(f'{tag}: undeclared interval')
        if not isinstance(allow, list) or not all(isinstance(r, str) and r in ALL for r in allow):
            raise ValueError(f'{tag}: allow must be a list of Allen relation names')
        ids.add(tag)
        constraints.append((tag, index[left], index[right], frozenset(allow)))
    return names, constraints


def closure(names, constraints):
    size = len(names)
    matrix = [[IDENTITY if a == b else ALL for b in range(size)] for a in range(size)]
    support = [[frozenset() for b in range(size)] for a in range(size)]
    trace = []

    def narrow(a, b, allowed, sources, reason):
        prior = matrix[a][b]
        result = prior & allowed
        if result == prior:
            return False
        used = support[a][b] | sources
        trace.append({'left': names[a], 'right': names[b], 'before': ordered(prior),
                      **reason, 'candidate': ordered(allowed), 'after': ordered(result),
                      'sources': sorted(used)})
        matrix[a][b], matrix[b][a] = result, inverse(result)
        support[a][b] = support[b][a] = used
        return True

    for tag, a, b, allow in constraints:
        narrow(a, b, allow, {tag}, {'input': tag})
        if not matrix[a][b]:
            return matrix, trace, False
    changed = True
    while changed:
        changed = False
        for via in range(size):
            for a, b in combinations(range(size), 2):
                if via == a or via == b:
                    continue
                left, right = matrix[a][via], matrix[via][b]
                if ALL in (left, right):
                    # Any proper interval can realize any atom relative to another.
                    continue
                candidate = compose(left, right)
                if matrix[a][b] <= candidate:
                    continue
                narrow(a, b, candidate, support[a][via] | support[via][b],
                       {'via': names[via], 'left_premise': ordered(left),
                        'right_premise': ordered(right)})
                if not matrix[a][b]:
                    return matrix, trace, False
                changed = True
    return matrix, trace, True
