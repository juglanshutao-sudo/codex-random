"""Replicate the practice review's Hall-subset and damaged-certificate probes."""
from copy import deepcopy
from itertools import combinations
from random import Random
from audit import audit
from kit import solve


def hall_limit(snapshot):
    lines = snapshot['requirements']
    ratios = []
    for size in range(1, len(lines) + 1):
        for group in combinations(lines, size):
            approved = {sku for row in group for sku in row['approved']}
            available = sum(row['available'] for row in snapshot['stock'] if row['sku'] in approved)
            ratios.append(available // sum(row['per_kit'] for row in group))
    return min(ratios)


def run():
    rng = Random(8152)
    skus = list('ABCDE')
    for i in range(36):
        snapshot = dict(requirements=[dict(line=str(j), per_kit=rng.randrange(1, 5),
                                           approved=rng.sample(skus, rng.randint(1, 4)))
                                      for j in range(3+i%4)],
                        stock=[dict(bin=b, sku=s, available=rng.randrange(7)) for s in skus for b in '123'])
        plan = solve(snapshot)
        assert plan['complete_kits'] == hall_limit(snapshot)
        audit(snapshot, plan)
        broken = deepcopy(plan)
        broken['next_kit_shortage']['deficit'] += 1
        try:
            audit(snapshot, broken)
        except ValueError as exc:
            assert str(exc) == 'wrong deficit'
        else:
            raise AssertionError('Accepted a corrupted deficit')
    print('V2: 36 Hall-subset oracle matches on 3–6 lines, 5 SKUs, 3 bins; 36 damaged certificates rejected')


if __name__ == '__main__':
    run()
