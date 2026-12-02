"""Noiseless identifiability gate, calculated by direct least squares."""
import json

import numpy as np


def pair(times):
    y = 3 + np.sin(2 * np.pi * .73 * times + .4)
    powers = []
    for f in (.73, .27):
        a = 2 * np.pi * f * times
        x = np.column_stack((np.ones(len(times)), np.cos(a), np.sin(a)))
        fit = x @ np.linalg.lstsq(x, y, rcond=1e-12)[0]
        powers.append(float(1 - np.sum((y-fit)**2) / np.sum((y-y.mean())**2)))
    return {"n": len(times), "true": powers[0], "reflection": powers[1],
            "margin": powers[0]-powers[1]}


def run():
    t = np.arange(33.)
    perturbed = t.copy()
    perturbed[1:-1] += np.random.default_rng(714).uniform(-.25, .25, 31)
    results = {"daily": pair(t), "holes": pair(t[t % 5 != 2]), "jitter": pair(perturbed)}
    results["passed"] = (all(abs(results[k]["margin"]) < 1e-10 for k in ("daily", "holes"))
                         and results["jitter"]["margin"] > .01)
    return results


if __name__ == "__main__":
    observed = run()
    print(json.dumps(observed, indent=2))
    raise SystemExit(0 if observed["passed"] else 1)
