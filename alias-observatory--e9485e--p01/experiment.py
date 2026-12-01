"""Paired, common-potential-outcome benchmark. Run with --out <directory>."""
import argparse
import csv
import gzip
import io
import json
from collections import Counter
from pathlib import Path

import numpy as np
from observatory import best_slot, fit_pair, forecast, winner

FREQUENCIES = (0.22, 0.78)
POLICIES = ("disagreement", "random", "center", "alternating_edges")
CONDITIONS = {"nominal": (.17, 0), "narrow": (.03, 0), "zero": (0., 0),
              "noisy_edges": (.17, 2)}
N_HISTORY = 18
SIGMA = .55


def potential_outcomes(seed, condition):
    rng = np.random.default_rng(seed)
    width, penalty = CONDITIONS[condition]
    true_index = seed % 2
    phase = rng.uniform(0, 2*np.pi)

    def signal(t):
        return .3 + np.cos(2*np.pi*FREQUENCIES[true_index]*t - phase)

    t = np.arange(N_HISTORY) + rng.uniform(-.008, .008, N_HISTORY)
    y = signal(t) + SIGMA*rng.standard_normal(N_HISTORY)
    offsets = np.linspace(-width, width, 17) if width else np.array([0.])
    slot_sigma = SIGMA*(1 + penalty*(offsets/width)**2) if width else np.array([SIGMA])
    slots = N_HISTORY + np.arange(2)[:, None] + offsets
    measurements = signal(slots) + rng.standard_normal(slots.shape)*slot_sigma
    random_indices = rng.integers(len(offsets), size=2)
    return t, y, slots, slot_sigma, measurements, random_indices, true_index


def correctness(fits, truth):
    choice = winner(fits)
    return 0.5 if choice is None else float(choice == truth)


def choose(policy, night, times, sigma, fits, random_index):
    if policy == "random":
        return int(random_index)
    if policy == "center":
        return len(times)//2
    if policy == "alternating_edges":
        return 0 if night == 0 else len(times)-1
    if policy == "disagreement":
        return best_slot(times, forecast(fits, times, sigma)[-1])
    raise ValueError(f"unknown policy {policy}")


def trial(seed, condition):
    t0, y0, slots, error, potential, random_indices, truth = potential_outcomes(seed, condition)
    s0 = np.full(len(t0), SIGMA)
    initial = fit_pair(t0, y0, s0, FREQUENCIES)
    rows = []
    for policy in POLICIES:
        t, y, s, fits = t0, y0, s0, initial
        row = {"condition": condition, "seed": seed, "true_frequency": FREQUENCIES[truth],
               "policy": policy, "correct_0": correctness(fits, truth)}
        for night, times in enumerate(slots):
            i = choose(policy, night, times, error, fits, random_indices[night])
            t = np.append(t, times[i])
            y = np.append(y, potential[night, i])
            s = np.append(s, error[i])
            fits = fit_pair(t, y, s, FREQUENCIES)
            suffix = night+1
            row[f"time_{suffix}"] = float(times[i])
            row[f"value_{suffix}"] = float(y[-1])
            row[f"sigma_{suffix}"] = float(s[-1])
            row[f"correct_{suffix}"] = correctness(fits, truth)
        row.update(chi2_a=fits[0].chi2, chi2_b=fits[1].chi2)
        rows.append(row)
    return rows


def interval(differences, truth, n_boot=8192):
    # Resample complete trials within the two truth strata, preserving their weights.
    rng = np.random.default_rng(73000)
    boot_sums = np.zeros(n_boot)
    for f in FREQUENCIES:
        group = differences[truth == f]
        if len(group):
            for start in range(0, n_boot, 256):
                stop = min(start + 256, n_boot)
                draws = rng.integers(len(group), size=(stop-start, len(group)))
                boot_sums[start:stop] += np.sum(group[draws], axis=1)
    return np.quantile(boot_sums/len(truth), [.025,.975]).tolist()


def summarize(rows):
    by_policy = {p: sorted([r for r in rows if r["policy"] == p], key=lambda r:r["seed"])
                 for p in POLICIES}
    truth = np.array([r["true_frequency"] for r in by_policy["disagreement"]])
    scores = {p: np.array([[r[f"correct_{k}"] for k in range(3)] for r in records])
              for p, records in by_policy.items()}
    diffs = scores["disagreement"][:, -1] - scores["random"][:, -1]
    return {
        "n_paired_trials": len(truth),
        "recovery_by_budget": {p: a.mean(axis=0).tolist() for p, a in scores.items()},
        "final_by_true_frequency": {str(f): {p: float(a[truth==f, -1].mean())
                                             for p, a in scores.items()} for f in FREQUENCIES},
        "final_ties": {p: int((a[:,-1] == .5).sum()) for p, a in scores.items()},
        "paired_difference": float(diffs.mean()), "paired_ci95": interval(diffs, truth),
        "discordant": {"design_better": int((diffs>0).sum()), "random_better": int((diffs<0).sum())},
        "paired_outcomes": dict(sorted(Counter(map(str, diffs)).items())),
    }


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def run(out, trials=512, first_seed=41000):
    if trials < 2 or first_seed < 0:
        raise ValueError("require at least two trials and a nonnegative starting seed")
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    summary = {"first_seed": first_seed, "trials_per_condition": trials, "conditions": {}}
    for name in CONDITIONS:
        part = [row for seed in range(first_seed, first_seed+trials) for row in trial(seed, name)]
        summary["conditions"][name] = summarize(part)
        rows.extend(part)
    ci = summary["conditions"]["nominal"]["paired_ci95"]
    summary["nominal_10pp_hypothesis"] = ("supported" if ci[0] >= .1 else
                                          "below_threshold" if ci[1] < .1 else "inconclusive")
    with (out/"trials.csv.gz").open("wb") as file:
        with gzip.GzipFile(fileobj=file, filename="", mode="wb", mtime=0) as compressed:
            with io.TextIOWrapper(compressed, encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
    (out/"summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False)+"\n")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--trials", type=int, default=512)
    parser.add_argument("--first-seed", type=int, default=41000)
    args = parser.parse_args()
    print(json.dumps(run(args.out, args.trials, args.first_seed), indent=2))
