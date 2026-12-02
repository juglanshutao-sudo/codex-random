"""Deterministic envy-cycle elimination. Vertices and items follow input order."""
from collections import deque

from model import exact_text


def first_cycle(graph):
    """First eligible start, shortest returning path, then input-order tie break."""
    for start in range(len(graph)):
        parent = {start: None}
        queue = deque([start])
        while queue:
            tail = queue.popleft()
            for head in graph[tail]:
                if head == start:
                    cycle = []
                    while tail is not None:
                        cycle.append(tail)
                        tail = parent[tail]
                    return cycle[::-1]
                if head not in parent:
                    parent[head] = tail
                    queue.append(head)
    return []


def allocate(case):
    agents, goods, values = case.agents, case.goods, case.values
    vertices = range(len(agents))
    bundles = [[] for _ in agents]
    totals = [[0 for _ in agents] for _ in agents]
    graph = [[] for _ in agents]
    steps = []
    for g, name in enumerate(goods):
        envied = {j for edges in graph for j in edges}
        sources = [i for i in vertices if i not in envied]
        recipient = sources[0]
        steps.append({'action': 'give', 'good': name, 'to': agents[recipient],
                      'sources': [agents[i] for i in sources]})
        bundles[recipient].append(g)
        for i in vertices:
            totals[i][recipient] += values[i][g]
        while True:
            graph = [[j for j in vertices if totals[i][j] > totals[i][i]] for i in vertices]
            cycle = first_cycle(graph)
            if not cycle:
                break
            steps.append({'action':'rotate', 'cycle':[agents[i] for i in cycle]})
            successors = cycle[1:] + cycle[:1]
            old = bundles[:]
            for i, j in zip(cycle, successors):
                bundles[i] = old[j]
            for row in totals:
                before = row[:]
                for i, j in zip(cycle, successors):
                    row[i] = before[j]

    pairs = []
    for i in vertices:
        for j in vertices:
            if i == j:
                continue
            own, other = totals[i][i], totals[i][j]
            item = max(bundles[j], key=values[i].__getitem__) if own < other else None
            after = other - values[i][item] if item is not None else other
            pairs.append({'observer':agents[i], 'holder':agents[j], 'own':exact_text(own),
                          'other':exact_text(other), 'remove':goods[item] if item is not None else None,
                          'after':exact_text(after)})
    return {'schema':'vessel-divvy/1','input_sha256':case.digest(),'steps':steps,
            'allocation':{a:[goods[g] for g in bundle] for a,bundle in zip(agents,bundles)},
            'ef1':pairs}
