"""Find a common state where a single handshake forces one of two outcomes."""
from dataclasses import dataclass
from typing import Optional

from language import terminal_certificate


@dataclass
class ForcedPath:
    outcome: str
    steps: int
    edge: Optional[dict]


def event(edge):
    return {k: edge[k] for k in ("send", "receive", "channel")}


def find_fork(graph):
    nodes = graph["nodes"]
    outgoing = [[] for _ in nodes]
    parents = [None] * len(nodes)
    for edge in graph["edges"]:
        outgoing[edge["from"]].append(edge)
        if parents[edge["to"]] is None:
            parents[edge["to"]] = edge

    # Each event consumes exactly two actions. BFS IDs therefore form a
    # topological order; every child's possible futures have been checked first.
    forced = [None] * len(nodes)
    earliest = None
    for node in reversed(nodes):
        index = node["id"]
        if node["status"] in ("deadlock", "complete"):
            forced[index] = ForcedPath(node["status"], 0, None)
            continue
        shortest = {}
        covered = node["omitted_edges"] == 0
        for edge in outgoing[index]:
            tail = forced[edge["to"]]
            if tail is None:
                covered = False
                continue
            previous = shortest.get(tail.outcome)
            if previous is None or tail.steps + 1 < previous.steps:
                shortest[tail.outcome] = ForcedPath(tail.outcome, tail.steps + 1, edge)
        if len(shortest) == 2:
            # Other options at this node may remain unexplored. The futures
            # below the two selected alternatives must each be fully covered.
            earliest = index, shortest
        elif covered and len(shortest) == 1:
            forced[index] = next(iter(shortest.values()))

    report = {"program": graph["program"], "search": graph["search"], "limit": graph["limit"],
              "status": "unknown" if graph["search"] == "truncated" else "absent", "fork": None}
    if earliest is None:
        return report
    index, alternatives = earliest
    prefix = []
    cursor = index
    while parents[cursor] is not None:
        edge = parents[cursor]
        prefix.append(event(edge))
        cursor = edge["from"]
    prefix.reverse()
    branches = {}
    for kind in ("deadlock", "complete"):
        edge = alternatives[kind].edge
        history = prefix.copy()
        while edge is not None:
            history.append(event(edge))
            cursor = edge["to"]
            edge = forced[cursor].edge
        branches[kind] = terminal_certificate(graph["program"], kind, history, nodes[cursor]["pc"])
    report.update(status="found", fork={"pc": nodes[index]["pc"], "prefix": prefix, "branches": branches})
    return report
