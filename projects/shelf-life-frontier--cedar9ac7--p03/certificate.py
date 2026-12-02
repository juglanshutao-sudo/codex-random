"""Independently audit a shelf.py report against its scenario (at most 12 orders)."""
import argparse
from collections import deque
import json
from pathlib import Path
import sys
from shelf import parse


def feasible(lots, orders, chosen):
    """Integral bipartite max flow, optimized for small independent certificates."""
    sink = 1 + len(lots) + len(orders)
    residual = [{} for _ in range(sink + 1)]

    def edge(a, b, capacity):
        residual[a][b] = capacity
        residual[b][a] = 0

    required = 0
    for i, lot in enumerate(lots, 1):
        edge(0, i, lot.qty)
    for j, order in enumerate(orders):
        if chosen & (1 << j):
            node = 1 + len(lots) + j
            edge(node, sink, order.qty)
            required += order.qty
            for i, lot in enumerate(lots, 1):
                if lot.arrival <= order.day < lot.expiry and order.day + order.life <= lot.expiry:
                    edge(i, node, order.qty)
    shipped = 0
    while shipped < required:
        parent = {0: -1}
        queue = deque([0])
        while queue and sink not in parent:
            a = queue.popleft()
            for b, capacity in residual[a].items():
                if capacity and b not in parent:
                    parent[b] = a
                    queue.append(b)
        if sink not in parent:
            return False
        b = sink
        flow = required - shipped
        while b:
            a = parent[b]
            flow = min(flow, residual[a][b])
            b = a
        b = sink
        while b:
            a = parent[b]
            residual[a][b] -= flow
            residual[b][a] += flow
            b = a
        shipped += flow
    return True


def verify_path(lots, orders, path, policy=None):
    available = {lot.id: lot.qty for lot in lots}
    by_id = {lot.id: lot for lot in lots}
    missed = 0
    if len(path["orders"]) != len(orders):
        raise ValueError("wrong number of order rows")
    for row, order in zip(path["orders"], orders):
        if row["id"] != order.id or row["day"] != order.day or type(row["accepted"]) is not bool:
            raise ValueError("order identity or event type mismatch")
        draw = row["from"]
        if not isinstance(draw, dict):
            raise ValueError("allocation must be a mapping")
        if policy is not None:
            eligible = [lot for lot in lots if lot.arrival <= order.day < lot.expiry
                        and lot.expiry - order.day >= order.life]
            ordered = sorted(eligible, key=lambda lot: (lot.expiry, lot.id))
            expected_draw = {}
            needed = order.qty
            for lot in ordered:
                units = min(needed, available[lot.id])
                if units:
                    expected_draw[lot.id] = units
                    needed -= units
            if needed:
                expected_draw.clear()
            if policy == "reserve_1" and order.qty >= 2:
                durable = [lot.id for lot in lots if lot.arrival <= order.day
                           and lot.expiry >= order.day + 2]
                durable_used = sum(expected_draw.get(lot_id, 0) for lot_id in durable)
                durable_before = sum(available[lot_id] for lot_id in durable)
                if durable_used and durable_used == durable_before:
                    expected_draw.clear()
            if draw != expected_draw:
                raise ValueError(f"{policy} policy decision does not match inventory")
        for label, qty in draw.items():
            lot = by_id[label]
            if type(qty) is not int or qty <= 0 or qty > available[label]:
                raise ValueError("invalid inventory allocation")
            if not (lot.arrival <= order.day < lot.expiry and lot.expiry >= order.day + order.life):
                raise ValueError("ineligible lot")
            available[label] -= qty
        if sum(draw.values()) != (order.qty if row["accepted"] else 0):
            raise ValueError("order quantity mismatch")
        missed += not row["accepted"]
    point = (missed, sum(available.values()))
    if type(path["missed_orders"]) is not int or type(path["expired_units"]) is not int:
        raise ValueError("outcome metrics must be integers")
    if not isinstance(path["expired_by_lot"], dict) or any(
            type(qty) is not int for qty in path["expired_by_lot"].values()):
        raise ValueError("expired counts must be integers")
    if (path["missed_orders"], path["expired_units"]) != point or available != path["expired_by_lot"]:
        raise ValueError("reported outcomes disagree with allocations")
    return point


def verify(data, report):
    lots, orders = parse(data)
    if len(orders) > 12:
        raise ValueError("independent exhaustive auditor supports at most 12 orders")
    verify_path(lots, orders, report["fefo"], "fefo")
    verify_path(lots, orders, report["reserve_1"], "reserve_1")
    reported = [verify_path(lots, orders, row) for row in report["frontier"]]
    potential = set()
    total = sum(lot.qty for lot in lots)
    for mask in range(1 << len(orders)):
        if feasible(lots, orders, mask):
            qty = sum(o.qty for j, o in enumerate(orders) if mask & (1 << j))
            potential.add((len(orders) - mask.bit_count(), total - qty))
    expected = {p for p in potential if not any(q != p and q[0] <= p[0] and q[1] <= p[1]
                                                 for q in potential)}
    if len(reported) != len(expected) or set(reported) != expected:
        raise ValueError("reported frontier differs from independently feasible frontier")
    return {"subsets_checked": 1 << len(orders), "distinct_feasible_outcomes": len(potential),
            "frontier": sorted(expected), "allocation_witnesses_checked": len(reported) + 2}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", type=Path)
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    try:
        inputs = [json.loads(p.read_text(encoding="utf-8")) for p in (args.scenario, args.report)]
        print(json.dumps(verify(*inputs), indent=2))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"certificate: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
