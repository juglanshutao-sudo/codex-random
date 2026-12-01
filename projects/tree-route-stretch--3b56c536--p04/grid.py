"""Connected rectangular lattice, tree samplers and unique routes."""
from collections import deque


def point(value, width, height):
    if (not isinstance(value, list) or len(value) != 2
            or any(type(cell) is not int for cell in value)):
        raise ValueError(f'expected [x,y] integer coordinate, got {value!r}')
    x, y = value
    if not (0 <= x < width and 0 <= y < height):
        raise ValueError(f'coordinate outside {width} by {height} grid: {value}')
    return y * width + x


def bfs(graph, root):
    parent = {root: None}
    queue = deque([root])
    while queue:
        u = queue.popleft()
        for v in graph[u]:
            if v not in parent:
                parent[v] = u
                queue.append(v)
    return parent


def bfs_tree(graph, root, rng):
    parent = {root: None}
    queue = deque([root])
    while queue:
        u = queue.popleft()
        neighbors = list(graph[u])
        rng.shuffle(neighbors)
        for v in neighbors:
            if v not in parent:
                parent[v] = u
                queue.append(v)
    return parent


def wilson(graph, root, rng):
    # Only the last exit of a revisited vertex survives chronological loop erasure.
    parent = {root: None}
    for start in graph:
        u = start
        successor = {}
        while u not in parent:
            v = rng.choice(graph[u])
            successor[u] = v
            u = v
        u = start
        while u not in parent:
            parent[u] = successor[u]
            u = successor[u]
    return parent


def route(parent, u, v):
    ancestors = {}
    left = []
    while u is not None:
        ancestors[u] = len(left)
        left.append(u)
        u = parent[u]
    right = []
    while v not in ancestors:
        right.append(v)
        v = parent[v]
    return left[:ancestors[v] + 1] + right[::-1]


def graph_route(graph, u, v):
    parent = bfs(graph, u)
    path = [v]
    while path[-1] != u:
        path.append(parent[path[-1]])
    return path[::-1]


def components(graph):
    left = set(graph)
    sizes = []
    while left:
        reached = bfs(graph, min(left))
        sizes.append(len(reached))
        left.difference_update(reached)
    return sorted(sizes, reverse=True)


def build(spec):
    if not isinstance(spec, dict):
        raise ValueError('each case must be an object')
    allowed = {'name', 'width', 'height', 'root', 'blocked', 'pairs'}
    if spec.keys() - allowed:
        raise ValueError(f'unknown case fields: {sorted(spec.keys() - allowed)}')
    name = spec.get('name')
    if not isinstance(name, str) or not name.strip():
        raise ValueError('each case requires a name')
    width, height = spec.get('width'), spec.get('height')
    if any(type(n) is not int or n <= 0 for n in (width, height)):
        raise ValueError('width and height must be positive integers')
    blocked_input = spec.get('blocked', [])
    if not isinstance(blocked_input, list):
        raise ValueError('blocked must be a list')
    blocked = {point(value, width, height) for value in blocked_input}
    if len(blocked) != len(blocked_input):
        raise ValueError('duplicate blocked cell')
    root = point(spec.get('root'), width, height)
    if root in blocked:
        raise ValueError('root is blocked')
    graph = {}
    for u in range(width * height):
        if u in blocked:
            continue
        x, y = u % width, u // width
        neighbors = []
        for a, b in ((x, y - 1), (x - 1, y), (x + 1, y), (x, y + 1)):
            if 0 <= a < width and 0 <= b < height and b * width + a not in blocked:
                neighbors.append(b * width + a)
        graph[u] = tuple(neighbors)
    sizes = components(graph)
    if len(sizes) != 1:
        raise ValueError(f'{name} is disconnected; component sizes {sizes}')
    if len(graph) < 2:
        raise ValueError('at least two connected cells are required to measure stretch')
    edges = sorted((u, v) for u in graph for v in graph[u] if u < v)
    inputs = spec.get('pairs', [])
    if not isinstance(inputs, list):
        raise ValueError('pairs must be a list')
    pairs = []
    for item in inputs:
        if not isinstance(item, list) or len(item) != 2:
            raise ValueError('each terminal pair must contain two coordinates')
        u, v = sorted(point(value, width, height) for value in item)
        if u == v or u in blocked or v in blocked:
            raise ValueError(f'pair requires two distinct accessible cells: {item}')
        pairs.append((u, v))
    if len(set(pairs)) != len(pairs):
        raise ValueError('duplicate undirected terminal pair')
    queries = [('edge', u, v, 1) for u, v in edges]
    shortest = bfs(graph, root)
    queries.extend(('root', root, v, len(route(shortest, root, v)) - 1)
                   for v in graph if v != root)
    queries.extend(('terminal', u, v, len(graph_route(graph, u, v)) - 1) for u, v in pairs)
    return graph, root, edges, queries


def tree_edges(parent, graph, root):
    if set(parent) != set(graph) or parent.get(root) is not None:
        raise RuntimeError('tree is missing vertices or the chosen root')
    edges = set()
    adjacency = {u: [] for u in graph}
    for u, v in parent.items():
        if u == root:
            continue
        if v not in graph[u]:
            raise RuntimeError('tree contains a nonedge')
        edges.add(tuple(sorted((u, v))))
        adjacency[u].append(v)
        adjacency[v].append(u)
    if len(edges) != len(graph) - 1 or len(bfs(adjacency, root)) != len(graph):
        raise RuntimeError('sampler returned a disconnected or cyclic tree')
    return edges
