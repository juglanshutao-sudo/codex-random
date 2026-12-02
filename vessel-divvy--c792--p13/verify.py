"""Independent certificate replay. No producer imports or calls."""
from collections import deque

from model import exact_text


class InvalidCertificate(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise InvalidCertificate(message)


def canonical_cycle(agents, edges):
    """Reverse distances to each possible root, then greedy shortest return."""
    predecessors = {a: [] for a in agents}
    for a in agents:
        for b in edges[a]:
            predecessors[b].append(a)
    for root in agents:
        distance = {root: 0}
        queue = deque([root])
        while queue:
            b = queue.popleft()
            for a in predecessors[b]:
                if a not in distance:
                    distance[a] = distance[b] + 1
                    queue.append(a)
        choices = [a for a in edges[root] if a in distance]
        if not choices:
            continue
        head = min(choices, key=distance.get)
        path = [root]
        while head != root:
            path.append(head)
            head = next(a for a in edges[head] if distance.get(a) == distance[head] - 1)
        return path
    return []


def verify(case, cert, on_step=None):
    agents, goods = case.agents, case.goods
    require(type(cert) is dict and set(cert) ==
            {'schema','input_sha256','steps','allocation','ef1'}, 'wrong certificate fields')
    require(cert['schema'] == 'vessel-divvy/1', 'unknown certificate schema')
    require(cert['input_sha256'] == case.digest(), 'certificate belongs to a different input')
    require(type(cert['steps']) is list, 'steps must be a list')
    values = {a:dict(zip(goods, row)) for a,row in zip(agents,case.values)}
    owners = {}

    def bundles_and_edges():
        bundles = {a:[] for a in agents}
        for g, a in owners.items():
            bundles[a].append(g)
        totals = {a:{b:sum(values[a][g] for g in bundles[b]) for b in agents} for a in agents}
        edges = {a:[b for b in agents if totals[a][b] > totals[a][a]] for a in agents}
        return bundles, totals, edges

    bundles, totals, edges = bundles_and_edges()
    for k, step in enumerate(cert['steps'], 1):
        at = f"step {k}"
        require(type(step) is dict, f"{at}: expected a step object")
        cycle = canonical_cycle(agents, edges)
        if cycle:
            require(step == {'action':'rotate', 'cycle':cycle},
                    f"{at}: expected rotation {cycle!r}")
            # Each old owner gives their entire bundle to the predecessor.
            new_owner = dict(zip(cycle, cycle[-1:] + cycle[:-1]))
            owners = {g:new_owner.get(a,a) for g,a in owners.items()}
        else:
            require(len(owners) < len(goods), f"{at}: extra step after completion")
            good = goods[len(owners)]
            sources = [a for a in agents if all(a not in edges[b] for b in agents)]
            expected = {'action':'give', 'good':good, 'to':sources[0], 'sources':sources}
            require(step == expected, f"{at}: expected {good!r} for {sources[0]!r}, sources {sources!r}")
            owners[good] = sources[0]
        previous_bundles, previous_totals = bundles, totals
        bundles, totals, edges = bundles_and_edges()
        if on_step is not None:
            on_step(k, step, previous_bundles, previous_totals, bundles, totals)

    require(len(owners) == len(goods), 'trace ends with unallocated goods')
    require(not canonical_cycle(agents, edges), 'trace ends with an unresolved envy cycle')
    require(cert['allocation'] == bundles, 'allocation disagrees with replay')
    pairs = [(a,b) for a in agents for b in agents if a != b]
    require(type(cert['ef1']) is list and len(cert['ef1']) == len(pairs), 'wrong EF1 pair count')
    for (a,b), witness in zip(pairs, cert['ef1']):
        own, other = totals[a][a], totals[a][b]
        remove = None
        after = other
        if other > own:
            # Remove each candidate independently and select the lowest remaining total.
            residuals = [(other - values[a][g], g) for g in bundles[b]]
            after, remove = min(residuals, key=lambda pair: pair[0])
        require(after <= own, f"EF1 inequality fails for {a!r} viewing {b!r}")
        expected = {'observer':a, 'holder':b,'own':exact_text(own), 'other':exact_text(other),
                    'remove':remove, 'after':exact_text(after)}
        require(witness == expected, f"incorrect EF1 witness for {a!r} viewing {b!r}")
    return len(pairs)
