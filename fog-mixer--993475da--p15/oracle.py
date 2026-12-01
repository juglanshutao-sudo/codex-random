"""Cross-check against PsychroLib 2.5.0 SI using liquid loading as the unknown."""
import argparse
import csv
from importlib.metadata import version
import json
import random
import sys

import psychrolib as psy

from fog_mixer import mix

psy.SetUnitSystem(psy.SI)
SEED = 15321
# Independent property correlations differ slightly. SI errors here are
# engineering tolerances over the stated experiment, not certified accuracy.
LIMITS = {"temperature_error_c": 0.012, "vapor_error_g_kg_da": 0.10,
          "liquid_error_g_kg_da": 0.02, "rh_error_percent_points": 0.04}


def reference(case):
    p = case["pressure_kpa"] * 1000
    streams = case["streams"]
    flow = sum(s["dry_flow_kg_s"] for s in streams)
    water, energy = 0.0, 0.0
    for s in streams:
        t = s["temperature_c"]
        w = psy.GetHumRatioFromRelHum(t, s["rh_percent"]/100, p)
        fraction = s["dry_flow_kg_s"]/flow
        water += w * fraction
        energy += psy.GetMoistAirEnthalpy(t, w) * fraction  # J/kg dry air
    t_trial = psy.GetTDryBulbFromEnthalpyAndHumRatio(energy, water)
    rh_trial = psy.GetRelHumFromHumRatio(t_trial, water, p)
    if rh_trial <= 1 + 1e-12:
        return t_trial, water, 0, 100*rh_trial

    # With x kg liquid per kg dry air the energy balance gives T explicitly.
    # Vary x until the remaining vapor is in equilibrium with the liquid.
    def evaluate(x):
        w = water - x
        t = (energy - 2501000*w) / (1006 + 1860*w + 4186*x)
        # At 60 °C, saturation can accommodate the largest input vapor ratio
        # in this domain. The residual may safely be bounded above this point.
        return t, w - psy.GetSatHumRatio(min(t, 60.0), p)

    low, high = 0.0, water
    for _ in range(72):
        mid = (low + high)/2
        if evaluate(mid)[1] > 0:
            low = mid
        else:
            high = mid
    liquid = (low + high)/2
    return evaluate(liquid)[0], water - liquid, liquid, 100


def cases():
    # Full pressure/temperature-domain corners, including equal saturated states.
    for p in (50, 75, 101.325, 120):
        for t1, t2 in ((0, 60), (0, 0), (60, 60), (5, 35)):
            for rh in (20, 80, 100):
                for f in (0.1, 0.5, 0.9):
                    yield {"pressure_kpa": p, "streams": [
                        {"temperature_c": t1, "rh_percent": rh, "dry_flow_kg_s": 1-f},
                        {"temperature_c": t2, "rh_percent": rh, "dry_flow_kg_s": f}]}
    rng = random.Random(SEED)
    for i in range(400):
        yield {"pressure_kpa": rng.uniform(50, 120),
               "streams": [{"temperature_c": rng.uniform(0, 60), "rh_percent": rng.uniform(0.1, 100),
                            "dry_flow_kg_s": 10**rng.uniform(-2, 2)} for _ in range(2 + i % 5)]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", action="store_true", help="emit inputs, outputs and individual oracle errors")
    args = parser.parse_args()
    rows = []
    for i, case in enumerate(cases()):
        t, vapor, liquid, rh = reference(case)
        o = mix(case)["outlet"]
        rows.append({"case": i, "pressure_kpa": case["pressure_kpa"],
                     "streams_json": json.dumps(case["streams"], separators=(",", ":")),
                     "model_phase": o["phase"], "reference_temperature_c": t,
                     "reference_vapor_g_kg_da": 1000*vapor, "reference_liquid_g_kg_da": 1000*liquid,
                     "reference_rh_percent": rh, "temperature_error_c": o["temperature_c"] - t,
                     "vapor_error_g_kg_da": 1000*(o["vapor_kg_kg_da"] - vapor),
                     "liquid_error_g_kg_da": 1000*(o["liquid_kg_kg_da"] - liquid),
                     "rh_error_percent_points": o["rh_percent"] - rh})
    maxima = {name: max(abs(r[name]) for r in rows) for name in LIMITS}
    if args.csv:
        writer = csv.DictWriter(sys.stdout, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    else:
        print(json.dumps({"psychrolib": version("psychrolib"), "seed": SEED, "cases": len(rows),
                          "fog_cases": sum(r["model_phase"] == "fog" for r in rows),
                          "maximum_absolute_errors": maxima, "tolerances": LIMITS}, indent=2))
    if not all(maxima[k] <= tolerance for k, tolerance in LIMITS.items()):
        sys.exit("An oracle error exceeded tolerance")


if __name__ == "__main__":
    main()
