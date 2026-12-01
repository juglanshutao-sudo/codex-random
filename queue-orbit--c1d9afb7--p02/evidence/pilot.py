"""Small integer-tick oracle on quarter-unit input; isolated from the main sampler."""
import json

trace = [(0, "H", 0), (1, "L", 1)] + [(2+4*i, "H", i+2) for i in range(64)]
report = {}
for policy in ("fifo", "strict", "aging"):
    jobs = list(trace)
    low_start = None
    for tick in range(0, 4*len(trace), 4):
        available = [j for j in jobs if j[0] <= tick]
        def key(job):
            arrival, cls, seq = job
            lower = cls == "L" and (policy == "strict" or
                    (policy == "aging" and tick-arrival < 48))
            return lower, arrival, seq
        chosen = min(available, key=key)
        jobs.remove(chosen)
        if chosen[1] == "L":
            low_start = tick/4
    report[policy] = low_start
print(json.dumps(report, indent=2))
assert report == {"fifo": 1, "strict": 65, "aging": 13}
