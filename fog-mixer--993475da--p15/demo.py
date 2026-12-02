"""Sweep warm-stream dry mass fraction and locate both fog boundaries."""
import argparse
import csv
import json
import sys

from fog_mixer import mix

PRESSURES = (75.0, 101.325, 115.0)


def run(fraction, pressure):
    case = {"pressure_kpa": pressure,
            "streams": [{"temperature_c": 5, "rh_percent": 80, "dry_flow_kg_s": 1-fraction},
                        {"temperature_c": 35, "rh_percent": 80, "dry_flow_kg_s": fraction}]}
    result = mix(case)
    o = result["outlet"]
    b = result["balance"]
    return {"pressure_kpa": pressure, "warm_fraction": fraction, "phase": o["phase"],
            "trial_rh_percent": result["all_vapor_trial"]["rh_percent"],
            "outlet_temperature_c": o["temperature_c"], "liquid_g_kg_da": o["liquid_kg_kg_da"]*1000,
            "water_residual_kg_s": b["water_residual_kg_s"], "enthalpy_residual_kw": b["enthalpy_residual_kw"]}


def transition(pressure, left, right):
    def excess(x):
        return run(x, pressure)["trial_rh_percent"] - 100
    first = excess(left)
    if first * excess(right) > 0:
        raise RuntimeError("transition bracket lost")
    for _ in range(45):
        mid = (left + right) / 2
        if first * excess(mid) > 0:
            left = mid
        else:
            right = mid
    return (left + right) / 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", action="store_true", help="emit every simulation row")
    args = parser.parse_args()
    all_rows = []
    summary = []
    for pressure in PRESSURES:
        rows = [run(i / 100, pressure) for i in range(101)]
        peak = max(rows, key=lambda r: r["liquid_g_kg_da"])
        transitions = [transition(pressure, a["warm_fraction"], b["warm_fraction"])
                       for a, b in zip(rows, rows[1:]) if (a["phase"] == "fog") != (b["phase"] == "fog")]
        all_rows.extend(rows)
        summary.append({"pressure_kpa": pressure, "fog_boundaries_warm_mass_fraction": transitions,
                        "sampled_peak_warm_fraction": peak["warm_fraction"],
                        "sampled_peak_liquid_g_kg_da": peak["liquid_g_kg_da"],
                        "max_abs_water_residual_kg_s": max(abs(r["water_residual_kg_s"]) for r in rows),
                        "max_abs_enthalpy_residual_kw": max(abs(r["enthalpy_residual_kw"]) for r in rows)})
    if args.csv:
        writer = csv.DictWriter(sys.stdout, fieldnames=all_rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(all_rows)
    else:
        print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
