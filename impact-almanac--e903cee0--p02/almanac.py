"""Impact Almanac. All quantities use SI units and unit mass."""
import argparse
import csv
from collections import Counter
from decimal import Decimal, ROUND_CEILING, localcontext
import json
from itertools import product
from math import fsum, isfinite, sqrt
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
        previous_energy = energy0
        for i, hit in enumerate(run.hits, 1):
            truth_t, truth_e = oracle.hit(i)
            energy = (0.5 * hit.after) * hit.after
            if not isfinite(energy):
                raise ValueError("rebound energy exceeds binary64 range; change physical units")
            work = case.gravity * hit.penetration
            pre_kinetic = (0.5 * hit.before) * hit.before
            loss = (1 - case.restitution) * (1 + case.restitution) * pre_kinetic
            if not all(map(isfinite, (work, pre_kinetic, loss))):
                raise ValueError("impact energy terms exceed binary64 range; change physical units")
            defect = fsum((energy, -previous_energy, -work, loss)) / energy0
            law = abs(hit.after + case.restitution * hit.before) / (sqrt(energy0) * sqrt(2))
            max_law = max(law, max_law)
            post_rest = exact_rest is not None and hit.t > exact_rest + 1e-12 * case.t0
            count_after += int(post_rest and energy > 0)
            case_events.append(dict(case=label, method=method, index=i, time_s=hit.t,
                                    oracle_time_s=truth_t, dt_error_t0=(hit.t - truth_t) / case.t0,
                                    pre_m_s=hit.before, post_m_s=hit.after,
                                    energy_j=energy, oracle_energy_j=truth_e,
                                    energy_error_e0=(energy - truth_e) / energy0,
                                    penetration_m=hit.penetration, post_accumulation=post_rest,
                                    prior_energy_j=previous_energy, projection_work_j=work,
                                    restitution_loss_j=loss, balance_error_e0=defect))
            previous_energy = energy
        events.extend(case_events)
        paired = case_events[:8]
        if not paired:
            raise ValueError(f"{method}: no representable first impact inside the observation window")
        total_work = fsum(r["projection_work_j"] for r in case_events)
        total_loss = fsum(r["restitution_loss_j"] for r in case_events)
        tail_loss = previous_energy if run.tail_start is not None else 0.
        final_energy = fsum((case.gravity * run.final_height,
                             (0.5 * run.final_velocity) * run.final_velocity))
        budget_error = fsum((final_energy, -energy0, -total_work, total_loss, tail_loss)) / energy0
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
                              end_height_m=run.final_height, end_velocity_m_s=run.final_velocity,
                              total_projection_work_j=total_work, total_restitution_loss_j=total_loss,
                              remaining_tail_loss_j=tail_loss, final_energy_j=final_energy,
                              post_rest_projection_work_j=fsum(r["projection_work_j"] for r in case_events
                                                              if r["post_accumulation"]),
                              max_hit_balance_error_e0=max(abs(r["balance_error_e0"]) for r in case_events),
                              run_balance_error_e0=budget_error))
    return summaries, events


def apex_records(case, events):
    """Predict ballistic peaks from observed launches; match ordinal rebounds before rest."""
    oracle = Oracle(case.height, case.gravity, case.restitution)
    gravity = Decimal(str(case.gravity))
    horizon = Decimal(str(case.stop))
    for event in events:
        row = dict(case=event["case"], method=event["method"], index=event["index"],
                   impact_time_s=event["time_s"], status="ordinal_rebound",
                   time_from_hit_to_apex_s=None, nominal_apex_height_m=None,
                   apex_within_horizon=None, oracle_ordinal_apex_height_m=None,
                   apex_height_error_m=None)
        speed = Decimal(str(event["post_m_s"]))
        if case.restitution == 0:
            row["status"] = "rest_at_impact"
        elif speed <= 0:
            row["status"] = "unresolved_launch"
        else:
            # Decimal range retains small peaks when binary64 energy has underflowed.
            with localcontext() as ctx:
                ctx.prec = 35
                duration = speed / gravity
                height = speed * duration / 2
                row.update(time_from_hit_to_apex_s=duration, nominal_apex_height_m=height,
                           apex_within_horizon=duration <= horizon - Decimal(str(event["time_s"])))
                if event["post_accumulation"]:
                    row["status"] = "post_rest_chatter"
                else:
                    reference = oracle.apex_height(event["index"])
                    row.update(oracle_ordinal_apex_height_m=reference, apex_height_error_m=height-reference)
        yield row


