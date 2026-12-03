"""Exact small-state study before the large simulated experiment."""
import json
import numpy as np

from spacings import exhaustive_check, score, gaps

if __name__ == "__main__":
    ticks = np.array([7, 0, 0, 1])
    checks = [exhaustive_check(n, k) for n, k in [(4, 4), (3, 5), (5, 3)]]
    print(json.dumps({"oracles": checks, "example_ticks": ticks.tolist(),
                      "gaps": gaps(ticks, 8).tolist(),
                      "rotated_scores": [int(score((ticks + off) % 8, 8)) for off in range(8)]},
                     indent=2))
