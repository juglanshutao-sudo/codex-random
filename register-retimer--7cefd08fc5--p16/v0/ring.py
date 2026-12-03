"""Exhaustively place a conserved number of registers on a single ring."""
from itertools import product
import json


def placements(delays, total):
    for counts in product(range(total + 1), repeat=len(delays)):
        if sum(counts) != total:
            continue
        worst = 0
        for start in range(len(delays)):
            pos, delay = start, delays[start]
            while counts[pos] == 0:
                pos = (pos + 1) % len(delays)
                delay += delays[pos]
            worst = max(worst, delay)
        yield worst, counts


if __name__ == "__main__":
    tested = sorted(placements([3, 2, 3, 2], 2))
    assert len(tested) == 10 and tested[0][0] == 5
    print(json.dumps({"placements": len(tested), "best": tested[0], "worst": tested[-1],
                      "target_4_feasible": any(t <= 4 for t, _ in tested)}, indent=2))
