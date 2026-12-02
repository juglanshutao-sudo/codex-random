#!/usr/bin/env python3
"""Check both sides of a capacity certificate against the exact input snapshot."""
import argparse
from collections import Counter
import json
from kit import parse, object_pairs, integer, label


def check(ok, message):
    if not ok:
        raise ValueError(message)


def audit(snapshot, result, require_replenishment=False):
    bom, bins = parse(snapshot)
    stock = Counter()
    for (_, sku), qty in bins.items():
        stock[sku] += qty
    kits = integer(result['complete_kits'], 0, 'complete_kits')
    target = kits + 1
    witness = result['next_kit_shortage']
    check(integer(witness['target_kits'], 1, 'target_kits') == target, 'wrong failed target')

    def assignments(rows, limit, physical):
        used, by_line = Counter(), Counter()
        check(isinstance(rows, list), 'assignments must be a list')
        for row in rows:
            line, sku = row['line'], row['sku']
            check(line in bom and sku in bom[line][1], 'unapproved pick')
            q = integer(row['quantity'], 1, 'quantity')
            key = (row['bin'], sku) if physical else sku
            used[key] += q
            check(used[key] <= limit.get(key, 0), 'stock exceeded')
            by_line[line] += q
        return by_line

    picked = assignments(result['pick_list'], bins, True)
    check(all(picked[line] == kits*q for line, (q, _) in bom.items()), 'pick list misses demand')
    partial = assignments(witness['partial_assignment'], stock, False)
    check(all(partial[line] <= target*q for line, (q, _) in bom.items()), 'partial flow exceeds demand')
    lines = witness['lines']
    check(type(lines) is list and lines and set(lines) <= bom.keys() and len(set(lines)) == len(lines),
          'invalid witness line set')
    neighbors = {sku for line in lines for sku in bom[line][1]}
    approved = witness['approved_stock']
    check(set(approved) == neighbors and all(integer(approved[s], 0, 'stock') == stock[s] for s in neighbors),
          'wrong neighbor inventory')
    available = sum(stock[s] for s in neighbors)
    required = target * sum(bom[line][0] for line in lines)
    demand = target * sum(q for q, _ in bom.values())
    cut = demand - required + available
    check(required > available and sum(partial.values()) == cut, 'invalid flow/cut equality')
    for field, expected in dict(required=required, available=available, deficit=required-available,
                                total_demand=demand, min_cut_capacity=cut, max_filled=cut).items():
        check(integer(witness[field], 0, field) == expected, f'wrong {field}')

    if require_replenishment or 'replenishment' in result:
        plan = result['replenishment']
        check(integer(plan['target_kits'], 1, 'restock target') == target, 'wrong restock target')
        place = label(plan['receiving_bin'], 'receiving_bin')
        check(all(b != place for b, _ in bins), 'receiving bin overlaps original inventory')
        additions = plan['add_by_sku']
        check(type(additions) is dict, 'add_by_sku must be an object')
        extended = dict(bins)
        for sku, qty in additions.items():
            extended[place, sku] = integer(qty, 1, 'restock quantity')
        units = integer(plan['minimum_added_units'], 1, 'minimum_added_units')
        check(sum(additions.values()) == units == demand-cut, 'restock count misses certified minimum')
        next_picks = assignments(plan['next_pick_list'], extended, True)
        check(all(next_picks[line] == target*q for line, (q, _) in bom.items()),
              'next pick list misses demand')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('result')
    parser.add_argument('--require-replenishment', action='store_true',
                        help='reject plans that omit the restock proof')
    args = parser.parse_args()
    try:
        docs = []
        for path in (args.snapshot, args.result):
            with open(path, encoding='utf-8') as handle:
                docs.append(json.load(handle, object_pairs_hook=object_pairs))
        audit(*docs, require_replenishment=args.require_replenishment)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError) as exc:
        parser.exit(2, f'audit: {exc}\n')
    print('Verified feasible bin picks and next-target flow/cut equality.')
    if 'replenishment' in docs[1]:
        print('Verified minimum added units and complete next-target bin picks.')


if __name__ == '__main__':
    main()
