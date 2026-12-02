"""Traceable exact and online shelf-life allocation on small integer instances."""
import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import sys


@dataclass(frozen=True)
class Lot:
    id: str
    arrival: int
    expiry: int
    qty: int


@dataclass(frozen=True)
class Order:
    id: str
    day: int
    qty: int
    life: int


def records(rows, cls, count_limit):
    if not isinstance(rows, list) or len(rows) > count_limit:
        raise ValueError(f"{cls.__name__}: expected a list of at most {count_limit}")
    seen = set()
    result = []
    for i, row in enumerate(rows):
        if not isinstance(row, dict) or row.keys() != cls.__annotations__.keys():
            raise ValueError(f"{cls.__name__} {i}: fields must be {list(cls.__annotations__)}")
        label = row["id"]
        if not isinstance(label, str) or not label.strip() or label in seen:
            raise ValueError(f"{cls.__name__} {i}: require a unique nonempty id")
        seen.add(label)
        for key, value in row.items():
            if key != "id" and (type(value) is not int or value < 0):
                raise ValueError(f"{label}.{key}: expected nonnegative integer")
        if row["qty"] == 0:
            raise ValueError(f"{label}: quantity must be positive")
        result.append(cls(**row))
    return tuple(result)


def parse(data):
    if not isinstance(data, dict) or set(data) != {"lots", "orders"}:
        raise ValueError("expected an object containing lots and orders")
    lots = records(data["lots"], Lot, 32)
    orders = records(data["orders"], Order, 20)
    if any(lot.arrival >= lot.expiry for lot in lots):
        raise ValueError("expiry must follow arrival")
    if any(a.day > b.day for a, b in zip(orders, orders[1:])):
        raise ValueError("orders must appear in chronological order")
    return tuple(sorted(lots, key=lambda lot: (lot.expiry, lot.id))), orders


def take(lots, stock, order):
    """Earliest-expiring eligible units for one whole order, or None."""
    next_stock = list(stock)
    left = order.qty
    for i, lot in enumerate(lots):
        if lot.arrival <= order.day < lot.expiry and lot.expiry - order.day >= order.life:
            draw = min(left, stock[i])
            next_stock[i] -= draw
            left -= draw
            if not left:
                return tuple(next_stock)
    return None


def online(lots, orders, reserve):
    stock = tuple(lot.qty for lot in lots)
    mask = 0
    for i, order in enumerate(orders):
        new = take(lots, stock, order)
        if new is None:
            continue
        if reserve and order.qty >= 2:
            durable = [j for j, lot in enumerate(lots)
                       if lot.arrival <= order.day and lot.expiry - order.day >= 2]
            if sum(new[j] for j in durable) < 1 and any(stock[j] > new[j] for j in durable):
                continue
        stock = new
        mask |= 1 << i
    return mask


def exact(lots, orders, force_index=None, force_accept=None):
    """Map Pareto (missed orders, expired units) -> accepted order bit mask."""
    states = {tuple(lot.qty for lot in lots): 0}
    peak_states = 1
    expanded = 0
    for i, order in enumerate(orders):
        if i == force_index and force_accept is False:
            continue
        next_states = {} if i == force_index and force_accept else dict(states)
        expanded += len(states)
        if expanded > 400_000:
            raise ValueError("exact search exceeded 400000 state expansions; reduce the scenario")
        for stock, mask in states.items():
            new = take(lots, stock, order)
            if new is None:
                continue
            accepted = mask | (1 << i)
            if new not in next_states or accepted.bit_count() > next_states[new].bit_count():
                next_states[new] = accepted
        states = next_states
        peak_states = max(peak_states, len(states))
    points = {}
    for stock, mask in states.items():
        key = (len(orders) - mask.bit_count(), sum(stock))
        points.setdefault(key, mask)
    front = {}
    best_waste = None
    for point in sorted(points):
        if best_waste is None or point[1] < best_waste:
            front[point] = points[point]
            best_waste = point[1]
    return front, {"expanded": expanded, "peak_states": peak_states}


def trace(lots, orders, mask):
    stock = tuple(lot.qty for lot in lots)
    rows = []
    for i, order in enumerate(orders):
        allocation = {}
        if mask & (1 << i):
            new = take(lots, stock, order)
            if new is None:
                raise AssertionError("infeasible accepted order")
            allocation = {lot.id: before-after for lot, before, after in zip(lots, stock, new)
                          if before != after}
            stock = new
        rows.append({"id": order.id, "day": order.day, "accepted": bool(allocation), "from": allocation})
    return {"missed_orders": len(orders)-mask.bit_count(), "expired_units": sum(stock),
            "expired_by_lot": {lot.id: q for lot, q in zip(lots, stock)}, "orders": rows}


def solve(data):
    lots, orders = parse(data)
    front, diagnostics = exact(lots, orders)
    return {"fefo": trace(lots, orders, online(lots, orders, False)),
            "reserve_1": trace(lots, orders, online(lots, orders, True)),
            "frontier": [trace(lots, orders, mask) for mask in front.values()],
            "search": diagnostics}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", type=Path, help="JSON scenario (see demo.json)")
    args = parser.parse_args()
    try:
        print(json.dumps(solve(json.loads(args.scenario.read_text(encoding="utf-8"))), indent=2))
    except (OSError, ValueError) as exc:
        print(f"shelf: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
