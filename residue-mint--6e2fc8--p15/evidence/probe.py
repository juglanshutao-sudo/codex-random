"""Core probe: a fixed residue graph, independently checked by bounded reachability."""
import heapq

coins = (6, 9, 20)
m = min(coins)
labels = [float("inf")] * m
labels[0] = 0
queue = [(0, 0)]
while queue:
    value, r = heapq.heappop(queue)
    if labels[r] != value:
        continue
    for coin in coins:
        total = value + coin
        s = total % m
        if total < labels[s]:
            labels[s] = total
            heapq.heappush(queue, (total, s))
reachable = [True] + [False] * 100
for n in range(1, len(reachable)):
    reachable[n] = any(n >= c and reachable[n-c] for c in coins)
assert all(flag == (n >= labels[n % m]) for n, flag in enumerate(reachable))
print("coins", coins, "residue minima", labels)
print("DP membership matches 0..100; Frobenius", max(labels)-m,
      "genus", sum(v//m for v in labels))
