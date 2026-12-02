"""Controlled experiments on the project's fixed, synthetic reservoir benchmark."""
import argparse
import tempfile
from pathlib import Path

from data.make_seasons import FIELDS, observations
from reservoir import SCALE, Config, Day, read_cases, replay, summarize
from study import write_csv

BASE = Path(__file__).resolve().parent
REGIMES = ("announced", "false-alarm", "late-pulse")
METRICS = ("score_mwh_eq", "shortage_m3", "spill_m3", "energy_mwh")


def signal_days(days, kind):
    """Replace only the publicly available prior, never the observation or contract."""
    if kind == "published":
        return days
    if kind == "constant1":
        return [Day(d.inflow, d.demand, 1) for d in days]
    if kind == "phase-late3":
        return [Day(d.inflow, d.demand, days[(t-3) % len(days)].prior) for t, d in enumerate(days)]
    raise ValueError(f"unknown public signal: {kind}")


def measure(days, policy, **settings):
    cfg = Config()
    return summarize(replay(days, cfg, policy, **settings), cfg)


def paired(metric, reference):
    return {key: round(metric[key]-reference[key], 6) for key in METRICS}


def v2_experiments(cases):
    signals, reserves = [], []
    for name, days in cases.items():
        published = measure(days, "rolling")
        for kind in ("published", "constant1", "phase-late3"):
            stats = measure(signal_days(days, kind), "rolling")
            diff = paired(stats, published)
            signals.append(dict(scenario=name, signal=kind, **stats,
                                delta_score_vs_published=diff["score_mwh_eq"],
                                delta_shortage_vs_published_m3=diff["shortage_m3"],
                                delta_spill_vs_published_m3=diff["spill_m3"],
                                delta_energy_vs_published_mwh=diff["energy_mwh"]))
        for reserve in range(Config().capacity + 1):
            reserves.append(dict(scenario=name, reserve_units=reserve,
                                 **measure(days, "reserve", reserve=reserve)))
    trace = []
    cfg = Config(3, 2, 2, 2)
    for horizon in (1, 2):
        rows = replay([Day(2, 1, 0), Day(2, 2, 0)], cfg, "rolling", horizon=horizon)
        score = summarize(rows, cfg)["score_mwh_eq"]
        trace.extend(dict(horizon=horizon, **r, episode_score_mwh_eq=score) for r in rows)
    return {"signals.csv": signals, "reserves.csv": reserves, "horizon-witness.csv": trace}



def split_fold(training_pool, test_pool, held_regime):
    training = [n for n in training_pool if n.split("/")[0] != held_regime]
    testing = [n for n in test_pool if n.split("/")[0] == held_regime]
    if {n.split("/")[1] for n in training} & {n.split("/")[1] for n in testing}:
        raise ValueError("training and test noise seeds overlap")
    return training, testing


def select_setting(scores):
    """All training episodes have equal length. Ties choose the smallest setting."""
    return max(sorted(scores), key=lambda k: sum(round(x * SCALE) for x in scores[k]))


def v3_experiments(training_cases):
    observations_csv = []
    fresh = {}
    for row in observations(range(8, 16)):
        name, day, inflow, demand, prior = row
        fresh.setdefault(name, []).append(Day(inflow, demand, prior))
        observations_csv.append(dict(zip(FIELDS, row)))
    strategies = {"rolling": list(range(-2, 3)), "reserve": list(range(Config().capacity+1))}
    train_results = {}
    for name, days in training_cases.items():
        for policy, candidates in strategies.items():
            for value in candidates:
                params = {"bias": value} if policy == "rolling" else {"reserve": value}
                train_results[name, policy, value] = measure(days, policy, **params)["score_mwh_eq"]

    fits, test_scores, deltas, windows = [], [], [], []
    for held in REGIMES:
        train, test = split_fold(training_cases, fresh, held)
        chosen = {}
        for policy, candidates in strategies.items():
            scores = {v: [train_results[n, policy, v] for n in train] for v in candidates}
            chosen[policy] = select_setting(scores)
            for value in candidates:
                for name, score in zip(train, scores[value]):
                    fits.append(dict(held_regime=held, training_scenario=name, policy=policy,
                                     setting_units=value, score_mwh_eq=score, selected=int(value==chosen[policy])))
        for name in test:
            days = fresh[name]
            alternatives = {"rolling-fit": measure(days, "rolling", bias=chosen["rolling"]),
                            "reserve-fit": measure(days, "reserve", reserve=chosen["reserve"]),
                            "rolling-v1": measure(days, "rolling"),
                            "reserve-v1": measure(days, "reserve", reserve=4),
                            "oracle": measure(days, "oracle")}
            for policy, result in alternatives.items():
                test_scores.append(dict(held_regime=held, scenario=name, policy=policy,
                                        fitted_bias_units=chosen["rolling"] if policy=="rolling-fit" else None,
                                        fitted_reserve_units=chosen["reserve"] if policy=="reserve-fit" else None,
                                        **result))
            for left, right in (("rolling-fit", "reserve-fit"), ("rolling-fit", "rolling-v1"),
                                ("reserve-fit", "reserve-v1")):
                delta = paired(alternatives[left], alternatives[right])
                deltas.append(dict(held_regime=held, scenario=name, left=left, right=right,
                                   **{"delta_"+k: v for k,v in delta.items()}))
            reference = alternatives["rolling-v1"]
            for horizon in (1, 2, 4, 8):
                for weight in (0, 500_000, 1_000_000):
                    stats = measure(days, "rolling", horizon=horizon, window_cost=weight)
                    windows.append(dict(scenario=name, horizon_days=horizon,
                                        truncated_penalty_mwh_eq_per_cell=weight/SCALE, **stats,
                                        delta_score_vs_h4_cost_05=round(stats["score_mwh_eq"]-reference["score_mwh_eq"], 6)))
    return {"holdout-input.csv": observations_csv, "training-grid.csv": fits, "heldout-scores.csv": test_scores,
            "heldout-deltas.csv": deltas, "window-control.csv": windows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("v2", "v3"))
    parser.add_argument("--output", required=True, type=Path, help="a new or empty output directory")
    args = parser.parse_args()
    try:
        if args.output.exists() and (not args.output.is_dir() or any(args.output.iterdir())):
            raise ValueError("output must be new or empty")
        cases = read_cases(BASE/"data/seasons.csv")
        outputs = v2_experiments(cases) if args.stage == "v2" else v3_experiments(cases)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=args.output.parent) as tmp:
            staging = Path(tmp)/"run"
            staging.mkdir()
            for name, rows in outputs.items():
                write_csv(staging/name, rows)
            staging.replace(args.output)
        for name, rows in outputs.items():
            print(f"{name}: {len(rows)} rows")
    except (OSError, ValueError) as exc:
        parser.exit(2, f"research: {exc}\n")


if __name__ == "__main__":
    main()
