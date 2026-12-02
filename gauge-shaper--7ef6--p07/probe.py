"""V0: compare an endpoint-only arithmetic test with bounded row expansion."""
from itertools import product

cases = 0
for start, end, step, slots in product(range(1, 16), range(1, 16), range(1, 5), range(7)):
    direction = 1 if end >= start else -1
    counts = {start}
    for _ in range(slots):
        counts |= {n + direction * step for n in counts if n + direction * step > 0}
    delta = abs(end - start)
    assert (end in counts) == (delta % step == 0 and delta <= step * slots)
    cases += 1
print(f"{cases} bounded replay checks passed")
print("20 to 23, paired edges: unreachable; compatible alternative 20 to 26 in three events")
