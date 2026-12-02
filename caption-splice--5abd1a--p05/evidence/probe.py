"""V0 feasibility experiment. Compare half-open clipping with an enumerated timeline."""
from itertools import product


def outputs(cue, cuts):
    positions = set()
    offset = 0
    for start, end in cuts:
        left = max(start, cue[0])
        right = min(end, cue[1])
        positions.update(range(offset + left - start, offset + right - start))
        offset += end - start
    return positions


spans = [(a, b) for a in range(5) for b in range(a + 1, 6)]
count = 0
for cue, first, second in product(spans, repeat=3):
    cuts = [first, second]
    actual_source = [tick for lo, hi in cuts for tick in range(lo, hi)]
    expected = {i for i, tick in enumerate(actual_source) if cue[0] <= tick < cue[1]}
    assert expected == outputs(cue, cuts)
    count += 1
print(f"{count} reorder/repeat/boundary cases matched a tick-by-tick reference")
