"""Lexicographic assignment by integral minimum-cost maximum flow."""
from dataclasses import dataclass

from roster import check_graph, validate


@dataclass
class Arc:
    to: int
    reverse: int
    room: int
    cost: int


def optimize(graph):
    """Each unit is one assignment. At fixed flow, cost counts non-first choices."""
    capacity, preferences = check_graph(graph)
    people = sorted(preferences)
    slots = sorted(capacity)
    source = 0
    person_id = {p: i + 1 for i, p in enumerate(people)}
    slot_id = {s: i + 1 + len(people) for i, s in enumerate(slots)}
    sink = len(people) + len(slots) + 1
    edges = [[] for _ in range(sink + 1)]

    def connect(u, v, room, cost):
        f = Arc(v, len(edges[v]), room, cost)
        b = Arc(u, len(edges[u]), 0, -cost)
        edges[u].append(f)
        edges[v].append(b)
        return f

    choice_edges = {}
    for person in people:
        u = person_id[person]
        connect(source,u,1,0)
        for rank, slot in enumerate(preferences[person]):
            choice_edges[person,slot] = connect(u,slot_id[slot],1,int(rank != 0))
    for slot in slots:
        connect(slot_id[slot],sink,capacity[slot],0)

    while True:
        # Residual reverse arcs can have cost -1. Bellman-Ford handles them.
        dist = [float("inf")] * len(edges)
        prev = [None] * len(edges)
        dist[source] = 0
        for _ in range(len(edges) - 1):
            changed = False
            for u, outgoing in enumerate(edges):
                for i,e in enumerate(outgoing):
                    candidate = dist[u] + e.cost
                    if e.room and candidate < dist[e.to]:
                        dist[e.to] = candidate
                        prev[e.to] = (u,i)
                        changed = True
            if not changed:
                break
        if prev[sink] is None:
            break
        v = sink
        while v != source:
            u,i = prev[v]
            e = edges[u][i]
            e.room -= 1
            edges[v][e.reverse].room += 1
            v = u

    assignment = {p:s for (p,s), edge in choice_edges.items() if not edge.room}
    validate(capacity,preferences,assignment)
    return assignment


if __name__ == "__main__":
    import argparse
    import json
    from roster import read_json, stats

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("graph",help="JSON file with capacity and preferences")
    args = parser.parse_args()
    try:
        graph = read_json(args.graph)
        optimal = optimize(graph)
        print(json.dumps(dict(assignment=optimal,metrics=stats(graph,optimal)),
                         indent=2,ensure_ascii=False))
    except (OSError,ValueError) as exc:
        parser.exit(2,f"optimum: {exc}\n")
