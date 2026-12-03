"""Kernel experiment: ascending sums vs an independent search over sums."""
from collections import deque
from itertools import combinations


def witnesses(limit, coins):
    made = {0: ()}
    for coin in coins:
        for total in range(coin, limit + 1):
            if total not in made and total - coin in made:
                made[total] = made[total - coin] + (coin,)
    return made


def breadth_first(limit, coins):
    seen = {0}
    queue = deque([0])
    while queue:
        base = queue.popleft()
        for coin in coins:
            total = base + coin
            if total <= limit and total not in seen:
                queue.append(total)
                seen.add(total)
    return seen


if __name__ == "__main__":
    count = 0
    for cap in range(1, 11):
        for size in range(cap):
            for coins in combinations(range(2, cap + 1), size):
                found = witnesses(cap, coins)
                assert set(found) == breadth_first(cap, coins)
                assert all(sum(parts) == n and set(parts) <= set(coins)
                           for n, parts in found.items())
                count += 1
    print(count, "subsets match BFS and have valid witnesses.")
    assert witnesses(12, [4])[12] == (4, 4, 4)
    print("With coin 4 only, 12 =", witnesses(12, [4])[12])
