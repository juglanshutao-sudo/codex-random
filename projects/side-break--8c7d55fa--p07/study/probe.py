"""Bounded feasibility check; two arithmetic descriptions of track-side accounting."""
from itertools import product


def by_slices(times, gaps, split):
    return (sum(times[:split]) + sum(gaps[:split - 1]),
            sum(times[split:]) + sum(gaps[split:]))


def by_clock(times, gaps, split):
    clocks = [0, 0]
    for i, duration in enumerate(times):
        side = int(i >= split)
        if i not in (0, split):
            clocks[side] += gaps[i - 1]
        clocks[side] += duration
    return tuple(clocks)


cases = cuts = blocked = 0
for count in range(2, 6):
    for times in product((1, 3), repeat=count):
        for gaps in product((0, 2), repeat=count - 1):
            for locks in product((False, True), repeat=count - 1):
                cases += 1
                for split in range(1, count):
                    if locks[split - 1]:
                        blocked += 1
                        continue
                    first = by_slices(times, gaps, split)
                    second = by_clock(times, gaps, split)
                    assert first == second
                    assert sum(second) == sum(times) + sum(gaps) - gaps[split - 1]
                    cuts += 1
print(f"albums={cases} legal_cuts={cuts} protected_cuts={blocked} mismatches=0")
assert by_clock([420, 180], [0], 1) == (420, 180)
print("Cassette Express example: 7:00, 3:00 -> minimum equal-sided stock 14:00")
