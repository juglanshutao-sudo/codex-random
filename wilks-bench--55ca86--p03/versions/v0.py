"""First experiment. Standard library only. Rerun from the project directory."""
import json
import math
import random

p = 0.95
trials = 20_000
rng = random.Random(34009)
cases = {
    "60_independent_max": (60, lambda x: x, 1 - p**60),
    "20_times_3_pooled_max": (20, lambda x: x, 1 - p**20),
    "60_floor_as_latent": (60, lambda x: math.floor(x * 10) / 10, 0.0),
    "60_cell_upper_as_latent": (60, lambda x: (math.floor(x * 10) + 1) / 10, 1 - 0.9**60),
}
if __name__ == "__main__":
    counts = dict.fromkeys(cases, 0)
    for _ in range(trials):
        values = [rng.random() for _ in range(60)]
        for name, (n, endpoint, _) in cases.items():
            counts[name] += int(endpoint(max(values[:n])) >= p)
    rows = {}
    for name, (_, _, truth) in cases.items():
        estimate = counts[name] / trials
        error = math.sqrt(truth * (1 - truth) / trials)
        assert abs(estimate - truth) <= 5 * error
        rows[name] = dict(successes=counts[name], estimate=estimate, analytic=truth)
    print(json.dumps(dict(seed=34009, trials=trials, results=rows), indent=2))
