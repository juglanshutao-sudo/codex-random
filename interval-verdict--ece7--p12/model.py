"""Exact search by splitting disjunctive constraints into endpoint orders."""
from collections import deque
from itertools import combinations, product

from algebra import ALL, relation
from network import ordered


def atom_orders():
    """Associate each atom with its ordered groups of possibly equal endpoints."""
    orders = {}
    intervals = list(combinations(range(4), 2))
    for a, b in product(intervals, repeat=2):
        ends = a + b
        orders[relation(a,b)] = tuple(tuple(i for i,v in enumerate(ends) if v == rank)
                                      for rank in sorted(set(ends)))
    return orders

ORDERS = atom_orders()


def candidate_model(size, atoms):
    """Collapse equal endpoints, then find longest-path ranks in the strict DAG."""
    parent = list(range(2 * size))

    def root(x):
        while x != parent[x]:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    strict = [(2*i, 2*i+1) for i in range(size)]
    for a, b, atom in atoms:
        ends = (2*a, 2*a+1, 2*b, 2*b+1)
        prev = None
        for group in ORDERS[atom]:
            head = ends[group[0]]
            for k in group[1:]:
                parent[root(ends[k])] = root(head)
            if prev is not None:
                strict.append((prev, head))
            prev = head
    groups = [root(i) for i in range(2 * size)]
    adj = {i: set() for i in groups}
    degree = dict.fromkeys(adj, 0)
    for a, b in strict:
        x, y = groups[a], groups[b]
        if y not in adj[x]:
            adj[x].add(y)
            degree[y] += 1
    queue = deque(x for x in adj if not degree[x])
    rank = dict.fromkeys(adj, 0)
    processed = 0
    while queue:
        x = queue.popleft()
        processed += 1
        for y in adj[x]:
            rank[y] = max(rank[y], rank[x]+1)
            degree[y] -= 1
            if not degree[y]:
                queue.append(y)
    if processed < len(adj):
        return None
    return [(rank[groups[2*i]], rank[groups[2*i+1]]) for i in range(size)]


def search(names, constraints, matrix, budget):
    # Original pairs suffice. Local closure may shrink their domains.
    pairs = {tuple(sorted((a,b))) for _, a, b, _ in constraints if a != b}
    edges = sorted(((a,b,matrix[a][b]) for a,b in pairs if matrix[a][b] != ALL),
                   key=lambda edge: (len(edge[2]), edge[0], edge[1]))
    fixed = [(a,b,next(iter(allowed))) for a,b,allowed in edges if len(allowed) == 1]
    splits = [(a,b,allowed) for a,b,allowed in edges if len(allowed) > 1]
    # Parent links keep each pending node compact and allow independent replay.
    stack = [(None, None)]
    visited = []
    while stack:
        if len(visited) == budget:
            return {'global':'unknown', 'reason':'node_budget', 'visited':len(visited),
                    'pending':len(stack)}
        parent, choice = stack.pop()
        idx = len(visited)
        node = {'parent':parent, 'choice':choice}
        visited.append(node)
        decisions = []
        cursor = idx
        while cursor is not None:
            step = visited[cursor]
            if step['choice'] is not None:
                decisions.append(step['choice'])
            cursor = step['parent']
        witness = candidate_model(len(names), fixed + decisions)
        if witness is None:
            node['outcome'] = 'strict_cycle'
            continue
        failed = next(((a,b,values) for a,b,values in splits
                       if relation(witness[a],witness[b]) not in values), None)
        if failed is None:
            return {'global':'satisfiable', 'visited':len(visited), 'witness':dict(zip(names,witness))}
        a, b, values = failed
        node['split'] = [a,b]
        for atom in reversed(ordered(values)):
            stack.append((idx, (a,b,atom)))
    return {'global':'unsatisfiable', 'reason':'exhausted', 'visited':len(visited),
            'proof':{'interval_order':names, 'fixed':fixed, 'tree':visited}}


def verify_witness(names, constraints, witness):
    if not isinstance(witness, dict) or set(witness) != set(names):
        raise ValueError('witness must contain each declared interval exactly once')
    for name, ends in witness.items():
        if (not isinstance(ends, (list,tuple)) or len(ends) != 2 or
                not all(type(value) is int for value in ends) or ends[0] >= ends[1]):
            raise ValueError(f'{name}: witness needs two strictly increasing integers')
    return [{'id':tag, 'actual':relation(witness[names[a]],witness[names[b]])}
            for tag,a,b,allow in constraints if relation(witness[names[a]],witness[names[b]]) not in allow]
