"""Compare hole-filling with all start tuples bounded by the known critical path."""
import itertools
import json
from pathlib import Path

from model import Project
from schedule import audit, schedule

p = Project.read(json.loads(Path("examples/bench.json").read_text()))
s = schedule(p, "tail", trace=True)
legal = []
for starts in itertools.product(*(range(9 - d) for d in p.dur)):
    if any(starts[j] + p.dur[j] > starts[i] for i, ps in enumerate(p.pred) for j in ps):
        continue
    if all(sum(p.demand[i][r] for i, d in enumerate(p.dur) if starts[i] <= t < starts[i]+d)
           <= c for t in range(8) for r, c in enumerate(p.cap)):
        legal.append(dict(zip(p.ids, starts)))
assert legal == [s["start"]] and audit(p, s) == p.bound == 8
order = [(row["job"], row["start"]) for row in s["decisions"]]
assert order.index(("measure", 3)) < order.index(("calibrate", 0))
print(json.dumps(dict(unique_horizon_8=legal, insertion=order, bound=p.bound), indent=2))
