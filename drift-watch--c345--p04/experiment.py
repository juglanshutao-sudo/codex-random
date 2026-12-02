"""Finite-watch simulation. Event labels enter only the generator and scoring."""

import csv
import math
import random
import statistics
from dataclasses import dataclass

from detectors import Scores, WARMUP

PREFIX = 100
FOLLOW = 80
CHANGE = WARMUP + PREFIX + 1
END = WARMUP + PREFIX + FOLLOW
PRIMARY_SEED = 20261201
METHODS = ("ph", "window")
FIELDS = ["group", "trial", "max_ph", "max_window", "first_ph", "first_window"]


@dataclass(frozen=True)
class Condition:
    key: str
    shift: float = 0.0
    duration: int = FOLLOW
    rho: float = 0.0


CAL = Condition("calibration")
HOLD = Condition("null")
PRIMARY = Condition("step_050", 0.5)
SCENARIOS = [HOLD, PRIMARY, Condition("step_100", 1.0),
             Condition("pulse_012", 0.5, 12), Condition("ar_null", rho=0.6),
             Condition("ar_step_050", 0.5, rho=0.6)]
ALL = {case.key: case for case in [CAL, *SCENARIOS]}


def measurements(seed, condition, trial):
    rng = random.Random(f"drift-watch-v1/{seed}/{condition.key}/{trial}")
    latent = rng.gauss(0.0, 1.0)
    innovation_sd = math.sqrt(1.0 - condition.rho ** 2)
    for index in range(1, END + 1):
        if index > 1:
            latent = condition.rho * latent + innovation_sd * rng.gauss(0.0, 1.0)
        shift = condition.shift if CHANGE <= index < CHANGE + condition.duration else 0.0
        yield latent + shift


def path_result(values, thresholds):
    detector = Scores()
    maxima = [-math.inf, -math.inf]
    first = [None, None]
    for index, value in enumerate(values, 1):
        scores = detector.update(value)
        if scores is None:
            continue
        for position, score in enumerate(scores):
            if score > maxima[position]:
                maxima[position] = score
            if first[position] is None and score > thresholds[position]:
                first[position] = index
    return maxima, first


def gate(peaks):
    """Nearest-rank empirical quantile; strictly greater scores trigger alarms."""
    return sorted(peaks)[math.ceil(0.95 * len(peaks)) - 1]


def records(seed, condition, count, thresholds):
    for serial in range(count):
        peaks, first = path_result(measurements(seed, condition, serial), thresholds)
        yield dict(zip(FIELDS, [condition.key, serial, *peaks, *first]))


def first_outcome(first, horizon):
    if first is not None and first < CHANGE:
        return "early"
    if first is None:
        return "silent"
    if first >= CHANGE + horizon:
        return "late"
    return "hit"


def restricted_wait(first, horizon):
    if first is not None and first < CHANGE:
        raise ValueError("前置误报不属于变化发生时的风险集")
    return min(horizon + 1, first - CHANGE + 1) if first is not None else horizon + 1


def summarize(rows, condition):
    summary = {}
    n = len(rows)
    if condition.shift == 0.0:
        for method in METHODS:
            k = sum(r[f"first_{method}"] is not None for r in rows)
            summary[method] = {"false_alarms": k, "n": n, "rate": k/n}
        return summary
    horizon = condition.duration
    for method in METHODS:
        vals = [r[f"first_{method}"] for r in rows]
        outcome = [first_outcome(x, horizon) for x in vals]
        early, late = outcome.count("early"), outcome.count("late")
        hits, silent = outcome.count("hit"), outcome.count("silent")
        delays = [x - CHANGE + 1 for x, category in zip(vals, outcome) if category == "hit"]
        at_risk = n - early
        summary[method] = {"n": n, "early": early, "at_risk": at_risk, "hit": hits,
                           "late": late, "silent": silent, "miss": late + silent,
                           "miss_rate": (late + silent)/at_risk if at_risk else None,
                           "early_rate": early/n,
                           "hit_delay": statistics.mean(delays) if hits else None}
    pairs = [(r["first_ph"], r["first_window"]) for r in rows]
    diffs = [restricted_wait(w, horizon) - restricted_wait(p, horizon)
             for p, w in pairs if all(x is None or x >= CHANGE for x in (p, w))]
    center = statistics.mean(diffs) if diffs else None
    half_width = 1.96 * statistics.stdev(diffs)/math.sqrt(len(diffs)) if len(diffs) >= 2 else None
    bounds = [center - half_width, center + half_width] if half_width is not None else None
    summary["common"] = {"n": len(diffs), "horizon": horizon, "window_minus_ph": center, "ci95": bounds}
    return summary


def matched_budget(first, second, n):
    return (3 * n <= 100 * first <= 7 * n and 3 * n <= 100 * second <= 7 * n
            and 100 * abs(first - second) <= 2 * n)


def magnitude_verdict(effect, matched):
    interval = effect["ci95"]
    if not matched or interval is None:
        return "误报预算或区间不足"
    if interval[1] < 8:
        return "近似区间上限低于 8 点"
    if interval[0] >= 8:
        return "近似区间下限达到 8 点"
    return "近似区间仍覆盖 8 点门槛"


def study(seed, calibration_n, holdout_n, shift_n, csv_file):
    writer = csv.DictWriter(csv_file, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    calibration = list(records(seed, CAL, calibration_n, (math.inf, math.inf)))
    thresholds = [gate([row["max_" + m] for row in calibration]) for m in METHODS]
    writer.writerows(calibration)
    groups = {}
    for case in SCENARIOS:
        count = holdout_n if case.shift == 0 else shift_n
        rows = list(records(seed, case, count, thresholds))
        writer.writerows(rows)
        groups[case.key] = summarize(rows, case)
    counts = [groups[HOLD.key][m]["false_alarms"] for m in METHODS]
    matched = matched_budget(*counts, holdout_n)
    effect = groups[PRIMARY.key]["common"]
    if not matched or effect["ci95"] is None:
        decision = "证据不足"
    elif effect["window_minus_ph"] >= 8 and effect["ci95"][0] > 0:
        decision = "点估计达到 8 点且方向区间为正"
    elif effect["ci95"][1] < 8:
        decision = "8 点优势假设被反驳"
    else:
        decision = "证据不足"
    return {"schema": 1, "seed": seed, "sizes": [calibration_n, holdout_n, shift_n],
            "thresholds": dict(zip(METHODS, thresholds)), "matched": matched,
            "decision": decision, "magnitude": magnitude_verdict(effect, matched), "groups": groups}
