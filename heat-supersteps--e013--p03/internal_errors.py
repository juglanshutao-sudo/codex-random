"""Measure the propagation of a fresh error injected after each STS stage."""
import argparse
from pathlib import Path

import numpy as np

from heat import METHODS, advance, initial, rates, stages
from study import write_csv


def stage_orders(n, s, nu):
    descending = stages(n, s, nu)
    alternating = []
    left, right = 0, len(descending)-1
    while left <= right:
        alternating.append(descending[right])
        right -= 1
        if left <= right:
            alternating.append(descending[left])
            left += 1
    return {"long_first": descending, "short_first": descending[::-1],
            "alternating": np.array(alternating)}


def experiment(n, s, nu):
    curves, injections = [], []
    low, high, original = initial(n)
    for order, seq in stage_orders(n, s, nu).items():
        end, _, _ = advance(original, seq, 1)
        factors = 1-seq[:, None]*rates(n)
        for j in range(s+1):
            prefix = factors[:j].prod(axis=0)
            suffix = factors[j:].prod(axis=0)
            before, _, _ = advance(original, seq[:j], 1)
            k_pref, k_suf = int(np.argmax(abs(prefix))), int(np.argmax(abs(suffix)))
            info = dict(n=n, stages=s, damping=nu, order=order, after_stage=j)
            curves.append(dict(info, prefix_gain=abs(prefix[k_pref]), prefix_mode=k_pref,
                               suffix_gain=abs(suffix[k_suf]), suffix_mode=k_suf,
                               nyquist_signed_prefix=prefix[-1], nyquist_signed_suffix=suffix[-1]))
            for k, mode in ((1, low), (n//2, high)):
                for eps in (2.**-16, 2.**-30):
                    perturbed, _, _ = advance(before + eps*mode, seq[j:], 1)
                    response = (perturbed-end)/eps
                    signed = np.dot(response, mode)/np.dot(mode, mode)
                    mismatch = np.linalg.norm(response-suffix[k]*mode)/np.linalg.norm(mode)
                    discrepancy = mismatch/max(1., abs(suffix[k]))
                    injections.append(dict(info, frequency=k, epsilon=eps, predicted_signed=suffix[k],
                                           measured_signed=signed, normalized_vector_discrepancy=discrepancy))
    return curves, injections


def run(folder):
    curves, injections = [], []
    for n in (64, 128):
        for _, s, nu in METHODS[1:]:
            trace, runs = experiment(n, s, nu)
            curves.extend(trace)
            injections.extend(runs)
    write_csv(curves, folder / "internal-gains.csv")
    write_csv(injections, folder / "internal-replays.csv")
    print(f"{len(curves)} stage positions, {len(injections)} spatial injections")
    for eps, limit in ((2.**-16, 1e-5), (2.**-30, .01)):
        peak = max(r["normalized_vector_discrepancy"] for r in injections if r["epsilon"] == eps)
        print(f"epsilon {eps:.6g}: max normalized vector discrepancy {peak:.6g}, limit {limit:g}")
        if not np.isfinite(peak) or peak >= limit:
            raise ValueError("vector replay outside the declared limit")
    main = [r for r in curves if (r["n"], r["stages"], r["damping"]) == (64, 8, .001)]
    for order in stage_orders(64, 8, .001):
        series = [r for r in main if r["order"] == order]
        for key in ("prefix", "suffix"):
            top = max(series, key=lambda r: r[key+"_gain"])
            print(order, key, "max", top[key+"_gain"], "stage", top["after_stage"], "mode", top[key+"_mode"])
    for r in injections:
        if (r["n"], r["stages"], r["damping"], r["order"], r["after_stage"], r["frequency"]) == (64, 8, .001, "short_first", 4, 32):
            print("peak injection, epsilon", r["epsilon"], "predicted", r["predicted_signed"], "measured", r["measured_signed"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("results"))
    dest = parser.parse_args().out
    dest.mkdir(parents=True, exist_ok=True)
    run(dest)