def sweep():
    cases = []
    for h, g, e, step in product((0.5, 2.0), (1.0, 9.81), (0.0, 0.5, 0.85, 1.0),
                                 (0.31, 0.13, 0.06, 0.027)):
        cases.append((f"h{h}_g{g}_e{e}_s{step}", Case(h, g, e, step * sqrt(2 * h / g))))
    return cases + [("aligned", Case(1.0, 2.0, 1.0, 0.25))]


def boundary_sensitivity():
    """Held-out contact convention experiment at the exact first time of 1 second."""
    from dynamics import fly
    results = []
    for dt in (.5, .25, .1, .05, .01, .06):
        case = Case(.5, 1., .5, dt)
        hit = projected(case).hits[0]
        decimal_dt = Decimal(str(dt))
        end_index = int((Decimal(1) / decimal_dt).to_integral_value(rounding=ROUND_CEILING))
        ideal_grid_time = float(end_index * decimal_dt)
        y, v, t = .5, 0., 0.
        for k in range(1, end_index + 1):
            end = k * dt
            y, v = fly(y, v, 1., end - t)
            t = end
        results.append(dict(dt_s=dt, exact_contact_s=1., decimal_grid_end_s=ideal_grid_time,
                            binary_height_at_that_endpoint_m=y, measured_hit_s=hit.t,
                            delay_past_decimal_endpoint_s=hit.t-ideal_grid_time,
                            measured_penetration_m=hit.penetration))
    return results


def coverage_matches(rows):
    """Check the parameter values and multiplicity, independently of the generator."""
    expected = Counter()
    for h, g, e, s in product((.5, 2.), (1., 9.81), (0., .5, .85, 1.), (.31, .13, .06, .027)):
        for method in ("localized", "projected"):
            expected[(f"h{h}_g{g}_e{e}_s{s}", h, g, e, s*sqrt(2*h/g), method)] += 1
    for method in ("localized", "projected"):
        expected[("aligned", 1., 2., 1., .25, method)] += 1
    observed = Counter((r["case"], r["h_m"], r["g_m_s2"], r["restitution"], r["dt_s"], r["method"])
                       for r in rows)
    return observed == expected


def audit(rows):
    loc = [r for r in rows if r["method"] == "localized"]
    grid = [r for r in rows if r["method"] == "projected"]
    control = [r for r in rows if r["case"] == "aligned"]
    def rest_agrees(r):
        if r["restitution"] == 1:
            return r["rest_s"] is None
        return r["rest_s"] is not None and abs(r["rest_s"] - r["oracle_rest_s"]) < 1e-10 * r["t0_s"]
    return {
        "registered_case_method_coverage": coverage_matches(rows),
        "exploratory_energy_budget": all(r["max_hit_balance_error_e0"] < 1e-10
                                         and abs(r["run_balance_error_e0"]) < 1e-10 for r in rows),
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
        rows, events, apexes = [], [], []
        for name, case in cases:
            summary, event_rows = describe(name, case)
            rows.extend(summary)
            events.extend(event_rows)
            apexes.extend(apex_records(case, event_rows))
        args.out.mkdir(exist_ok=True, parents=True)
        write_csv(args.out / "cases.csv", rows)
        write_csv(args.out / "events.csv", events)
        write_csv(args.out / "apexes.csv", apexes)
        if args.action == "sweep":
            write_csv(args.out / "boundary-sensitivity.csv", boundary_sensitivity())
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
