"""Discrete Fréchet distance on nonempty integer 2-D paths (squared units)."""


def squared(a, b):
    return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2


def exact(a, b):
    """Minimise maximum squared distance with O(len(b)) auxiliary storage."""
    previous = [None] * len(b)
    for i, p in enumerate(a):
        current = []
        for j, q in enumerate(b):
            distance = squared(p, q)
            if i == j == 0:
                value = distance
            elif i == 0:
                value = max(distance, current[-1])
            elif j == 0:
                value = max(distance, previous[j])
            else:
                value = max(distance, min(current[-1], previous[j], previous[j - 1]))
            current.append(value)
        previous = current
    return previous[-1]


def decide(a, b, threshold, *, early_stop=True):
    """The same Boolean kernel with optional pruning; always report the first dead row."""
    dead_row = None
    previous = [False] * len(b)
    for i, p in enumerate(a):
        current = []
        for j, q in enumerate(b):
            predecessor = ((i == 0 and j == 0) or previous[j]
                           or (j > 0 and (current[-1] or previous[j - 1])))
            within = squared(p, q) <= threshold
            current.append(bool(within and predecessor))
        if not any(current) and dead_row is None:
            dead_row = i
            if early_stop:
                return False, (i + 1) * len(b), dead_row
        previous = current
    return previous[-1], len(a) * len(b), dead_row


def certificate(a, b, optimum):
    """A second pass at the exact threshold; one byte of parent data per cell."""
    parents = [bytearray(len(b)) for _ in a]
    for i, p in enumerate(a):
        for j, q in enumerate(b):
            if squared(p, q) > optimum:
                continue
            if i == j == 0:
                parents[i][j] = 1
            elif i and j and parents[i - 1][j - 1]:
                parents[i][j] = 2
            elif i and parents[i - 1][j]:
                parents[i][j] = 3
            elif j and parents[i][j - 1]:
                parents[i][j] = 4
    i, j = len(a) - 1, len(b) - 1
    if not parents[i][j]:
        raise ValueError("终点在该阈值下不可达")
    path = []
    while True:
        path.append((i, j))
        parent = parents[i][j]
        if parent == 1:
            break
        if parent in (2, 3):
            i -= 1
        if parent in (2, 4):
            j -= 1
    path.reverse()
    return path


def greedy(a, b):
    """Choose lowest immediate distance; ties prefer diagonal, then A, then B."""
    i = j = 0
    path = [(0, 0)]
    while (i, j) != (len(a) - 1, len(b) - 1):
        candidates = [(x, y) for x, y in ((i + 1, j + 1), (i + 1, j), (i, j + 1))
                      if x < len(a) and y < len(b)]
        i, j = min(candidates, key=lambda pair: squared(a[pair[0]], b[pair[1]]))
        path.append((i, j))
    return path


def describe(a, b, path):
    distances = [squared(a[i], b[j]) for i, j in path]
    peak = max(distances)
    i, j = path[distances.index(peak)]
    return dict(path=path, maximum_sq=peak,
                first_bottleneck=dict(indices=[i, j], points=[a[i], b[j]]))
