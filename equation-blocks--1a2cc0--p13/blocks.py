"""Named structural analysis. Rows are equations, columns are unknowns."""
from collections import deque
import heapq


def names(value, field):
    if not isinstance(value, list) or any(not isinstance(n, str) or not n.strip()
                                          or not n.isprintable() for n in value):
        raise ValueError(f"{field} must contain printable nonempty names")
    if len(set(value)) != len(value):
        raise ValueError(f"duplicate name in {field}")
    return value


def parse(data):
    if not isinstance(data, dict) or set(data) != {"equations", "unknowns", "incidence"}:
        raise ValueError("expected exactly equations, unknowns and incidence")
    rows = names(data["equations"], "equations")
    cols = names(data["unknowns"], "unknowns")
    row_set, col_set = set(rows), set(cols)
    edges = set()
    if not isinstance(data["incidence"], list):
        raise ValueError("incidence must be a list of [equation, unknown] pairs")
    for i, pair in enumerate(data["incidence"]):
        if not isinstance(pair, list) or len(pair) != 2 or not all(isinstance(x, str) for x in pair):
            raise ValueError(f"incidence[{i}] must be an [equation, unknown] pair")
        r, c = pair
        if r not in row_set or c not in col_set:
            raise ValueError(f"incidence[{i}] names an undeclared equation or unknown: {pair}")
        if (r, c) in edges:
            raise ValueError(f"duplicate incidence pair: {pair}")
        edges.add((r, c))
    return rows, cols, edges


def maximum_matching(rows, neighbours):
    """Augment the matching of each successive row prefix using an alternating BFS."""
    matched, owner = {}, {}
    for root in sorted(rows):
        queue = deque([root])
        via = {}
        end = None
        while queue and end is None:
            r = queue.popleft()
            for c in neighbours[r]:
                if c in via:
                    continue
                via[c] = r
                if c not in owner:
                    end = c
                    break
                queue.append(owner[c])
        while end is not None:
            r = via[end]
            previous = matched.get(r)
            owner[end], matched[r] = r, end
            end = previous
    return matched


def reverse(graph):
    result = {n: [] for n in graph}
    for source, targets in graph.items():
        for target in targets:
            result[target].append(source)
    return result


def reachable(graph, roots):
    seen = set(roots)
    stack = list(seen)
    while stack:
        for w in graph[stack.pop()]:
            if w not in seen:
                seen.add(w)
                stack.append(w)
    return seen


def shortage_components(vertices, graph, transpose, side):
    """Connected components of the induced coarse region, including isolated vertices."""
    unseen = set(vertices)
    parts = []
    for root in sorted(vertices):
        if root not in unseen:
            continue
        unseen.remove(root)
        stack = [root]
        equations, unknowns = [], []
        while stack:
            vertex = stack.pop()
            (equations if vertex[0] == 'r' else unknowns).append(vertex[1])
            for neighbours in (graph[vertex], transpose[vertex]):
                for adjacent in neighbours:
                    if adjacent in unseen:
                        unseen.remove(adjacent)
                        stack.append(adjacent)
        difference = len(equations) - len(unknowns)
        parts.append(dict(equations=sorted(equations), unknowns=sorted(unknowns),
                          deficiency=difference if side == 'over' else -difference))
    return parts


