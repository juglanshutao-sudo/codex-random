"""Independently decode every finite 16-bit tape for the supplied eight-clock circuit."""
import argparse
from fractions import Fraction as F
from math import lcm
from bitbank import POLICIES, propagate, read_input


def count_tapes(model, pulses, policy):
    n = len(pulses)
    total = 1 << (2 * n)
    scale = lcm(model.retention.denominator, model.pulse_divisor)
    memory = int(model.retention * scale)
    impulses = [x * (scale // model.pulse_divisor) for x in pulses]
    bound = 1 << (model.width - 1)
    pmf = [0] * (n + 2)
    clock = [0] * n
    through_hit = [0] * n

    def decode(t, x, used, high_left, first):
        if t == n:
            assert used == 2 * n
            pmf[first] += 1
            return
        y = max(-bound * scale, min((bound - 1) * scale, memory * x + impulses[t]))
        if policy == "uniform":
            bits = 2
        elif policy == "alternating":
            bits = (1, 3)[t % 2]
        else:
            force = high_left == n - t
            near = abs(y - model.threshold * scale) <= scale
            bits = 3 if (force or near) and high_left else 1
        represented = 1 << (2 * n - used)
        clock[t] += bits * represented
        if first == n + 1:
            through_hit[t] += bits * represented
        lo, rem = divmod(y, scale)
        words = 1 << bits
        cut = (rem * words) // scale
        for word in range(words):
            child = lo + int(word < cut)
            h = t + 1 if first == n + 1 and child >= model.threshold else first
            decode(t + 1, child, used + bits, high_left - int(bits == 3), h)

    decode(0, model.initial, 0, n // 2, 0 if model.initial >= model.threshold else n + 1)
    assert sum(pmf) == total
    return [[F(x, total) for x in values] for values in (pmf, clock, through_hit)]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input")
    args = ap.parse_args()
    try:
        model, traces = read_input(args.input)
    except (OSError, ValueError) as exc:
        ap.exit(2, f"input error: {exc}\n")
    for name, pulses in traces.items():
        for policy in POLICIES[1:]:
            ref = propagate(model, pulses, policy, diagnose=True)
            pmf, bits, active = count_tapes(model, pulses, policy)
            assert pmf == ref["pmf"], (name, policy, "pmf")
            assert bits == [r["expected_bits"] for r in ref["ledger"]], (name, policy, "bits")
            assert active == [r["expected_before_or_at_hit"] for r in ref["ledger"]], (name, policy, "active")
        print(f"{name}: all 3 PMFs, 3 clock-bit ledgers, and 3 through-hit ledgers match")
    print(f"{len(traces) * 3 * 65536:,} finite 16-bit tapes, every tape spends 16 bits")


if __name__ == "__main__":
    main()
