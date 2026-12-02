"""Input checking and path-consistency closure for Allen networks."""
from itertools import combinations

from schema import validate
from algebra import ALL, IDENTITY, NAMES, compose, inverse


def ordered(values):
    return [name for name in NAMES if name in values]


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
