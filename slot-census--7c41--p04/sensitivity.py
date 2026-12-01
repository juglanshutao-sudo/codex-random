"""Exploratory held-out fixed-frame comparator and Schoute backlog diagnostics."""
import argparse
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean

import numpy as np

from slot_census import interval, simulate, write_csv


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    candidates = [4, 8, 16, 32, 64, 128, 256, 512]
    train = range(2000, 2032)
    test = range(128)
    tuning_rows, pairs, estimates, results = [], [], [], []
    for n in [4, 16, 32, 64, 128, 512]:
        scores = {}
        for length in candidates:
            costs = [simulate(n, s, "fixed", fixed_after_first=length)[0]["cost"] for s in train]
            scores[length] = sum(costs)
            tuning_rows.append(dict(population=n, fixed_length=length, train_cost_sum=sum(costs),
                                    samples=len(costs), mean_cost=mean(costs)))
        length = min(candidates, key=lambda f: (scores[f], f))
        delta = []
        diagnostics = defaultdict(list)
        for seed in test:
            tuned = simulate(n, seed, "fixed", fixed_after_first=length)[0]
            schoute, frames = simulate(n, seed, "schoute", trace=True)
            change = schoute["cost"] - tuned["cost"]
            delta.append(change)
            pairs.append(dict(population=n, seed=seed, fixed_length=length, fixed_cost=tuned["cost"],
                              schoute_cost=schoute["cost"], delta=change, fixed_completed=tuned["completed"],
                              schoute_completed=schoute["completed"]))
            for frame in frames:
                error = frame["estimate_error"]
                if error is not None:
                    diagnostics[frame["round"]].append(error)
        for rnd, values in sorted(diagnostics.items()):
            estimates.append(dict(population=n, round=rnd, nonterminal_frames=len(values),
                                  mean_error=mean(values), mean_abs_error=mean(map(abs, values))))
        arr = np.array(delta)
        idx = np.random.Generator(np.random.PCG64(25043)).integers(0,len(arr),(4000,len(arr)))
        results.append(dict(population=n, fixed_length=length, test_mean_extra_slots=mean(delta),
                            ci95=interval(arr[idx].mean(axis=1)),
                            wins=sum(d < 0 for d in delta), ties=delta.count(0), losses=sum(d > 0 for d in delta)))
    write_csv(out/"fixed-training.csv", tuning_rows)
    write_csv(out/"heldout-pairs.csv", pairs)
    write_csv(out/"backlog-error.csv", estimates)
    report = dict(candidates=candidates, train_seeds=[train.start,train.stop-1],
                  test_seeds=[test.start,test.stop-1], common_initial_frame=32,
                  budget=4096, tie_break="shorter length", comparator="constant frame after first probe",
                  endpoint="Schoute cost minus selected fixed cost, test seeds", results=results)
    (out/"sensitivity.json").write_text(json.dumps(report, indent=2)+"\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    run(parser.parse_args().directory)
