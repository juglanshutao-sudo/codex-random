"""Exact first passage laws for an eight-clock signed fixed-point accumulator."""
import argparse
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction as F
import json
from pathlib import Path
import sys


POLICIES = ("ideal", "uniform", "alternating", "adaptive")


@dataclass(frozen=True)
class Model:
    width: int
    retention: F
    pulse_divisor: int
    initial: int
    threshold: int

    def target(self, x, pulse):
        bound = 1 << (self.width - 1)
        raw = self.retention * x + F(pulse, self.pulse_divisor)
        return max(F(-bound), min(F(bound - 1), raw))


def read_input(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    fields = {"width", "retention", "pulse_divisor", "initial", "threshold", "traces"}
    if not isinstance(data, dict) or set(data) != fields:
        raise ValueError("input must contain exactly: " + ", ".join(sorted(fields)))
    for key in ("width", "initial", "threshold", "pulse_divisor"):
        if type(data[key]) is not int:
            raise ValueError(f"{key} must be an integer")
    if not 2 <= data["width"] <= 32 or data["pulse_divisor"] <= 0:
        raise ValueError("width must be in 2..32 and pulse_divisor must be positive")
    bound = 1 << (data["width"] - 1)
    for key in ("initial", "threshold"):
        if not -bound <= data[key] < bound:
            raise ValueError(f"{key} outside signed grid")
    if type(data["retention"]) not in (str, int):
        raise ValueError("retention must be a rational string or an integer")
    try:
        retention = F(data["retention"])
    except (ValueError, ZeroDivisionError) as exc:
        raise ValueError("retention must be a rational number in [0,1]") from exc
    if not 0 <= retention <= 1:
        raise ValueError("retention must be in [0,1]")
    traces = data["traces"]
    if not isinstance(traces, dict) or not traces:
        raise ValueError("traces must be a nonempty object")
    for name, pulse in traces.items():
        if not name.strip() or not isinstance(pulse, list) or len(pulse) != 8:
            raise ValueError(f"trace {name!r} needs a name and exactly 8 pulses")
        if any(type(value) is not int for value in pulse):
            raise ValueError(f"trace {name!r} contains a non-integer pulse")
    return Model(data["width"], retention, data["pulse_divisor"],
                 data["initial"], data["threshold"]), traces


def allocation(policy, t, n, used, y, threshold):
    if policy == "ideal":
        return 0
    if policy == "uniform":
        return 2
    if policy == "alternating":
        return 1 if t % 2 == 1 else 3
    if policy == "reverse":
        return 3 if t % 2 == 1 else 1
    if policy != "adaptive":
        raise ValueError(f"unknown allocation policy {policy!r}")
    high_used = (used - (t - 1)) // 2
    high_left = n // 2 - high_used
    if high_left == 0:
        return 1
    if high_left == n + 1 - t:
        return 3
    return 3 if abs(y - threshold) <= 1 else 1


def kernel(target, bits):
    lower = target.numerator // target.denominator
    upper_prob = target - lower
    if bits:
        words = 1 << bits
        upper_prob = F((words * upper_prob).__floor__(), words)
    return ((lower, 1 - upper_prob), (lower + 1, upper_prob))


def propagate(model, pulses, policy, *, diagnose=False):
    """Aggregate identical (grid, spent, first-hit) states after every clock."""
    n = len(pulses)
    first = 0 if model.initial >= model.threshold else None
    states = {(model.initial, 0, first): F(1)}
    ledger = []
    for t, pulse in enumerate(pulses, 1):
        after = defaultdict(F)
        bit_mass = defaultdict(F)
        bits_before_hit = F(0)
        for (x, used, hit), mass in states.items():
            y = model.target(x, pulse)
            bits = allocation(policy, t, n, used, y, model.threshold)
            bit_mass[bits] += mass
            if diagnose and hit is None:
                bits_before_hit += bits * mass
            for new_x, chance in kernel(y, bits):
                if not chance:
                    continue
                new_hit = t if hit is None and new_x >= model.threshold else hit
                after[new_x, used + bits, new_hit] += mass * chance
        states = after
        if sum(states.values()) != 1:
            raise RuntimeError("transition mass mismatch")
        if policy != "ideal":
            spent = [s[1] for s in states]
            ledger.append({"clock": t, "bits_probability": dict(sorted(bit_mass.items())),
                           "cumulative_min": min(spent), "cumulative_max": max(spent)})
            if diagnose:
                ledger[-1]["expected_bits"] = sum(b * m for b, m in bit_mass.items())
                ledger[-1]["expected_before_or_at_hit"] = bits_before_hit
                ledger[-1]["expected_spent"] = sum(k[1] * m for k, m in states.items())
    if policy != "ideal" and {s[1] for s in states} != {2 * n}:
        raise RuntimeError("pathwise budget mismatch")
    pmf = [F(0)] * (n + 2)
    for (_, _, hit), mass in states.items():
        pmf[-1 if hit is None else hit] += mass
    cdf = []
    total = F(0)
    for mass in pmf[:-1]:
        total += mass
        cdf.append(total)
    return {"pmf": pmf, "cdf": cdf, "ledger": ledger}


def crossing_witness(model, pulses, policy, clock):
    """Find the largest absolute signed contribution among disjoint hit prefixes."""
    if model.initial >= model.threshold or clock == 0:
        return None
    active = [(model.initial, 0, F(1), F(1), (), ())]
    hits = []
    for t, pulse in enumerate(pulses[:clock], 1):
        after = []
        for x, spent, ideal_mass, finite_mass, path, budget in active:
            y = model.target(x, pulse)
            bits = allocation(policy, t, len(pulses), spent, y, model.threshold)
            for (child, ref), (_, finite) in zip(kernel(y, 0), kernel(y, bits)):
                pm, qm = ideal_mass * ref, finite_mass * finite
                if not pm and not qm:
                    continue
                child_path, child_budget = path + (child,), budget + (bits,)
                if child >= model.threshold:
                    hits.append({"states_after_step": child_path, "bits": child_budget,
                                 "ideal_mass": pm, "finite_mass": qm, "signed_delta": qm - pm})
                else:
                    after.append((child, spent + bits, pm, qm, child_path, child_budget))
        active = after
    if not hits:
        return None
    return {"largest_prefix": max(hits, key=lambda row: abs(row["signed_delta"])),
            "all_prefix_signed_sum": sum(row["signed_delta"] for row in hits)}


def experiment(model, traces):
    records = {}
    for name, pulses in traces.items():
        records[name] = runs = {p: propagate(model, pulses, p) for p in POLICIES}
        for p in POLICIES[1:]:
            run = runs[p]
            gaps = [a - b for a, b in zip(run["cdf"], runs["ideal"]["cdf"])]
            clock = max(range(len(gaps)), key=lambda i: abs(gaps[i]))
            run["max_error"] = abs(gaps[clock])
            run["earliest_peak_clock"] = clock
            witness = crossing_witness(model, pulses, p, clock)
            if witness and witness["all_prefix_signed_sum"] != gaps[clock]:
                raise RuntimeError("first-passage decomposition mismatch")
            run["witness"] = witness
    means = {p: sum(r[p]["max_error"] for r in records.values()) / len(records)
             for p in POLICIES[1:]}
    worst = max(records, key=lambda name: records[name]["adaptive"]["max_error"])
    return {"model": vars(model), "pulses": traces, "records": records, "mean_error": means,
            "adaptive_better_than_both": means["adaptive"] < min(means["alternating"], means["uniform"]),
            "worst_adaptive_trace": worst}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="eight-step trace JSON")
    parser.add_argument("--json", action="store_true", help="write exact PMFs, ledgers and witnesses to stdout")
    args = parser.parse_args()
    try:
        result = experiment(*read_input(args.input))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"input error: {exc}\n")
    if args.json:
        print(json.dumps(result, default=str, indent=2, ensure_ascii=False))
        return
    print(f"{'trace':22}  {'uniform':>10}  {'alternating':>11}  {'adaptive':>10}")
    for name, runs in result["records"].items():
        print(f"{name:22}  " + "  ".join(f"{float(runs[p]['max_error']):10.6f}" for p in POLICIES[1:]))
    print(f"{'mean max CDF error':22}  " + "  ".join(f"{float(result['mean_error'][p]):10.6f}" for p in POLICIES[1:]))
    print("Adaptive strictly improves on both means:", result["adaptive_better_than_both"])
    print("Largest adaptive error:", result["worst_adaptive_trace"])


if __name__ == "__main__":
    main()
