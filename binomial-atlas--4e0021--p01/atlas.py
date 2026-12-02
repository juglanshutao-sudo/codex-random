"""Finite-count binomial confidence audits, including one-sided event limits."""
import argparse
import json
import math
from decimal import Decimal, localcontext
from pathlib import Path

import numpy as np
from scipy.special import betaincinv, ndtri
from scipy.stats import binom


METHODS = ("wald", "wilson", "clopper-pearson")


def intervals(n, confidence, method):
    """Return closed lower/upper endpoint pairs, indexed by observed count."""
    if not isinstance(n, (int, np.integer)) or not 1 <= n <= 500:
        raise ValueError("n must be an integer from 1 to 500")
    confidence_value = float(confidence)
    if not .5 <= confidence_value <= .9999:
        raise ValueError("confidence must lie in [0.5, 0.9999]")
    x = np.arange(n + 1, dtype=float)
    q = x / n
    tail = (1 - confidence_value) / 2
    z = -ndtri(tail)
    if method == "wilson":
        # Rationalization avoids subtracting nearly equal terms for rare successes.
        lo = (2*x*x/n) / (2*x + z*z + z*np.sqrt(z*z + 4*x*(1-q)))
    elif method == "wald":
        lo = np.maximum(0., q-z*np.sqrt(q*(1-q)/n))
    elif method == "clopper-pearson":
        lo = np.zeros(n + 1)
        # Keep the requested decimal confidence through the subtraction. At
        # a closed jump, even a one-ulp shift can change coverage by a full atom.
        with localcontext() as ctx:
            ctx.prec = 60
            tail_decimal = (1 - Decimal(str(confidence))) / 2
            lo[1:] = betaincinv(x[1:], n-x[1:]+1, float(tail_decimal))
            root = Decimal(1) / int(n)
            all_success = tail_decimal ** root
            near_one = (1 - tail_decimal) ** root
            lo[1] = float(1 - near_one)
            lo[n] = float(all_success)
            hi = 1 - lo[::-1]
            hi[0] = float(1 - all_success)
            hi[n-1] = float(near_one)
        return np.column_stack((lo, hi))
    else:
        raise ValueError(f"unknown method: {method}")
    # Each upper endpoint is the complement of the reflected lower endpoint.
    return np.column_stack((lo, 1-lo[::-1]))


def probabilities(n, p):
    p = np.atleast_1d(np.asarray(p, dtype=float))
    if p.ndim != 1 or not np.all((0 <= p) & (p <= 1)):
        raise ValueError("p must be a finite probability in [0,1]")
    pmf = binom.pmf(np.arange(n+1), n, p[:, None])
    return pmf / pmf.sum(axis=1, keepdims=True)


def mass(pmf, active):
    value = np.sum(pmf * active, axis=1)
    value[np.all(active, axis=1)] = 1.
    return value


def evaluate(bounds, p):
    """Actual point coverage and unconditional expected width, one entry per p."""
    p = np.atleast_1d(np.asarray(p, dtype=float))
    pmf = probabilities(len(bounds)-1, p)
    lo, hi = bounds.T
    active = (lo <= p[:, None]) & (p[:, None] <= hi)
    return mass(pmf, active), np.sum(pmf*(hi-lo), axis=1)


def event_table(bounds, lower, upper):
    if not 0 <= lower < upper <= 1:
        raise ValueError("domain bounds must satisfy 0 <= lower < upper <= 1")
    lo, hi = bounds.T
    p = np.unique(np.r_[lower, upper, bounds.ravel()])
    p = p[(p >= lower) & (p <= upper)]
    probe = p[:, None]
    pmf = probabilities(len(lo)-1, p)
    masks = {
        "point": (lo <= probe) & (probe <= hi),
        "left_limit": (lo < probe) & (probe <= hi),
        "right_limit": (lo <= probe) & (probe < hi),
    }
    table = []
    for kind, active in masks.items():
        starts = active[:, 0].astype(int) + np.sum(~active[:, :-1] & active[:, 1:], axis=1)
        if np.any(starts > 1):
            raise ValueError("a disconnected acceptance set invalidates the extremum reduction")
        coverage = mass(pmf, active)
        for j, t in enumerate(p):
            if (kind == "left_limit" and j == 0) or (kind == "right_limit" and j == len(p)-1):
                continue
            counts = np.flatnonzero(active[j])
            first, last = (int(counts[0]), int(counts[-1])) if counts.size else (None, None)
            table.append(dict(p=float(t), kind=kind, coverage=float(coverage[j]),
                              first_count=first, last_count=last))
            # A constant open cell attains its value throughout. Give a real witness.
            if kind == "right_limit" and counts.size in (0, len(lo)):
                midpoint = float(t + (p[j+1]-t)/2)
                if t < midpoint < p[j+1]:
                    table.append(dict(p=midpoint, kind="plateau", coverage=float(coverage[j]),
                                      first_count=first, last_count=last))
    return table


def audit(bounds, lower, upper, events=None):
    if events is None:
        events = event_table(bounds, lower, upper)
    priority = {"point": 0, "plateau": 1, "left_limit": 2, "right_limit": 2}
    winner = min(events, key=lambda row: (row["coverage"], priority[row["kind"]], row["p"]))
    coverage, width = evaluate(bounds, [winner["p"]])
    return dict(infimum=winner["coverage"], witness_p=winner["p"],
                witness_kind=winner["kind"], witness_first_count=winner["first_count"],
                witness_last_count=winner["last_count"], witness_point_coverage=float(coverage[0]),
                witness_expected_length=float(width[0]),
                uniform_p_mean_length=float(np.mean(bounds[:,1]-bounds[:,0])))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, help_text in (("point", "inspect coverage and expected width at one p"),
                             ("audit", "find a continuous-domain coverage infimum")):
        cmd = commands.add_parser(name, help=help_text)
        cmd.add_argument("--n", type=int, required=True)
        cmd.add_argument("--confidence", default="0.95")
        cmd.add_argument("--method", choices=METHODS, default="wilson")
        if name == "point":
            cmd.add_argument("--p", type=float, required=True)
            cmd.add_argument("--count", type=int, help="also show this observed count's interval")
        else:
            cmd.add_argument("--domain", nargs=2, type=float, default=[0., 1.],
                             metavar=("LOW", "HIGH"))
    study = commands.add_parser("study", help="reproduce the frozen 108-condition study")
    study.add_argument("--output", type=Path, required=True, help="new output directory")
    args = parser.parse_args()
    try:
        if args.command == "study":
            from study import publish
            publish(args.output)
            print(args.output)
            return
        bounds = intervals(args.n, args.confidence, args.method)
        result = dict(n=args.n, confidence=float(args.confidence), method=args.method)
        if args.command == "audit":
            result.update(domain=args.domain, **audit(bounds, *args.domain))
        else:
            coverage, width = evaluate(bounds, [args.p])
            accepted = np.flatnonzero((bounds[:,0] <= args.p) & (args.p <= bounds[:,1]))
            result.update(p=args.p, coverage=float(coverage[0]), expected_length=float(width[0]),
                          accepted_counts=accepted.tolist())
            if args.count is not None:
                if not 0 <= args.count <= args.n:
                    raise ValueError("count must lie between 0 and n")
                result.update(count=args.count, interval=bounds[args.count].tolist())
        print(json.dumps(result, indent=2, allow_nan=False))
    except (ValueError, OSError) as err:
        parser.exit(2, f"error: {err}\n")


if __name__ == "__main__":
    main()
