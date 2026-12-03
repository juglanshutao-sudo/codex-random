"""V0. Hand fixture with explicit refresh, departure and arrival events."""
from bisect import bisect_right

# Deliberately include a completion between the broadcast and the next arrival.
JOBS = [
    (0.0, 1.5, (0, 1)), (0.1, 0.1, (0, 1)), (0.2, 1.0, (1, 0)),
    (1.7, 0.1, (0, 1)), (1.8, 0.1, (0, 1)), (2.0, 0.2, (0, 1)),
]


def probe(jobs=JOBS):
    ends = [[], []]
    snapshots = []
    next_refresh = 0
    assignments = []
    for time, duration, preference in jobs:
        while next_refresh <= time:
            lengths = [len(q) - bisect_right(q, next_refresh) for q in ends]
            snapshots.append((next_refresh, lengths))
            next_refresh += 1
        server = min(preference, key=lengths.__getitem__)
        start = max(time, ends[server][-1] if ends[server] else time)
        ends[server].append(start + duration)
        assignments.append(server)
    return snapshots, assignments


if __name__ == "__main__":
    snapshots, assignments = probe()
    assert snapshots == [(0, [0, 0]), (1, [2, 1]), (2, [0, 0])]
    assert assignments == [0, 0, 1, 1, 1, 0]
    print("broadcasts", snapshots)
    print("routed", assignments)
    print("PASS: t=1.7 still sees two jobs on server 0 at t=1, despite both completions")
