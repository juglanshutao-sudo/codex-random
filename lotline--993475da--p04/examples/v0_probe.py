"""V0 hand-replay probe. All four customers arrive together, in input order."""
from collections import deque

service = (6, 1, 3, 1)
free = [0, 0]
lines = [deque(), deque()]
pooled, shortest = [], []
for work in service:
    k = min(range(2), key=lambda i: free[i])
    pooled.append(free[k])
    free[k] += work
    k = min(range(2), key=lambda i: len(lines[i]))
    shortest.append(lines[k][-1] if lines[k] else 0)
    lines[k].append(shortest[-1] + work)
print("customer,work,pooled_wait,shortest_wait")
for n, row in enumerate(zip(service, pooled, shortest), 1):
    print(n, *row, sep=",")
assert pooled == [0, 0, 1, 4] and shortest == [0, 0, 6, 1]
