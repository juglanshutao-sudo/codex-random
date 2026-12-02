"""Grid graph generation and closed route inspection (unit-weight undirected edges)."""
from collections import defaultdict, deque
from functools import lru_cache


def neighbors(p):
    x, y = p
    return ((x - 1, y), (x, y - 1), (x + 1, y), (x, y + 1))


def edge(a, b):
    return tuple(sorted((a, b)))


def maze(cells, cycles, rng):
    """Random depth-first spanning forest, with a fraction of non-tree edges restored."""
    remaining = set(cells)
    for origin in sorted(cells):
        if origin not in remaining:
            continue
        remaining.remove(origin)
        component = {origin}
        tree = set()
        stack = [origin]
        while stack:
            a = stack[-1]
            options = [b for b in neighbors(a) if b in remaining]
            if not options:
                stack.pop()
                continue
            b = rng.choice(options)
            stack.append(b)
            tree.add(edge(a, b))
            component.add(b)
            remaining.remove(b)
        unused = sorted({edge(a, b) for a in component for b in neighbors(a)
                         if b in component and a < b} - tree)
        yield origin, sorted(tree | set(rng.sample(unused, round(len(unused) * cycles))))


def search(graph, root, targets):
    """Shortest paths until all targets have been discovered."""
    previous = {root: None}
    queue = deque([root])
    needed = set(targets) - {root}
    while queue and needed:
        a = queue.popleft()
        for b in graph[a]:
            if b not in previous:
                previous[b] = a
                needed.discard(b)
                queue.append(b)
    return previous


def backtrack(tree, end):
    path = [end]
    while tree[path[-1]] is not None:
        path.append(tree[path[-1]])
    return path


def augment(graph, odd):
    if not odd:
        return [], "already-even"
    if len(odd) <= 14:
        trees = [search(graph, a, odd) for a in odd]
        paths = {(i, j): backtrack(trees[i], odd[j])
                 for i in range(len(odd)) for j in range(i + 1, len(odd))}

        @lru_cache(None)
        def match(ids):
            if not ids:
                return 0, ()
            i = ids[0]
            choices = []
            for k, j in enumerate(ids[1:], 1):
                cost, tail = match(ids[1:k] + ids[k + 1:])
                choices.append((len(paths[i, j]) - 1 + cost, ((i, j),) + tail))
            return min(choices)

        pairs = match(tuple(range(len(odd))))[1]
        return [paths[p] for p in pairs], "exact-matching"

    # Deterministic nearest remaining odd vertex by BFS; avoids quadratic path storage.
    pending = set(odd)
    paths = []
    for root in odd:
        if root not in pending:
            continue
        pending.remove(root)
        queue = deque([root])
        previous = {root: None}
        while queue:
            a = queue.popleft()
            if a in pending:
                pending.remove(a)
                paths.append(backtrack(previous, a))
                break
            for b in graph[a]:
                if b not in previous:
                    previous[b] = a
                    queue.append(b)
    return paths, "greedy-matching"


def tour(origin, edges):
    if not edges:
        return [origin], "singleton"
    graph = defaultdict(list)
    for a, b in edges:
        graph[a].append(b)
        graph[b].append(a)
    if len(edges) == len(graph) - 1:
        extra = edges
        method = "exact-tree"
    else:
        paths, method = augment(graph, sorted(v for v in graph if len(graph[v]) % 2))
        extra = [(a, b) for path in paths for a, b in zip(path, path[1:])]
    adjacent = defaultdict(list)
    for i, (a, b) in enumerate([*edges, *extra]):
        adjacent[a].append((i, b))
        adjacent[b].append((i, a))
    used = set()
    stack = [origin]
    reverse = []
    while stack:
        a = stack[-1]
        if not adjacent[a]:
            reverse.append(stack.pop())
            continue
        i, b = adjacent[a].pop()
        if i not in used:
            used.add(i)
            stack.append(b)
    return reverse[::-1], method
