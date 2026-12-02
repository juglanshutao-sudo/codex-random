"""Impact Almanac. All quantities use SI units and unit mass."""
import argparse
import csv
import json
from itertools import product
from math import sqrt
from pathlib import Path

from dynamics import Case, localized, projected
from oracle import Oracle


def describe(label, case):
    oracle = Oracle(case.height, case.gravity, case.restitution)
    exact_rest = oracle.rest()
    energy0 = case.gravity * case.height
    events, summaries = [], []
    for method, solver in (("localized", localized), ("projected", projected)):
        run = solver(case)
        case_events = []
        count_after = 0
        max_law = 0.0
        for i, hit in enumerate(run.hits, 1):
            truth_t, truth_e = oracle.hit(i)
            energy = hit.after ** 2 / 2
            law = abs(hit.after + case.restitution * hit.before) / sqrt(2 * energy0)
            max_law = max(law, max_law)
            post_rest = exact_rest is not None and hit.t > exact_rest + 1e-12 * case.t0
            count_after += int(post_rest and energy > 0)
            case_events.append(dict(case=label, method=method, index=i, time_s=hit.t,
                                    oracle_time_s=truth_t, dt_error_t0=(hit.t - truth_t) / case.t0,
                                    pre_m_s=hit.before, post_m_s=hit.after,
                                    energy_j=energy, oracle_energy_j=truth_e,
                                    energy_error_e0=(energy - truth_e) / energy0,
                                    penetration_m=hit.penetration, post_accumulation=post_rest))
        events.extend(case_events)
        paired = case_events[:8]
        summaries.append(dict(case=label, h_m=case.height, g_m_s2=case.gravity,
                              restitution=case.restitution, dt_s=case.dt, t0_s=case.t0,
                              horizon_s=case.stop, method=method, hits=len(run.hits),
                              paired=len(paired), rest_s=run.rest_time, oracle_rest_s=exact_rest,
                              tail_start_s=run.tail_start, post_rest_rebounds=count_after,
                              max_law_residual=max_law,
                              first_time_error_t0=paired[0]["dt_error_t0"],
                              first_energy_error_e0=paired[0]["energy_error_e0"],
                              max8_time_error_t0=max(abs(r["dt_error_t0"]) for r in paired),
                              max8_energy_error_e0=max(abs(r["energy_error_e0"]) for r in paired),
                              end_height_m=run.final_height, end_velocity_m_s=run.final_velocity))
    return summaries, events


def sweep():
    cases = []
    for h, g, e, step in product((0.5, 2.0), (1.0, 9.81), (0.0, 0.5, 0.85, 1.0),
                                 (0.31, 0.13, 0.06, 0.027)):
        cases.append((f"h{h}_g{g}_e{e}_s{step}", Case(h, g, e, step * sqrt(2 * h / g))))
    return cases + [("aligned", Case(1.0, 2.0, 1.0, 0.25))]


def audit(rows):
    loc = [r for r in rows if r["method"] == "localized"]
    grid = [r for r in rows if r["method"] == "projected"]
    control = [r for r in rows if r["case"] == "aligned"]
    def rest_agrees(r):
        if r["restitution"] == 1:
            return r["rest_s"] is None
        return r["rest_s"] is not None and abs(r["rest_s"] - r["oracle_rest_s"]) < 1e-10 * r["t0_s"]
    return {
        "all_localized_first_eight": all(r["paired"] == (1 if r["restitution"] == 0 else 8)
                                        and r["max8_time_error_t0"] < 1e-10
                                        and r["max8_energy_error_e0"] < 1e-10 for r in loc),
        "all_localized_terminal_times": all(rest_agrees(r) for r in loc),
        "projected_first_impact_bound": all(-1e-12 <= r["first_time_error_t0"]
                                            <= r["dt_s"] / r["t0_s"] + 1e-12 for r in grid),
        "energy_error_with_correct_reset": any(abs(r["first_energy_error_e0"]) > .01
                                               and r["max_law_residual"] < 1e-12 for r in grid),
        "post_accumulation_chatter": any(r["post_rest_rebounds"] > 0 and r["restitution"] in (.5, .85)
                                         for r in grid) and all(r["post_rest_rebounds"] == 0 for r in loc),
        "aligned_elastic_control": len(control) == 2 and all(r["paired"] == 8
                                       and max(r["max8_time_error_t0"], r["max8_energy_error_e0"]) < 1e-10
                                       for r in control),
    }


def write_csv(path, rows):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="action", required=True)
    sweep_arg = subs.add_parser("sweep", help="run the preregistered experiment")
    sweep_arg.add_argument("--out", type=Path, required=True)
    single = subs.add_parser("case", help="run one release from rest")
    for name, unit in (("height", "m"), ("gravity", "m/s²"), ("restitution", "dimensionless"),
                       ("step", "s")):
        single.add_argument("--" + name, type=float, required=True, help=unit)
    single.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        cases = sweep() if args.action == "sweep" else [
            ("custom", Case(args.height, args.gravity, args.restitution, args.step))]
        rows, events = [], []
        for name, case in cases:
            summary, event_rows = describe(name, case)
            rows.extend(summary)
            events.extend(event_rows)
        args.out.mkdir(exist_ok=True, parents=True)
        write_csv(args.out / "cases.csv", rows)
        write_csv(args.out / "events.csv", events)
        if args.action == "sweep":
            result = audit(rows)
            print(json.dumps(result, indent=2))
            (args.out / "checks.json").write_text(json.dumps(result, indent=2) + "\n")
            return int(not all(result.values()))
        print(json.dumps(rows, indent=2))
    except (ValueError, OSError, OverflowError) as exc:
        parser.exit(2, f"almanac: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
