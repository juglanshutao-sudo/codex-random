"""Post-review finite-window tail audit, fixed independently of the original 48 runs."""
import argparse
import csv
import json
import math
from pathlib import Path

from src.engine import Ring


def audit(out):
    config = json.loads(Path(__file__).with_name("experiment.json").read_text())
    lengths = config["primary_lengths"]
    engine = Ring()
    out.mkdir(parents=True, exist_ok=True)
    summaries = []
    n, cutoff = 4096, .005
    with (out / "tail.csv").open("w", newline="") as stream:
        rows = csv.writer(stream, lineterminator="\n")
        rows.writerow(["length", "seed", "standard_free", "standard_cluster",
                       "slow_free", "slow_cluster", "contrast"])
        for length in lengths:
            cars, window, steps = length // 8, config["tail"], max(config["horizons"])
            effects = []
            for seed in range(950000, 950000 + n):
                travel = []
                for p in (config["moving_p"], config["stopped_p"]):
                    for clustered in (False, True):
                        values, _ = engine.run(length, cars, config["vmax"], steps, seed,
                                               config["moving_p"], p, clustered)
                        travel.append(int(values[-window:].sum()))
                standard = travel[0] - travel[1]
                slow = travel[2] - travel[3]
                effect = (slow - standard) / (window * length)
                effects.append(effect)
                rows.writerow([length, seed, *travel, effect])
            # For X <= M, E[X] <= c + (M-c) P(X>c).
            # Hoeffding bounds a Bernoulli mean independently of tail shape.
            maximum = 2 * config["vmax"] * cars / length
            hits = sum(x > cutoff for x in effects)
            alpha = .05 / len(lengths)
            upper_probability = min(1., hits / n + math.sqrt(math.log(1 / alpha) / (2*n)))
            summaries.append(dict(length=length, n=n, cutoff=cutoff, hits=hits,
                                  max_observed=max(effects), average=sum(effects)/n,
                                  deterministic_max=maximum,
                                  upper_tail_probability=upper_probability,
                                  upper_mean=cutoff+(maximum-cutoff)*upper_probability))
    output = json.dumps(summaries, indent=2) + "\n"
    (out / "summary.json").write_text(output)
    print(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    audit(parser.parse_args().out)
