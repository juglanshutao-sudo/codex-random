"""Exact minimum-repeat open trail of each connected single-colour component."""
import itertools
import math

import networkx as nx


def open_postman(component):
    """Return route with edge IDs; input is a connected undirected MultiGraph.

    Edge weights are positive integer lengths in declared units. Two zero-cost
    dummy nodes let the matching leave precisely two odd vertices as endpoints.
    An Eulerian component needs no duplication. Colours/components are routed
    separately; this solver makes no claim about global jump ordering.
    """
    if component.number_of_edges() == 0 or not nx.is_connected(component):
        raise ValueError("expected a connected component containing stitches")
    for _, _, data in component.edges(data=True):
        if type(data.get("weight")) is not int or data["weight"] <= 0:
            raise ValueError("weights must be positive integers")
        if "id" not in data:
            raise ValueError("edge needs a source ID")
    odd = sorted(v for v, degree in component.degree if degree % 2)
    augmented = component.copy()
    source = odd[0] if odd else min(component)
    if len(odd) > 2:
        aux = nx.Graph()
        lengths = {}
        paths = {}
        for i, u in enumerate(odd):
            dist, route = nx.single_source_dijkstra(component, u, weight="weight")
            for v in odd[i+1:]:
                lengths[u, v] = dist[v]
                paths[u, v] = route[v]
                aux.add_edge(i, odd.index(v), weight=dist[v])
        dummy = len(odd)
        for i in range(dummy):
            aux.add_edge(i, dummy, weight=0)
            aux.add_edge(i, dummy + 1, weight=0)
        pairs = nx.min_weight_matching(aux, weight="weight")
        if len(pairs)*2 != len(aux):
            raise RuntimeError("matching is not perfect")
        for i, j in sorted(tuple(sorted(pair)) for pair in pairs):
            if j >= dummy:
                source = odd[i]
                continue
            route = paths[odd[i], odd[j]]
            for u, v in itertools.pairwise(route):
                edge = min(component[u][v].values(), key=lambda data: (data["weight"], data["id"]))
                augmented.add_edge(u, v, **dict(edge, repeated=True))
    path = []
    for u, v, k in nx.eulerian_path(augmented, source=source, keys=True):
        data = augmented[u][v][k]
        path.append((u, v, data["id"], bool(data.get("repeated")), data["weight"]))
    return path
