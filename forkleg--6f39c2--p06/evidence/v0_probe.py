"""Small executable experiment, run before the XML CLI was implemented."""
from collections import defaultdict
from statistics import median

# Cumulative seconds; None is an expected control without a punch.
# A and B tie in the first three intervals. D follows another fork.
RUNS = {
    "A": [("31", 10), ("31", 25), ("35", 50), ("31", 80)],
    "B": [("31", 10), ("31", 25), ("35", 50), ("31", 60)],
    "C": [("31", 16), ("31", None), ("35", 49), ("31", 65)],
    "D": [("31", 40), ("31", 80), ("37", 90), ("31", 110)],
}


def probe():
    observed = {}
    naive = defaultdict(list)
    keyed = defaultdict(list)
    for name, points in RUNS.items():
        sequence = tuple(code for code, _ in points)
        previous = last_seen = 0
        for index, (code, elapsed) in enumerate(points, 1):
            duration = None if elapsed is None or previous is None else elapsed - previous
            observed[name, index] = duration
            if duration is not None:
                keyed[sequence, index].append(duration)
            if elapsed is not None:
                naive[code].append(elapsed - last_seen)
                last_seen = elapsed
            previous = elapsed

    first_fork = tuple(code for code, _ in RUNS["A"])
    assert [observed["C", i] for i in range(1, 5)] == [16, None, None, 16]
    assert sorted(keyed[first_fork, 1]) == [10, 10, 16]
    assert median(keyed[first_fork, 4]) == 16
    assert len(naive["31"]) == 11 and median(naive["31"]) == 16
    print("Same final code 31: naive n=11, median=16; A first interval n=3, median=10.")
    print("C second/third intervals: NULL/NULL; skipping the gap invents 33 s.")
    print("C fourth interval: 16 s after a new valid anchor. Hand oracle: PASS.")


if __name__ == "__main__":
    probe()
