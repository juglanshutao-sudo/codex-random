#!/usr/bin/env python3
"""Compute build capacity from a flat approved BOM and a free-stock snapshot."""
import argparse
from collections import Counter, defaultdict, deque
import json
import sys


def object_pairs(pairs):
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError(f'duplicate JSON key {k!r}')
        obj[k] = v
    return obj


def fields(obj, keys, where):
    if type(obj) is not dict or set(obj) != set(keys):
        raise ValueError(f'{where} must have exactly these fields: {", ".join(keys)}')


def label(value, where):
    if type(value) is not str or not value.strip() or value.strip() != value or not value.isprintable():
        raise ValueError(f'{where} needs a printable, trimmed, nonempty label')
    return value


def integer(value, minimum, where):
    if type(value) is not int or value < minimum:
        raise ValueError(f'{where} must be an integer >= {minimum}')
    return value


def parse(data):
    fields(data, ['requirements', 'stock'], 'snapshot')
    if type(data['requirements']) is not list or not data['requirements']:
        raise ValueError('requirements must be a nonempty list')
    if type(data['stock']) is not list:
        raise ValueError('stock must be a list (use [] for no stock)')
    bom, bins = {}, {}
    for i, row in enumerate(data['requirements']):
        where = f'requirements[{i}]'
        fields(row, ['line', 'per_kit', 'approved'], where)
        line = label(row['line'], where + '.line')
        if line in bom:
            raise ValueError(f'duplicate requirement {line!r}')
        quantity = integer(row['per_kit'], 1, where + '.per_kit')
        values = row['approved']
        if type(values) is not list or not values:
            raise ValueError(where + '.approved needs at least one SKU')
        approved = sorted(label(s, where + '.approved') for s in values)
        if len(approved) != len(set(approved)):
            raise ValueError(where + '.approved contains duplicate SKU')
        bom[line] = quantity, approved
    for i, row in enumerate(data['stock']):
        where = f'stock[{i}]'
        fields(row, ['bin', 'sku', 'available'], where)
        key = label(row['bin'], where + '.bin'), label(row['sku'], where + '.sku')
        if key in bins:
            raise ValueError(f'duplicate bin/SKU pair {key!r}')
        bins[key] = integer(row['available'], 0, where + '.available')
    return dict(sorted(bom.items())), dict(sorted(bins.items()))


def allocation(bom, totals, kits):
    # Layered graph: source -> lines -> approved SKU nodes -> sink.
    # Tagged tuples keep namespaces disjoint even when user labels collide.
    source, sink = ('source',), ('sink',)
    graph = defaultdict(dict)

    def edge(u, v, capacity):
        graph[u][v] = capacity
        graph[v][u] = 0

    demand = kits * sum(q for q, _ in bom.values())
    for line, (q, approved) in bom.items():
        edge(source, ('line', line), kits*q)
        for sku in approved:
            edge(('line', line), ('sku', sku), demand + 1)
    for sku in sorted({s for _, approved in bom.values() for s in approved}):
        edge(('sku', sku), sink, totals[sku])

    filled = 0
    while True:
        parent = {source: None}
        queue = deque([source])
        while queue and sink not in parent:
            u = queue.popleft()
            for v, capacity in graph[u].items():
                if capacity > 0 and v not in parent:
                    parent[v] = u
                    queue.append(v)
        if sink not in parent:
            break
        amount = demand - filled
        v = sink
        while v != source:
            u = parent[v]
            amount = min(amount, graph[u][v])
            v = u
        v = sink
        while v != source:
            u = parent[v]
            graph[u][v] -= amount
            graph[v][u] += amount
            v = u
        filled += amount

    assigned = [(line, sku, graph[('sku', sku)][('line', line)])
                for line, (_, approved) in bom.items() for sku in approved
                if graph[('sku', sku)][('line', line)]]
    witness = None
    if filled < demand:
        lines = [line for line in bom if ('line', line) in parent]
        neighbors = sorted({s for line in lines for s in bom[line][1]})
        required = kits * sum(bom[line][0] for line in lines)
        supply = sum(totals[s] for s in neighbors)
        cut_capacity = demand - required + supply
        if required <= supply or cut_capacity != filled:
            raise RuntimeError('flow/cut certificate mismatch')
        witness = dict(target_kits=kits, lines=lines, approved_stock={s: totals[s] for s in neighbors},
                       required=required, available=supply, deficit=required-supply,
                       total_demand=demand, min_cut_capacity=cut_capacity, max_filled=filled,
                       partial_assignment=[dict(line=line, sku=s, quantity=q) for line, s, q in assigned])
    return assigned, witness


def physical_picks(assigned, bins):
    locations = defaultdict(deque)
    for (place, sku), quantity in bins.items():
        if quantity:
            locations[sku].append([place, quantity])
    picks = []
    for line, sku, needed in assigned:
        while needed:
            location = locations[sku][0]
            take = min(needed, location[1])
            picks.append(dict(line=line, sku=sku, bin=location[0], quantity=take))
            needed -= take
            location[1] -= take
            if location[1] == 0:
                locations[sku].popleft()
    return picks


def restock_plan(bom, bins, partial, witness):
    """Complete a maximum original-stock flow by adding one unit per open slot."""
    target = witness['target_kits']
    picks = physical_picks(partial, bins)
    filled = Counter()
    additions = Counter()
    for line, _, quantity in partial:
        filled[line] += quantity
    receiving_bin = 'Proposed receipts'
    bin_names = {place for place, _ in bins}
    while receiving_bin in bin_names:
        receiving_bin += '+'
    for line, (per_kit, approved) in bom.items():
        remaining = target * per_kit - filled[line]
        if remaining:
            sku = approved[0]
            additions[sku] += remaining
            picks.append(dict(line=line, sku=sku, bin=receiving_bin, quantity=remaining))
    return dict(target_kits=target, receiving_bin=receiving_bin, add_by_sku=dict(sorted(additions.items())),
                minimum_added_units=sum(additions.values()), next_pick_list=picks)


def solve(snapshot, replenish=False):
    bom, bins = parse(snapshot)
    totals = Counter()
    for (_, sku), quantity in bins.items():
        totals[sku] += quantity
    lo = 0
    hi = min(sum(totals[s] for s in approved)//q for q, approved in bom.values()) + 1
    while lo+1 < hi:
        mid = (lo+hi)//2
        if allocation(bom, totals, mid)[1] is None:
            lo = mid
        else:
            hi = mid
    assigned, _ = allocation(bom, totals, lo)
    partial, witness = allocation(bom, totals, lo+1)
    if witness is None:
        raise RuntimeError('capacity upper bound was feasible')
    result = dict(complete_kits=lo, pick_list=physical_picks(assigned, bins), next_kit_shortage=witness)
    if replenish:
        result['replenishment'] = restock_plan(bom, bins, partial, witness)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot', help='UTF-8 JSON file or - for stdin')
    parser.add_argument('--replenish', action='store_true',
                        help='include a minimum-unit what-if restock and picks for one more kit')
    args = parser.parse_args()
    try:
        if args.snapshot == '-':
            data = json.load(sys.stdin, object_pairs_hook=object_pairs)
        else:
            with open(args.snapshot, encoding='utf-8') as f:
                data = json.load(f, object_pairs_hook=object_pairs)
        print(json.dumps(solve(data, args.replenish), indent=2, ensure_ascii=False))
    except (ValueError, OSError, RecursionError) as e:
        parser.exit(2, f'kit: {e}\n')


if __name__ == '__main__':
    main()
