"""Optional exact first-passage diagnostics and bounded exploratory comparisons."""
import argparse
from collections import defaultdict
import csv
from dataclasses import replace
from fractions import Fraction as F
import sys

from bitbank import POLICIES, propagate, read_input


def full_word_reference(model, pulses):
    """Count fixed-width word prefixes by grid state and first crossing, in integers."""
    half = 1 << (model.width - 1)
    start_hit = 0 if model.initial >= model.threshold else len(pulses) + 1
    counts = {(model.initial, start_hit): 1}
    tape_bits = 0
    clock_bits = []
    for t, pulse in enumerate(pulses, 1):
        transitions = []
        bits = 0
        for (x, hit), count in counts.items():
            # Compute exact numerator and denominator without importing transition code.
            den = model.retention.denominator * model.pulse_divisor
            num = (model.retention.numerator * x * model.pulse_divisor
                   + pulse * model.retention.denominator)
            num = max(-half * den, min((half - 1) * den, num))
            lo, remainder = divmod(num, den)
            prob = F(remainder, den)
            if prob.denominator & (prob.denominator - 1):
                return {"non_dyadic": (t, x, prob)}
            bits = max(bits, prob.denominator.bit_length() - 1)
            transitions.append((lo, hit, count, prob))
        clock_bits.append(bits)
        tape_bits += bits
        after = defaultdict(int)
        words = 1 << bits
        for lo, hit, count, prob in transitions:
            up = words * prob.numerator // prob.denominator
            for child, multiplicity in ((lo, words - up), (lo + 1, up)):
                if multiplicity:
                    first = t if hit == len(pulses) + 1 and child >= model.threshold else hit
                    after[child, first] += multiplicity * count
        counts = after
    pmf = [F(0)] * (len(pulses) + 2)
    for (_, hit), count in counts.items():
        pmf[hit] += F(count, 1 << tape_bits)
    return {"clock_bits": clock_bits, "pmf": pmf, "words": 1 << tape_bits}


def references(model, traces, writer):
    writer.writerow(("trace", "clock_word_widths", "constant_width", "constant_total",
                     "clock_total", "exact_match", "non_dyadic_transition"))
    for name, pulses in traces.items():
        ref = full_word_reference(model, pulses)
        if "non_dyadic" in ref:
            t, x, prob = ref["non_dyadic"]
            writer.writerow((name, "", "", "", "", "", f"clock={t} state={x} up={prob}"))
            continue
        widths = ref["clock_bits"]
        exact = ref["pmf"] == propagate(model, pulses, "ideal")["pmf"]
        if not exact:
            raise RuntimeError(f"full-word reference mismatch on {name}")
        writer.writerow((name, " ".join(map(str, widths)), max(widths),
                         len(widths) * max(widths), sum(widths), exact, ""))


def clocks(model, traces, writer):
    writer.writerow(("trace", "policy", "clock", "pmf", "ideal_pmf", "pmf_minus_ideal",
                     "cdf", "ideal_cdf", "cdf_minus_ideal", "expected_clock_bits",
                     "expected_bits_through_hit_this_clock", "expected_cumulative_bits",
                     "pathwise_min_spent", "pathwise_max_spent"))
    for name, pulses in traces.items():
        ideal = propagate(model, pulses, "ideal")
        for policy in POLICIES[1:]:
            finite = propagate(model, pulses, policy, diagnose=True)
            for t, p in enumerate(finite["pmf"]):
                q = ideal["pmf"][t]
                prefix = [name, policy, t if t <= len(pulses) else "unreached", p, q, p - q]
                if t > len(pulses):
                    writer.writerow(prefix + [""] * 8)
                    continue
                f, g = finite["cdf"][t], ideal["cdf"][t]
                costs = [0] * 5
                if t:
                    row = finite["ledger"][t - 1]
                    costs = [row[k] for k in ("expected_bits", "expected_before_or_at_hit",
                                              "expected_spent", "cumulative_min", "cumulative_max")]
                writer.writerow(prefix + [f, g, f - g] + costs)


