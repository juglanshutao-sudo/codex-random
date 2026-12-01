"""Walk undirected OSM ways using endpoint IDs, keeping every way trace."""
from collections import defaultdict


def assemble(ways):
    """Return (node walk, traversal way IDs) rings and endpoint defects."""
    adjacent = defaultdict(list)
    rings = []
    open_ways = set()
    for wid, nodes in sorted(ways.items()):
        if nodes[0] == nodes[-1]:
            rings.append((nodes, [wid]))
        else:
            open_ways.add(wid)
            adjacent[nodes[0]].append(wid)
            adjacent[nodes[-1]].append(wid)

    defects = [
        (node, sorted(edges)) for node, edges in sorted(adjacent.items())
        if len(edges) != 2
    ]
    # A gap blocks its connected component. Independent closed components
    # still provide evidence useful to a mapper repairing this relation.
    pending = [ref for _, refs in defects for ref in refs]
    while pending:
        wid = pending.pop()
        if wid not in open_ways:
            continue
        open_ways.remove(wid)
        nodes = ways[wid]
        pending.extend(adjacent[nodes[0]])
        pending.extend(adjacent[nodes[-1]])

    for start in sorted(open_ways):
        if start not in open_ways:
            continue
        walk = list(ways[start])
        trail = [start]
        open_ways.remove(start)
        while walk[-1] != walk[0]:
            end = walk[-1]
            first, second = adjacent[end]
            following = second if first == trail[-1] else first
            segment = ways[following]
            if segment[0] != end:
                segment = segment[::-1]
            walk.extend(segment[1:])
            trail.append(following)
            open_ways.remove(following)
        rings.append((walk, trail))
    return rings, defects