def ordered_components(graph):
    """Kosaraju SCCs and deterministic prerequisite-first ordering."""
    seen, finish = set(), []
    for root in graph:
        if root in seen:
            continue
        seen.add(root)
        stack = [(root, iter(graph[root]))]
        while stack:
            node, children = stack[-1]
            child = next(children, None)
            if child is None:
                finish.append(node)
                stack.pop()
            elif child not in seen:
                seen.add(child)
                stack.append((child, iter(graph[child])))
    transpose = reverse(graph)
    group, parts = {}, []
    for root in reversed(finish):
        if root in group:
            continue
        part = len(parts)
        group[root] = part
        todo, members = [root], []
        while todo:
            n = todo.pop()
            members.append(n)
            for prev in transpose[n]:
                if prev not in group:
                    group[prev] = part
                    todo.append(prev)
        parts.append(sorted(members))
    after = [set() for _ in parts]
    degree = [0] * len(parts)
    for node, children in graph.items():
        a = group[node]
        for child in children:
            b = group[child]
            if a != b and b not in after[a]:
                after[a].add(b)
                degree[b] += 1
    ready = [(p[0], i) for i, p in enumerate(parts) if degree[i] == 0]
    heapq.heapify(ready)
    ordered = []
    while ready:
        _, i = heapq.heappop(ready)
        ordered.append(parts[i])
        for j in after[i]:
            degree[j] -= 1
            if not degree[j]:
                heapq.heappush(ready, (parts[j][0], j))
    return ordered


def analyze(data):
    rows, cols, edges = parse(data)
    neighbours = {r: [] for r in rows}
    for r, c in sorted(edges):
        neighbours[r].append(c)
    matched = maximum_matching(rows, neighbours)
    owner = {c: r for r, c in matched.items()}
    directed = {('r', r): [] for r in rows} | {('c', c): [] for c in cols}
    for r, c in edges:
        a, b = ('r', r), ('c', c)
        if matched.get(r) == c:
            a, b = b, a
        directed[a].append(b)
    over = reachable(directed, [('r', r) for r in set(rows) - matched.keys()])
    transpose = reverse(directed)
    under = reachable(transpose, [('c', c) for c in set(cols) - owner.keys()])
    well = directed.keys() - over - under
    regions = {}
    for key, vertices in [('over', over), ('well', well), ('under', under)]:
        regions[key] = {'equations': sorted(x for s, x in vertices if s == 'r'),
                        'unknowns': sorted(x for s, x in vertices if s == 'c')}

    # A variable produced by a matched equation is prerequisite to its consumers.
    wrows = regions['well']['equations']
    dependencies = {r: set() for r in wrows}
    for r in wrows:
        for c in neighbours[r]:
            producer = owner.get(c)
            if producer in dependencies and producer != r:
                dependencies[producer].add(r)
    components = ordered_components(dependencies)
    groups = []
    if over:
        groups.append(dict(id='O', **regions['over']))
    for i, component in enumerate(components, start=1):
        groups.append(dict(id=f'B{i}', equations=component, unknowns=[matched[r] for r in component]))
    if under:
        groups.append(dict(id='U', **regions['under']))
    row_part = {r: i for i, b in enumerate(groups) for r in b['equations']}
    col_part = {c: i for i, b in enumerate(groups) for c in b['unknowns']}
    coupling = {}
    for r, c in sorted(edges):
        producer, consumer = col_part[c], row_part[r]
        if producer != consumer:
            assert producer < consumer, "a nonzero lies above the block diagonal"
            coupling.setdefault((producer, consumer), []).append([r, c])
    cover = {'equations': sorted(set(rows) - set(regions['over']['equations'])),
             'unknowns': regions['over']['unknowns']}
    return {
        'structural_rank': len(matched),
        'matching': [[r, matched[r]] for r in sorted(matched)], 'minimum_vertex_cover': cover,
        'regions': regions, 'blocks': groups,
        'singular_components': {'over': shortage_components(over, directed, transpose, 'over'),
                                'under': shortage_components(under, directed, transpose, 'under')},
        'dependencies': [{'from': groups[a]['id'], 'to': groups[b]['id'], 'incidence': es}
                         for (a, b), es in sorted(coupling.items())],
        'row_order': [r for g in groups for r in g['equations']],
        'column_order': [c for g in groups for c in g['unknowns']],
        'hall_surplus_equations': len(regions['over']['equations']) - len(regions['over']['unknowns']),
        'hall_surplus_unknowns': len(regions['under']['unknowns']) - len(regions['under']['equations']),
    }
