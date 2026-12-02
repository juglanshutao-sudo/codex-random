"""Independent, all-at-zero two-queue check of the DRR recurrence."""
from collections import deque

queues = [deque([200, 700]), deque([500, 500])]
credit = [0, 0]
sent = []
for visit in range(4):
    i = visit % 2
    credit[i] += 500
    while queues[i] and queues[i][0] <= credit[i]:
        size = queues[i].popleft()
        credit[i] -= size
        sent.append((i, size))
    if not queues[i]:
        credit[i] = 0
    print(f"visit={visit+1} queue={i} retained_credit={credit[i]} sent={sent[-1]}")
assert sent == [(0, 200), (1, 500), (0, 700), (1, 500)]
assert credit == [0, 0]
