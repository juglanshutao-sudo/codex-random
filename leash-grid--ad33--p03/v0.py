"""Small experiment independent of random generators and third-party modules."""
import json
from frechet import exact, decide

n = 20
base = [(i, 0) for i in range(n)]
results = []
for name, split in [('early', 5), ('middle', 10), ('late', 19), ('same', 20)]:
    displaced = [(i, 2 if i >= split else 0) for i in range(n)]
    optimum = exact(displaced, base)
    reachable, cells, dead = decide(displaced, base, 1)
    assert (optimum <= 1) == reachable
    assert cells == min(n, split + 1) * n
    results.append(dict(case=name, exact_sq=optimum, threshold_sq=1,
                        reachable=reachable, cells=cells, dead_row=dead))
print(json.dumps(results, indent=2))
