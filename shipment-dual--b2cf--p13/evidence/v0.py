"""Two-node contract and rebate experiment; x,y ship east, z returns west."""
from itertools import product


def trial(bounds):
    cost = (5, 1, -3)
    valid = [
        (sum(c * f for c, f in zip(cost, flow)), flow)
        for flow in product(*(range(lo, hi + 1) for lo, hi in bounds))
        if flow[0] + flow[1] - flow[2] == 2
    ]
    return min(valid) if valid else None


bounds = [(1, 3), (0, 3), (0, 1)]
assert trial(bounds) == (4, (1, 2, 1))
# p=(0,1). rc = cost + p[tail] - p[head].
reduced = (4, 0, -2)
dual = 2 + sum(min(lo * r, hi * r) for (lo, hi), r in zip(bounds, reduced))
assert dual == 4
for (lo, hi), x, r in zip(bounds, (1, 2, 1), reduced):
    assert (x == hi or r >= 0) and (x == lo or -r >= 0)
locked = [(1, 1), (0, 0), (1, 1)]
net_capacity = locked[0][1] + locked[1][1] - locked[2][0]
assert trial(locked) is None and 2 - net_capacity == 2
print('optimal flow=(1,2,1) cost=4 dual=4; locked cut net=0 required=2 deficit=2')
