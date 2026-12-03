"""Compute an exact bounded minimum-cost flow or a witness of infeasibility."""
import argparse
from collections import deque
from dataclasses import dataclass
from model import configure_cli_numbers, parse_network, read_json, render_json


def feasible_start(net):
    """Edmonds–Karp after lower-bound elimination. Return flows or a violated cut."""
    n = len(net.supplies)
    source, sink = n, n + 1
    index = {name: i for i, name in enumerate(net.supplies)}
    adjacency = [[] for _ in range(n + 2)]
    target, space = [], []

    def add(tail, head, capacity):
        # Both directions use global indices, also when tail == head.
        edge = len(target)
        adjacency[tail].append(edge)
        adjacency[head].append(edge + 1)
        target.extend((head, tail))
        space.extend((capacity, 0))

    unmet = list(net.supplies.values())
    for arc in net.arcs:
        u, v = index[arc.tail], index[arc.head]
        add(u, v, arc.upper - arc.lower)
        unmet[u] -= arc.lower
        unmet[v] += arc.lower
    required = 0
    for v, balance in enumerate(unmet):
        if balance > 0:
            add(source, v, balance)
            required += balance
        elif balance < 0:
            add(v, sink, -balance)

    sent = 0
    while sent < required:
        parent = [None] * (n + 2)
        parent[source] = -1
        queue = deque([source])
        while queue and parent[sink] is None:
            u = queue.popleft()
            for e in adjacency[u]:
                v = target[e]
                if space[e] > 0 and parent[v] is None:
                    parent[v] = e
                    queue.append(v)
        if parent[sink] is None:
            inside = [name for name, v in index.items() if parent[v] is not None]
            return None, inside
        path = []
        v = sink
        while v != source:
            e = parent[v]
            path.append(e)
            v = target[e ^ 1]
        amount = min(space[e] for e in path)
        for e in path:
            space[e] -= amount
            space[e ^ 1] += amount
        sent += amount
    return [arc.lower + space[2 * i + 1] for i, arc in enumerate(net.arcs)], None


@dataclass(frozen=True)
class Step:
    tail: str
    head: str
    cost: int
    space: int
    arc: int
    sign: int


def improve_or_price(net, flow):
    residual = []
    for i, (arc, x) in enumerate(zip(net.arcs, flow)):
        if x < arc.upper:
            residual.append(Step(arc.tail, arc.head, arc.cost, arc.upper - x, i, 1))
        if x > arc.lower:
            residual.append(Step(arc.head, arc.tail, -arc.cost, x - arc.lower, i, -1))
    # All-zero initialization represents a zero-cost supersource to every component.
    price = dict.fromkeys(net.supplies, 0)
    predecessor = {}
    for _ in net.supplies:
        updated = None
        for edge in residual:
            candidate = price[edge.tail] + edge.cost
            if candidate < price[edge.head]:
                price[edge.head] = candidate
                predecessor[edge.head] = edge
                updated = edge.head
        if updated is None:
            return price
    # A vertex relaxed on pass |V| leads back to a negative predecessor cycle.
    node = updated
    for _ in net.supplies:
        node = predecessor[node].tail
    cycle = []
    start = node
    while True:
        edge = predecessor[node]
        cycle.append(edge)
        node = edge.tail
        if node == start:
            break
    amount = min(edge.space for edge in cycle)
    if sum(edge.cost for edge in cycle) >= 0:
        raise RuntimeError("internal cycle extraction failed")
    for edge in cycle:
        flow[edge.arc] += amount * edge.sign
    return None


def solve(net):
    imbalance = sum(net.supplies.values())
    if imbalance:
        return {"status": "infeasible", "reason": "imbalance", "sum_supply": imbalance}
    flow, inside = feasible_start(net)
    if inside is not None:
        return {"status": "infeasible", "reason": "cut", "inside": inside}
    while True:
        price = improve_or_price(net, flow)
        if price is not None:
            break
    return {"status": "optimal",
            "flow": {a.name: x for a, x in zip(net.arcs, flow)},
            "cost": sum(a.cost * x for a, x in zip(net.arcs, flow)),
            "potential": price}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("network", help="network JSON file, or - for stdin")
    args = parser.parse_args()
    configure_cli_numbers()
    try:
        certificate = solve(parse_network(read_json(args.network)))
    except (ValueError, OSError) as exc:
        parser.exit(2, f"invalid input: {exc}\n")
    try:
        output = render_json(certificate)
    except ValueError as exc:
        parser.exit(2, f"cannot encode certificate: {exc}\n")
    print(output)


if __name__ == "__main__":
    main()
