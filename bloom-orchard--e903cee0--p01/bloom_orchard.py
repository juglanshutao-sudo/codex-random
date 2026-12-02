#!/usr/bin/env python3
"""Bloom Orchard research CLI. Run with --help for commands."""
import argparse
import csv
import json
from pathlib import Path
from random import Random
from statistics import fmean, pstdev

from orchard import Filter, Layout, conditional_fpr, finite_fpr, hash_words, naive_fpr, positions

BITS = 8192
PROBES = 4
LOADS = (512, 1024, 2048)
WIDTHS = (64, 512)
SEEDS = 16
QUERIES = 8192


def word_stream(prefix, count, seed):
    return [hash_words(f"{prefix}/{i}".encode("ascii"), seed) for i in range(count)]


def trial(layout, members, absent):
    filt = Filter(layout)
    for words in members:
        filt.add(positions(layout, words))
    false_negatives = sum(not filt.contains(positions(layout, word)) for word in members)
    false_positives = sum(filt.contains(positions(layout, word)) for word in absent)
    occupancy = filt.occupancy()
    return {
        "false_negatives": false_negatives, "false_positives": false_positives,
        "absent_queries": len(absent), "bits_set": sum(occupancy),
        "min_bits_per_block": min(occupancy), "max_bits_per_block": max(occupancy),
        "sd_bits_per_block": round(pstdev(occupancy), 8),
        "observed_fpr": false_positives / len(absent),
        "conditional_fpr": conditional_fpr(layout, occupancy),
        "finite_fpr": finite_fpr(layout, len(members)),
        "naive_fpr": naive_fpr(layout, len(members)),
    }


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def paired_interval(differences):
    """Central percentile interval from resampling independently salted build pairs."""
    if len(differences) < 2:
        return None
    rng = Random(20261201)
    means = sorted(fmean(rng.choices(differences, k=len(differences))) for _ in range(2000))
    return [means[49], means[1949]]


def study(args):
    if args.seeds < 1 or args.queries < 1:
        raise ValueError("seeds and queries must be positive")
    args.output.mkdir(parents=True, exist_ok=True)
    layouts = [Layout(BITS, BITS, PROBES)] + [
        Layout(BITS, width, PROBES, routing)
        for width in WIDTHS for routing in ("uniform", "skew")]
    rows = []
    grouped = {}
    for seed in range(args.seeds):
        members = word_stream("present", max(LOADS), seed)
        absent = word_stream("absent", args.queries, seed)
        for inserts in LOADS:
            for layout in layouts:
                row = {"seed": seed, "bits": layout.bits, "probes": layout.probes,
                       "inserts": inserts, "block_bits": layout.block, "routing": layout.routing}
                row.update(trial(layout, members[:inserts], absent))
                if row["false_negatives"]:
                    raise ValueError(f"membership oracle failed at {row}")
                rows.append(row)
                grouped.setdefault((inserts, layout.block, layout.routing), []).append(row)
    summary = []
    for (inserts, width, routing), group in grouped.items():
        summary.append({
            "inserts": inserts, "block_bits": width, "routing": routing, "seeds": len(group),
            "absent_queries": sum(row["absent_queries"] for row in group),
            "false_positives": sum(row["false_positives"] for row in group),
            "false_negatives": sum(row["false_negatives"] for row in group),
            **{field: fmean(row[field] for row in group)
               for field in ("observed_fpr", "conditional_fpr", "finite_fpr", "naive_fpr")},
        })
    write_csv(args.output / "trials.csv", rows)
    write_csv(args.output / "summary.csv", summary)

    target = {(row["block_bits"], row["routing"]): row for row in summary if row["inserts"] == 1024}
    flat = target[(BITS, "uniform")]["observed_fpr"]
    uniform = target[(64, "uniform")]["observed_fpr"]
    skew = target[(64, "skew")]
    delta_uniform = 100 * (uniform - flat)
    delta_skew = 100 * (skew["observed_fpr"] - uniform)
    finite_error = 100 * abs(skew["observed_fpr"] - skew["finite_fpr"])
    naive_error = 100 * abs(skew["observed_fpr"] - skew["naive_fpr"])
    flat_trials = grouped[(1024, BITS, "uniform")]
    uniform_trials = grouped[(1024, 64, "uniform")]
    skew_trials = grouped[(1024, 64, "skew")]
    h1_ci = paired_interval([100 * (u["observed_fpr"] - f["observed_fpr"])
                             for u, f in zip(uniform_trials, flat_trials)])
    h2_ci = paired_interval([100 * (s["observed_fpr"] - u["observed_fpr"])
                             for s, u in zip(skew_trials, uniform_trials)])
    primary = {
        "seeds": args.seeds, "queries_per_seed": args.queries, "rows": len(rows),
        "H1": {"uniform_blocked_minus_flat_pp": delta_uniform, "paired_95pct_interval_pp": h1_ci, "supported": delta_uniform >= 0.25},
        "H2": {"skew_minus_uniform_pp": delta_skew, "paired_95pct_interval_pp": h2_ci, "supported": delta_skew >= 5.0},
        "H3": {"finite_absolute_error_pp": finite_error, "naive_absolute_error_pp": naive_error,
               "supported": finite_error <= 1.0 and naive_error >= 5.0},
    }
    registered = args.seeds == SEEDS and args.queries == QUERIES
    primary["design"] = "preregistered" if registered else "exploratory"
    if not registered:
        for hypothesis in ("H1", "H2", "H3"):
            primary[hypothesis]["supported"] = None
    output = json.dumps(primary, indent=2, allow_nan=False) + "\n"
    (args.output / "claims.json").write_text(output, encoding="utf-8")
    print(output, end="")


def inspect(args):
    layout = Layout(args.bits, args.bits if args.block is None else args.block, args.probes, args.routing)
    members = set(args.members.read_bytes().splitlines())
    queries = args.queries.read_bytes().splitlines()
    filt = Filter(layout)
    for key in members:
        filt.add(positions(layout, hash_words(key, args.seed)))
    results = []
    for key in queries:
        expected = key in members
        probable = filt.contains(positions(layout, hash_words(key, args.seed)))
        results.append({"key_hex": key.hex(), "member": expected, "probably_present": probable})
    print(json.dumps({"distinct_members": len(members), "queries": results,
                      "bits_set": sum(filt.occupancy())}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True, dest="command")
    exp = commands.add_parser("study", help="reproduce the synthetic factorial experiment")
    exp.add_argument("--output", type=Path, required=True)
    exp.add_argument("--seeds", type=int, default=SEEDS)
    exp.add_argument("--queries", type=int, default=QUERIES, help="absent queries per seed per layout")
    exp.set_defaults(run=study)
    demo = commands.add_parser("inspect", help="test a newline-separated key stream against inserted keys")
    demo.add_argument("members", type=Path)
    demo.add_argument("queries", type=Path)
    demo.add_argument("--bits", type=int, default=BITS)
    demo.add_argument("--block", type=int, help="block width in bits, defaults to entire bitmap")
    demo.add_argument("--probes", type=int, default=PROBES)
    demo.add_argument("--routing", choices=("uniform", "skew"), default="uniform")
    demo.add_argument("--seed", type=int, default=0)
    demo.set_defaults(run=inspect)
    args = parser.parse_args()
    try:
        args.run(args)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    main()
