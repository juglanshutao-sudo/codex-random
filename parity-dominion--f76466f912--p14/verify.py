"""Check closed strategy regions and produce a max-parity counterexample."""
from collections import deque


def components(graph):
    """Kosaraju: iterative DFS finishing order, then reverse DFS."""
    seen = set()
    order = []
    reverse = {v: [] for v in graph}
    for v in graph:
        for w in graph[v]:
            reverse[w].append(v)
    for root in graph:
        if root in seen:
            continue
        seen.add(root)
        stack = [(root, iter(graph[root]))]
        while stack:
            v, edges = stack[-1]
            w = next(edges, None)
            if w is None:
                stack.pop()
                order.append(v)
            elif w not in seen:
                seen.add(w)
                stack.append((w, iter(graph[w])))
    seen.clear()
    for root in reversed(order):
        if root in seen:
            continue
        group = {root}
        seen.add(root)
        pending = [root]
        while pending:
            for v in reverse[pending.pop()]:
                if v not in seen:
                    group.add(v)
                    seen.add(v)
                    pending.append(v)
        yield group


def path(graph, start, target):
    parents = {start: None}
    queue = deque([start])
    while queue:
        v = queue.popleft()
        if v == target:
            route = [v]
            while parents[v] is not None:
                v = parents[v]
                route.append(v)
            return route[::-1]
        for w in graph[v]:
            if w not in parents:
                parents[w] = v
                queue.append(w)
    return None


def reject(reason, **details):
    return {"valid": False, "reason": reason, **details}


def verify(game, solution):
    if game.keys() != solution.keys():
        return reject("partition", missing=sorted(game.keys()-solution.keys()),
                      extra=sorted(solution.keys()-game.keys()))
    regions = [[], []]
    fixed = {}
    for v, node in sorted(game.items()):
        winner, move = solution[v]
        if winner not in (0, 1):
            return reject("unknown-winner", vertex=v)
        regions[winner].append(v)
        if node.owner == winner:
            if move not in node.edges:
                return reject("missing-or-illegal-strategy", vertex=v, move=move)
            fixed[v] = (move,)
        else:
            if move is not None:
                return reject("unexpected-strategy", vertex=v, move=move)
            fixed[v] = node.edges
        for w in fixed[v]:
            if solution[w][0] != winner:
                return reject("region-escape", player=winner, path=[v, w])
    for player, region in enumerate(regions):
        possible = sorted({game[v].priority for v in region if game[v].priority % 2 != player})
        for p in possible:
            keep = {v for v in region if game[v].priority <= p}
            sub = {v: [w for w in fixed[v] if w in keep] for v in sorted(keep)}
            for group in components(sub):
                anchors = [v for v in group if game[v].priority == p]
                if not anchors:
                    continue
                anchor = min(anchors)
                step = next((w for w in sub[anchor] if w in group), None)
                if step is not None:
                    cycle = [anchor] + path(sub, step, anchor)
                    prefix = path(fixed, region[0], anchor) or [anchor]
                    return reject("losing-cycle", player=player, max_priority=p,
                                  prefix=prefix, cycle=cycle)
    return {"valid": True, "even": regions[0], "odd": regions[1]}
