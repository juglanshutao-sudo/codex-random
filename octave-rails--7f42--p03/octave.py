#!/usr/bin/env python3
"""Run a synthetic octave case or the complete registered experiment."""
import argparse
import csv
import json
from itertools import product
from pathlib import Path

from listen import write_demo
from rails import EVEN, ODD, make_pairs, observe, readout, tune


def write_table(path, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run_case(low, b_low, b_upper, decay, fold="odd", seed=None):
    pairs = make_pairs(low, b_low, b_upper, decay)
    train, held = (ODD, EVEN) if fold == "odd" else (EVEN, ODD)
    measured = pairs if seed is None else observe(pairs, seed, .5)
    scales = tune(measured, train)
    results = {name: readout(pairs, scale, train, held) for name, scale in scales.items()}
    return pairs, scales, results


def case(args):
    if args.pairs and args.audio and args.pairs.resolve() == args.audio.resolve():
        raise ValueError("WAV and CSV outputs must use different paths")
    pairs, scales, results = run_case(args.low, args.b_low, args.b_upper, args.decay, args.train)
    held = EVEN if args.train == "odd" else ODD
    print("method   upper_Hz     cents   train_RMS_Hz   held_RMS_Hz   first_beat_Hz   all_RMS_Hz")
    rows = []
    for name, metrics in results.items():
        scale = scales[name]
        print(f"{name:5} {2*args.low*scale:11.4f} {metrics['cents']:9.4f}"
              f" {metrics['train_hz']:14.4f} {metrics['held_hz']:13.4f}"
              f" {metrics['first_hz']:15.4f} {metrics['all_hz']:12.4f}")
        for p in pairs:
            rows.append({"method": name, "k": p.k, "partition": "held" if p.k in held else "train",
                         "low_partial_hz": p.low_hz, "upper_partial_hz": scale*p.upper_hz,
                         "weight": p.weight, "beat_hz": abs(p.low_hz-scale*p.upper_hz)})
    if args.audio:
        write_demo(args.audio, pairs[args.pair - 1], scales, args.decay)
    if args.pairs:
        write_table(args.pairs, rows)


def outcome(results):
    multi, first, tet = (results[x]["held_hz"] for x in ("multi", "first", "tet"))
    return multi <= .8*first and multi < tet


def study(args):
    args.out.mkdir(parents=True, exist_ok=True)
    trials, aggregate, count = [], [], 0
    for low, b, stiffness_ratio, decay, fold in product(
        (55, 220, 440), (.00005, .0002, .001), (.5, 2., 4., 8.), (.65, 2.), ("odd", "even")
    ):
        control = stiffness_ratio == 4.
        # Frequency rescales the entire system. Perform stochastic sensitivity only at the reference.
        seeds = [None] + (list(range(24)) if low == 220 and not control else [])
        pass_flags = []
        for seed in seeds:
            _, _, results = run_case(low, b, b*stiffness_ratio, decay, fold, seed)
            common = {"low_hz": low, "b_low": b, "b_ratio": stiffness_ratio, "decay": decay,
                      "train_fold": fold, "noise_sigma_cents": 0. if seed is None else .5,
                      "seed": "" if seed is None else seed}
            for method, metrics in results.items():
                trials.append({**common, "method": method, **metrics})
            if low == 220 and not control:
                hit = outcome(results)
                if seed is None:
                    clean = results
                    if fold == "odd":
                        count += hit
                else:
                    pass_flags.append(hit)
        if low == 220 and not control:
            c_multi, c_first, c_tet = (clean[x]["held_hz"] for x in ("multi", "first", "tet"))
            aggregate.append({"b_low": b, "b_ratio": stiffness_ratio, "decay": decay,
                              "train_fold": fold, "tet_held_hz": c_tet, "first_held_hz": c_first,
                              "multi_held_hz": c_multi, "gain_vs_first_pct": 100*(1-c_multi/c_first),
                              "clean_pass": int(outcome(clean)), "noisy_pass_of_24": sum(pass_flags)})
    summary = {"primary_low_hz": 220, "primary_fold": "odd", "conditions_passing": count,
               "conditions_total": 18, "required": 12,
               "hypothesis": "supported on this grid" if count >= 12 else "refuted on this grid",
               "raw_method_rows": len(trials), "seed_count": 24}
    write_table(args.out/"trials.csv", trials)
    write_table(args.out/"conditions.csv", aggregate)
    (args.out/"summary.json").write_text(json.dumps(summary, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(required=True, dest="command")
    c = modes.add_parser("case", help="compare tuning methods on one synthetic octave")
    c.add_argument("--low", type=float, default=220., help="lower first partial, Hz (20–2000)")
    c.add_argument("--b-low", type=float, default=.0002, help="dimensionless lower string coefficient")
    c.add_argument("--b-upper", type=float, default=.0004, help="dimensionless upper coefficient")
    c.add_argument("--decay", type=float, default=.65, help="amplitude exponent p in n^(-p), 0–6")
    c.add_argument("--train", choices=("odd", "even"), default="odd")
    c.add_argument("--pairs", type=Path, metavar="CSV", help="write per-pair physical measurements")
    c.add_argument("--audio", type=Path, metavar="WAV", help="render one pair in all three tunings")
    c.add_argument("--pair", type=int, choices=range(1, 7), default=4, help="pair for the WAV")
    c.set_defaults(action=case)
    s = modes.add_parser("study", help="reproduce clean, control and perturbed experiments")
    s.add_argument("--out", type=Path, required=True, help="directory for three result files")
    s.set_defaults(action=study)
    args = parser.parse_args()
    try:
        args.action(args)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"octave: {exc}\n")


if __name__ == "__main__":
    main()
