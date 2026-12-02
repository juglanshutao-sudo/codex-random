"""Exploratory tracking-time experiments for the 1 Hz simulated heater."""
import argparse
import json
from collections import defaultdict
from dataclasses import replace
from pathlib import Path
from statistics import median

from bench import save_rows
from model import KI, KP, design, score, simulate


TRACKING_TIMES = (1, 5, 15, 45, KP / KI, 300, 900, 3000, 100000)
HOLD_TIMES = (5, 30, 60, 120, 240, 420, 900)


def study_cases():
    base = [c for c in design() if c.hold == 5]
    return [replace(c, hold=hold) for hold in HOLD_TIMES for c in base]


def tracking_seconds(text):
    try:
        seconds = float(text)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Tracking time must be a number in seconds") from exc
    if not 1.0 <= seconds < float("inf"):
        raise argparse.ArgumentTypeError("Tracking time must be finite and at least 1 s")
    return seconds


def gains(tracking, baseline):
    return 1 - tracking["iae_c_s"] / baseline["iae_c_s"]


def evaluate(case, tracking_time):
    scores = {s: score(case, simulate(case, s, tracking_time))
              for s in ("plain", "conditional", "tracking")}
    return dict(case_id=case.id, tracking_time_s=tracking_time, sample_period_s=1,
                gain_c_per_pct=case.gain, tau_s=case.tau, delay_s=case.delay,
                hold_s=case.hold, noise_seed=case.seed, controller_metrics=scores,
                reduction_vs_plain=gains(scores["tracking"], scores["plain"]),
                reduction_vs_conditional=gains(scores["tracking"], scores["conditional"]))


def study_rows():
    for case in study_cases():
        plain = score(case, simulate(case, "plain"))
        conditional = score(case, simulate(case, "conditional"))
        for tt in TRACKING_TIMES:
            tracking = score(case, simulate(case, "tracking", tt))
            yield dict(case_id=case.id, hold_s=case.hold, gain_c_per_pct=case.gain,
                       tau_s=case.tau, delay_s=case.delay, noise_seed=case.seed,
                       sensor="clean" if case.seed is None else "noisy", tracking_time_s=tt,
                       plain_iae_c_s=plain["iae_c_s"], conditional_iae_c_s=conditional["iae_c_s"],
                       tracking_iae_c_s=tracking["iae_c_s"], tracking_release_s=tracking["release_s"],
                       tracking_settled_s=tracking["settled_s"], tracking_travel_pct=tracking["travel_pct"],
                       tracking_switch_integral_pct=tracking["switch_integral_pct"],
                       reduction_vs_plain=gains(tracking, plain),
                       reduction_vs_conditional=gains(tracking, conditional))


def strata(rows):
    groups = defaultdict(list)
    for r in rows:
        groups[(r["hold_s"], r["tracking_time_s"], r["delay_s"], r["sensor"])].append(r)
    for (hold, tt, delay, sensor), group in sorted(groups.items()):
        gains_plain = [r["reduction_vs_plain"] for r in group]
        gains_conditional = [r["reduction_vs_conditional"] for r in group]
        yield dict(hold_s=hold, tracking_time_s=tt, delay_s=delay, sensor=sensor,
                   cells=len(group), worse_than_plain=sum(g < 0 for g in gains_plain),
                   equal_to_plain=sum(g == 0 for g in gains_plain),
                   at_least_20pct_vs_plain=sum(g >= .20 for g in gains_plain),
                   median_reduction_vs_plain=median(gains_plain),
                   median_reduction_vs_conditional=median(gains_conditional))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    case_parser = commands.add_parser("case", help="score one tracking time and two matched baselines")
    case_parser.add_argument("case_id", help="see tracking.py cases")
    case_parser.add_argument("--tracking-time-s", required=True, type=tracking_seconds,
                             help="tracking time constant in seconds (finite and >= 1)")
    study_parser = commands.add_parser("study", help="export the full exploratory grid and strata")
    study_parser.add_argument("directory", type=Path)
    commands.add_parser("cases", help="list all exploratory case IDs")
    args = parser.parse_args()
    if args.action == "study":
        args.directory.mkdir(parents=True, exist_ok=True)
        rows = list(study_rows())
        groups = list(strata(rows))
        save_rows(args.directory / "pairs.csv", rows)
        save_rows(args.directory / "strata.csv", groups)
        print(f"Saved {len(rows)} paired comparisons in {len(groups)} strata.")
        return
    cases = {c.id: c for c in study_cases()}
    if args.action == "cases":
        print("\n".join(cases))
        return
    if args.case_id not in cases:
        parser.error("Unknown case ID. Run python3 tracking.py cases to list case IDs.")
    print(json.dumps(evaluate(cases[args.case_id], args.tracking_time_s), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
