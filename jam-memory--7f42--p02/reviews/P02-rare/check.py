"""Run inside a temporary copy of the frozen project. Supply its path, then output CSV."""
import csv
from pathlib import Path
import sys

import numpy as np

project = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(project))
from src.engine import Ring

engine = Ring()
columns = ["length", "cars", "seed", "steps", "tail",
           "standard_free", "standard_cluster", "slow_free", "slow_cluster", "contrast"]
with Path(sys.argv[2]).open("w", newline="") as handle:
    writer = csv.writer(handle)
    writer.writerow(columns)
    for length in (128, 256):
        effects = []
        for seed in range(312224, 312480):
            distances = []
            for stopped_probability in (0.02, 0.50):
                for clustered in (False, True):
                    travel, _ = engine.run(length, length // 8, 5, 4096, seed, 0.02,
                                           stopped_probability, clustered)
                    distances.append(int(travel[-64:].sum()))
            sf, sj, vf, vj = distances
            effect = ((vf - vj) - (sf - sj)) / (64 * length)
            effects.append(effect)
            writer.writerow([length, length // 8, seed, 4096, 64, *distances, effect])
        values = np.asarray(effects)
        rng = np.random.default_rng(5532)
        bootstrap = values[rng.integers(0, len(values), (20000, len(values)))].mean(axis=1)
        print(length, "N", len(values), "mean", values.mean(), "min", values.min(),
              "max", values.max(), "hits>0.05", int((values > 0.05).sum()),
              "fresh seed-block percentile CI", np.quantile(bootstrap, [0.025, 0.975]))
