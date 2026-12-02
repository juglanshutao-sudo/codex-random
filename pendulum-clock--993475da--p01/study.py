"""Run a matched experiment or the frozen Pendulum Clock matrix."""
import argparse
import csv
import json
from pathlib import Path

from clock import METHODS, diagnose, energy, integrate, period

AMPLITUDES = (0.3, 1.5, 2.5, 3.12)
BUDGETS = (32, 64, 128, 256)


def write_rows(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def match(amplitude, periods, calls, trace=False):
    rows, events, histories = [], [], []
    times = {}
    for method in METHODS:
        tr = integrate(method, amplitude, periods, calls)
        metrics, event = diagnose(tr, amplitude, periods)
        label = {"amplitude": amplitude, "periods": periods, "calls_per_period": calls, "method": method}
        rows.append({**label, **metrics})
        times[method] = event
        for i, actual in enumerate(event):
            expected = (i + 0.25) * period(amplitude)
            events.append({**label, "ordinal": i + 1, "time": actual, "exact_time": expected})
        if trace:
            for t, q, p in zip(tr.t, tr.q, tr.p):
                histories.append({"method": method, "time": t, "q_rad": q, "p": p, "energy": energy(q, p)})

    # Same exact event and horizon for all three methods, even when event counts differ.
    common = min(periods, *(len(values) for values in times.values()))
    for row in rows:
        row["common_crossing_ordinal"] = common or None
        row["common_phase_error_cycles"] = (
            float(times[row["method"]][common - 1] / row["exact_period"] - (common - 0.75))
            if common else None
        )
    return rows, events, histories


def unique_winner(rows, metric):
    ranked = sorted(rows, key=lambda r: abs(r[metric]))
    if abs(ranked[1][metric]) - abs(ranked[0][metric]) <= 1e-10:
        return None
    return ranked[0]["method"]


def evaluate(rows):
    indexed = {(r["amplitude"], r["calls_per_period"], r["method"]): r for r in rows}
    drift_checks = []
    for amplitude in AMPLITUDES[:3]:
        v = abs(indexed[amplitude, 64, "verlet"]["energy_drift"])
        r = abs(indexed[amplitude, 64, "rk4"]["energy_drift"])
        drift_checks.append({"amplitude": amplitude, "verlet": v, "rk4": r, "passed": v <= 0.1*r})
    v = abs(indexed[0.3, 256, "verlet"]["first5_rel_period_bias"])
    r = abs(indexed[0.3, 256, "rk4"]["first5_rel_period_bias"])
    comparisons = []
    for amplitude in AMPLITUDES:
        for calls in BUDGETS:
            group = [indexed[amplitude, calls, method] for method in METHODS]
            eligible = all((row["common_crossing_ordinal"] or 0) >= 6 and
                           not row["crossed_barrier"] for row in group)
            best_e = unique_winner(group, "max_rel_energy_error") if eligible else None
            best_t = unique_winner(group, "common_phase_error_cycles") if eligible else None
            comparisons.append({"amplitude": amplitude, "calls_per_period": calls, "eligible": eligible,
                                "energy_winner": best_e, "timing_winner": best_t,
                                "different_winners": bool(best_e and best_t and best_e != best_t)})
    return {"runs": len(rows), "H1": {"passed": all(d["passed"] for d in drift_checks), "cases": drift_checks},
            "H2": {"passed": r <= 0.5*v, "rk4": r, "verlet": v},
            "H3": {"counterexample_found": any(d["different_winners"] for d in comparisons),
                   "groups": comparisons}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    sweep = commands.add_parser("sweep", help="reproduce the 48 fixed-budget runs")
    case = commands.add_parser("case", help="compare all three integrators on one orbit")
    for sub in (sweep, case):
        sub.add_argument("--out", type=Path, required=True, help="directory for experiment outputs")
    case.add_argument("--amplitude", type=float, default=2.5, help="release angle in radians, (0, pi)")
    case.add_argument("--periods", type=int, default=80)
    case.add_argument("--calls", type=int, default=64, help="force calls per exact period, multiple of four")
    args = parser.parse_args()
    if args.command == "case":
        try:
            rows, events, histories = match(args.amplitude, args.periods, args.calls, trace=True)
        except ValueError as exc:
            parser.error(str(exc))
    else:
        rows, events = [], []
        for amplitude in AMPLITUDES:
            for calls in BUDGETS:
                block, ticks, _ = match(amplitude, 80, calls)
                rows.extend(block)
                events.extend(ticks)

    args.out.mkdir(parents=True, exist_ok=True)
    write_rows(args.out / "runs.csv", rows)
    # A coarse or very short custom case may produce no descending crossings.
    with (args.out / "crossings.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=["amplitude", "periods", "calls_per_period",
                                "method", "ordinal", "time", "exact_time"], lineterminator="\n")
        writer.writeheader()
        writer.writerows(events)
    if args.command == "case":
        write_rows(args.out / "trajectory.csv", histories)
        for row in rows:
            bias = row["common_phase_error_cycles"]
            printed = "unavailable" if bias is None else f"{bias:+.6g}"
            print(f'{row["method"]:7s}  calls {row["force_calls"]:6d}  max |ΔE/E| '
                  f'{row["max_rel_energy_error"]:.6g}  crossing error {printed} cycles')
    else:
        report = evaluate(rows)
        (args.out / "summary.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
        print(f'{len(rows)} runs; H1 {report["H1"]["passed"]}; H2 {report["H2"]["passed"]}; '
              f'H3 counterexample {report["H3"]["counterexample_found"]}')


if __name__ == "__main__":
    main()
