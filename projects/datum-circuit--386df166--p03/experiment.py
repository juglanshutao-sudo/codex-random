"""Paired experiments in a five-point leveling network. All simulated quantities are mm."""
import argparse
import json
from pathlib import Path
import random
from math import sqrt
from levelnet import Network, dot

EXAMPLE = Path(__file__).parent / "examples" / "field.json"
TRUTH = dict(A=0., B=1200., C=450., D=900., E=310.)


def run(trials, seed, equal=False, fault=None):
    survey = json.loads(EXAMPLE.read_text())
    if equal:
        for edge in survey["edges"]:
            edge["sigma_mm"] = 1.
    net = Network(survey)
    gains = dict(tree=net.tree, ols=net.fit_operator(False), wls=net.fit_operator(True))
    exact = [TRUTH[e.dst] - TRUTH[e.src] for e in net.edges]
    sigmas = [e.sigma_mm for e in net.edges]
    fault_index = [e.id for e in net.edges].index(fault) if fault else None
    errors = dict.fromkeys(gains, 0.)
    any_alarms = target_alarms = 0
    leaf_error_sum = 0.
    rng = random.Random(seed)
    for _ in range(trials):
        y = [mu + rng.gauss(0., sd) for mu, sd in zip(exact, sigmas)]
        if fault_index is not None:
            y[fault_index] += 12.
        for method, gain in gains.items():
            error = [dot(row, y) - TRUTH[n] for row, n in zip(gain, net.free)]
            errors[method] += sum(e ** 2 for e in error)
            if method == "wls":
                leaf_error_sum += error[net.free.index("E")]
        _, diagnostics = net.diagnostics(gains["wls"], y)
        flags = {d["edge"] for d in diagnostics if d["z"] is not None and abs(d["z"]) > 3.}
        any_alarms += bool(flags)
        target_alarms += fault in flags
    theory = {}
    for method, gain in gains.items():
        variance = sum((coef * sd) ** 2 for row in gain for coef, sd in zip(row, sigmas))
        bias_sq = sum((row[fault_index] * 12) ** 2 for row in gain) if fault else 0.
        theory[method] = sqrt((variance + bias_sq) / len(net.free))
    return dict(rmse_mm={key: sqrt(val / (trials * len(net.free))) for key, val in errors.items()},
                theory_rmse_mm=theory, mean_E_error_mm=leaf_error_sum / trials,
                any_alarms=any_alarms, fault_alarms=(target_alarms if fault else None))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trials", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=38603)
    args = parser.parse_args()
    if args.trials < 1:
        parser.error("trials must be positive")
    scenarios = dict(equal=run(args.trials, args.seed, equal=True),
                     varied=run(args.trials, args.seed),
                     core_AB=run(args.trials, args.seed, fault="AB"),
                     bridge_DE=run(args.trials, args.seed, fault="DE"))
    print(json.dumps(dict(seed=args.seed, trials=args.trials, scenarios=scenarios), indent=2))


if __name__ == "__main__":
    main()