def costs(model, traces, writer):
    writer.writerow(("trace", "policy", "total_bits_each_path", "expected_bits_through_hit",
                     "expected_bits_after_hit", "no_hit_probability"))
    for name, pulses in traces.items():
        for policy in POLICIES[1:]:
            run = propagate(model, pulses, policy, diagnose=True)
            ledger = run["ledger"]
            before = sum(row["expected_before_or_at_hit"] for row in ledger)
            total = ledger[-1]["cumulative_min"]
            writer.writerow((name, policy, total, before, total - before, run["pmf"][-1]))


EXTRA_POLICIES = (*POLICIES[1:], "reverse")


def errors(model, traces):
    rows = {}
    for name, pulses in traces.items():
        ideal = propagate(model, pulses, "ideal")["cdf"]
        per_policy = {}
        for p in EXTRA_POLICIES:
            cdf = propagate(model, pulses, p)["cdf"]
            per_policy[p] = max(abs(f - g) for f, g in zip(cdf, ideal))
        rows[name] = per_policy
    return rows


def mean_scores(rows):
    return {p: sum(scores[p] for scores in rows.values()) / len(rows) for p in EXTRA_POLICIES}


def score_row(writer, threshold, scope, name, scores):
    low = min(scores.values())
    winner = "|".join(p for p in EXTRA_POLICIES if scores[p] == low)
    writer.writerow((threshold, scope, name, *[scores[p] for p in EXTRA_POLICIES], winner,
                     scores["adaptive"] < min(scores["uniform"], scores["alternating"])))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input", help="same eight-clock JSON as bitbank.py")
    subs = ap.add_subparsers(dest="command", required=True)
    trace_commands = {"reference": (references, "full-word reference check"),
                      "clocks": (clocks, "exact-clock errors and charged bits"),
                      "costs": (costs, "trace-level costs through and after the first crossing")}
    for name, (_, help_text) in trace_commands.items():
        cmd = subs.add_parser(name, help=help_text)
        cmd.add_argument("--trace", help="inspect just one named pulse sequence")
    sweep = subs.add_parser("sweep", help="inclusive threshold sweep, up to 64 points")
    sweep.add_argument("lowest", type=int)
    sweep.add_argument("highest", type=int)
    subs.add_parser("omit-one", help="leave out each trace in turn at the supplied threshold")
    args = ap.parse_args()
    writer = csv.writer(sys.stdout, lineterminator="\n")
    try:
        model, traces = read_input(args.input)
        if args.command in trace_commands:
            if args.trace is not None:
                if args.trace not in traces:
                    raise ValueError(f"unknown trace {args.trace!r}")
                traces = {args.trace: traces[args.trace]}
            action, _ = trace_commands[args.command]
            action(model, traces, writer)
            return
        if args.command == "sweep":
            half = 1 << (model.width - 1)
            if not -half <= args.lowest <= args.highest < half or args.highest - args.lowest >= 64:
                raise ValueError("sweep must span 1..64 thresholds inside the signed grid")
        elif len(traces) < 2:
            raise ValueError("omit-one needs at least two pulse traces")
        writer.writerow(("threshold", "scope", "name", *EXTRA_POLICIES, "best",
                         "adaptive_beats_both_primary_controls"))
        if args.command == "sweep":
            for threshold in range(args.lowest, args.highest + 1):
                rows = errors(replace(model, threshold=threshold), traces)
                for name, scores in rows.items():
                    score_row(writer, threshold, "trace", name, scores)
                score_row(writer, threshold, "mean", "", mean_scores(rows))
        else:
            rows = errors(model, traces)
            for omit in traces:
                remaining = {k: v for k, v in rows.items() if k != omit}
                score_row(writer, model.threshold, "omitted", omit, mean_scores(remaining))
    except (OSError, ValueError) as exc:
        ap.exit(2, f"input error: {exc}\n")


if __name__ == "__main__":
    main()
