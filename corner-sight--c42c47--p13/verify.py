"""Reproduce every 3x3 wall layer and every ordered floor pair."""
import json
from itertools import product

from geometry import first_hit, walk
from oracle import clip, earliest


def transforms(cell, size):
    x, y = cell
    for _ in range(4):
        yield x, y
        yield size - 1 - x, y
        x, y = size - 1 - y, x


def main():
    points = list(product(range(3), repeat=2))
    indices = {p: i for i, p in enumerate(points)}
    maps = list(zip(*(transforms(p, 3) for p in points)))
    paired = list(product(points, repeat=2))
    fast = {pair: tuple(walk(*pair)) for pair in paired}
    slabs = {pair: {p: clip(*pair, p) for p in points} for pair in paired}
    verdicts = {}
    cases = ties = disagreement = 0
    d4checks = reverse = 0
    for mask in range(512):
        walls = {p for i, p in enumerate(points) if mask >> i & 1}
        for pair in paired:
            if walls.intersection(pair):
                continue
            events = fast[pair]
            # Independently compare the entire event stream, including free cells.
            found = {e.entered: (e.t, 'entered') for e in events}
            found.update({p: (e.t, 'grazed') for e in events for p in e.grazed})
            wanted = {p: (bounds[0], 'entered' if bounds[0] < bounds[1] else 'grazed')
                      for p, bounds in slabs[pair].items() if bounds is not None}
            if found != wanted:
                raise AssertionError((mask, pair, found, wanted))
            outcomes = []
            for policy in ('open', 'closed'):
                hit = first_hit(events, walls, policy)
                expected = earliest([(p, slabs[pair][p]) for p in walls], policy)
                if hit != expected:
                    raise AssertionError((mask, pair, policy, hit, expected))
                verdicts[mask, pair, policy] = hit
                ties += bool(hit and len(hit[1]) >= 2)
                outcomes.append(hit is None)
                cases += 1
            disagreement += outcomes[0] != outcomes[1]
    for (mask, pair, policy), hit in verdicts.items():
        if (verdicts[mask, pair[::-1], policy] is None) != (hit is None):
            raise AssertionError(('reversal', mask, pair, policy))
        reverse += 1
        for transform in maps:
            target_mask = sum(1 << indices[p] for i, p in enumerate(transform) if mask >> i & 1)
            target_pair = tuple(transform[indices[p]] for p in pair)
            expected = None if hit is None else (hit[0], tuple(sorted(transform[indices[p]] for p in hit[1])))
            if expected != verdicts[target_mask, target_pair, policy]:
                raise AssertionError(('D4', mask, pair, policy))
            d4checks += 1
    # Longer shallow/steep slopes exercise repeated equal and unequal crossings.
    longer = 0
    for end in product(range(-8, 9), repeat=2):
        slab_points = product(range(min(0, end[0])-1, max(0, end[0])+2),
                              range(min(0, end[1])-1, max(0, end[1])+2))
        intervals = {p: clip((0, 0), end, p) for p in slab_points}
        events = tuple(walk((0, 0), end))
        for category in ('entered', 'grazed'):
            observed = {(e.t, p) for e in events for p in
                        ((e.entered,) if category == 'entered' else e.grazed)}
            truth = {(r[0], p) for p, r in intervals.items() if r is not None
                     and (r[0] < r[1]) == (category == 'entered')}
            if observed != truth:
                raise AssertionError((end, category))
        longer += 1
    print(json.dumps(dict(wall_layers=512, ordered_floor_pairs=cases//2, policy_cases=cases,
                          clipping_mismatches=0, reversal_checks=reverse, d4_witness_checks=d4checks,
                          simultaneous_first_hits=ties, policy_disagreements=disagreement,
                          larger_signed_displacements=longer), indent=2))


if __name__ == '__main__':
    main()
