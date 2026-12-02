"""Finite-lot deterministic curtailment. Standard-library Python CLI."""
import argparse
import json
from collections import defaultdict
from fractions import Fraction

MODES = ("fixed", "reject-only", "accept-only", "both")


def validate(lot, defects, sample, cutoff):
    if lot < 1 or not 0 <= defects <= lot:
        raise ValueError("require lot >= 1 and 0 <= defects <= lot")
    if not 0 <= cutoff <= sample <= lot:
        raise ValueError("require 0 <= accept <= sample <= lot")


def decision(mode, t, d, n, c):
    if t == n:
        return "accept" if d <= c else "reject"
    if mode in ("reject-only", "both") and d > c:
        return "reject"
    if mode in ("accept-only", "both") and d + n - t <= c:
        return "accept"
    return None


def distribution(lot, defects, sample, cutoff, mode):
    validate(lot, defects, sample, cutoff)
    if mode not in MODES:
        raise ValueError(f"unknown mode {mode}")
    live = {0: Fraction(1)}
    stopped = {}
    for t in range(sample + 1):
        following = defaultdict(Fraction)
        for d, weight in live.items():
            outcome = decision(mode, t, d, sample, cutoff)
            if outcome:
                key = t, outcome
                stopped[key] = stopped.get(key, 0) + weight
                continue
            bad = defects - d
            good = lot - t - bad
            if bad:
                following[d + 1] += weight * Fraction(bad, lot - t)
            if good:
                following[d] += weight * Fraction(good, lot - t)
        live = following
        if not live:
            break
    return stopped


def metrics(stopped, n):
    pa = sum((w for (_, out), w in stopped.items() if out == "accept"), Fraction())
    asn = sum(t * w for (t, _), w in stopped.items())
    early = sum((w for (t, _), w in stopped.items() if t < n), Fraction())
    return {"p_accept": pa, "p_reject": 1 - pa, "mean_inspected": asn,
            "mean_saved": n - asn, "p_early": early}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("lot", "defects", "sample", "accept"):
        p.add_argument("--" + name, required=True, type=int)
    p.add_argument("--mode", choices=("all", *MODES), default="all")
    args = p.parse_args()
    try:
        validate(args.lot, args.defects, args.sample, args.accept)
    except ValueError as e:
        p.error(str(e))
    report = {"lot": args.lot, "defects": args.defects, "sample": args.sample,
              "accept": args.accept, "plans": {}}
    for mode in MODES if args.mode == "all" else (args.mode,):
        pmf = distribution(args.lot, args.defects, args.sample, args.accept, mode)
        report["plans"][mode] = {
            **{k: str(v) for k, v in metrics(pmf, args.sample).items()},
            "stop": [{"t": t, "decision": out, "probability": str(w)}
                     for (t, out), w in sorted(pmf.items())]}
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
