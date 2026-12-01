"""A standalone V0 check, deliberately limited to a hand-solvable tie example."""
from bisect import bisect_left, bisect_right

data = [-2, 0, 0, 0, 7]
for rank, returned, expected in [(3, 0, 0), (1, 0, 1), (5, 0, 1), (2, 7, 3)]:
    occupied = [i for i, value in enumerate(data, 1) if value == returned]
    direct = min(abs(rank - i) for i in occupied)
    low, high = bisect_left(data, returned) + 1, bisect_right(data, returned)
    loss = max(0, low - rank, rank - high)
    assert direct == loss == expected
    print(f"rank={rank} value={returned} interval=[{low},{high}] loss={loss}")
