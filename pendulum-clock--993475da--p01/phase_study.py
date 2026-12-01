"""Compare two releases on the same analytical orbit and identical integration mesh."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

from clock import METHODS, diagnose, energy, integrate, period
from study import BUDGETS, write_rows

ANGLES = (0.3, 2.5, 3.0, 3.08, 3.12)
OFFSETS = {"turning": 0.25, "bottom": 0.5}


def compare_pair(amplitude, periods, calls, method):
    reference = period(amplitude)
    label = {"amplitude": amplitude, "periods": periods, "calls_per_period": calls, "method": method}
    runs, events, ticks = [], [], {}
    for release, offset in OFFSETS.items():
        tr = integrate(method, amplitude, periods, calls, release=release)
        metrics, observed = diagnose(tr, amplitude, periods)
        ticks[release] = observed
        outside = np.flatnonzero(np.abs(tr.q) >= math.pi)
        first = int(outside[0]) if len(outside) else None
        runs.append({**label, "release": release, "initial_q": tr.q[0], "initial_p": tr.p[0],
                     "initial_energy": energy(tr.q[0], tr.p[0]),
                     "separatrix_gap": 2 * math.cos(amplitude / 2)**2,
                     "max_abs_angle": np.max(np.abs(tr.q)),
                     "first_escape_step": first,
                     "first_escape_time": tr.t[first] if first is not None else None, **metrics})
        for i, t in enumerate(observed):
            events.append({**label, "release": release, "ordinal": i + 1, "time": t,
                           "exact_time": (i + offset) * reference})

    escaped = [r["release"] for r in runs if r["crossed_barrier"]]
    common = min(periods, len(ticks["turning"]), len(ticks["bottom"]))
    eligible = not escaped and common >= 6
    pair = {**label, "escaped": "+".join(escaped) if escaped else "neither",
            "paired_ordinal": common if eligible else None}
    for release, offset in OFFSETS.items():
        error = None
        if eligible:
            expected = (common - 1 + offset) * reference
            error = float((ticks[release][common - 1] - expected) / reference)
        pair[f"{release}_phase_error_cycles"] = error
    return runs, events, pair


def study(amplitudes, calls, periods, destination):
    runs, events, pairs = [], [], []
    for amplitude in amplitudes:
        for budget in calls:
            for method in METHODS:
                pair_runs, pair_events, pair = compare_pair(amplitude, periods, budget, method)
                runs.extend(pair_runs)
                events.extend(pair_events)
                pairs.append(pair)
    summary = {"runs": len(runs), "pairs": len(pairs),
               "escape_counts": {key: sum(row["escaped"] == key for row in pairs)
                                 for key in ("neither", "turning", "bottom", "turning+bottom")},
               "phase_dependent_escapes": sum(row["escaped"] in ("turning", "bottom") for row in pairs),
               "timing_eligible_pairs": sum(row["paired_ordinal"] is not None for row in pairs)}
    destination.mkdir(parents=True, exist_ok=True)
    write_rows(destination / "runs.csv", runs)
    write_rows(destination / "pairs.csv", pairs)
    with (destination / "crossings.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=[
            "amplitude", "periods", "calls_per_period", "method", "release", "ordinal",
            "time", "exact_time"], lineterminator="\n")
        writer.writeheader()
        writer.writerows(events)
    (destination / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--amplitudes", nargs="+", type=float, default=ANGLES)
    parser.add_argument("--calls", nargs="+", type=int, default=BUDGETS)
    parser.add_argument("--periods", type=int, default=80)
    args = parser.parse_args()
    try:
        summary = study(args.amplitudes, args.calls, args.periods, args.out)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
