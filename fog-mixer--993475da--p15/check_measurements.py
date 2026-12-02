"""Re-run the handbook case and a SI measured-input grid against PsychroLib."""
import argparse
import csv
import json
from pathlib import Path
import random
import sys

import psychrolib as psy

from fog_mixer import mix
from oracle import reference

ROOT = Path(__file__).resolve().parent
CHART = {"dry_bulb_c": 19.5, "wet_bulb_c": 14.6}
SEED = 153153
psy.SetUnitSystem(psy.SI)


def checked(case):
    p = case["pressure_kpa"] * 1000
    streams = []
    for s in case["streams"]:
        t = s["temperature_c"]
        if "wet_bulb_c" in s:
            w = psy.GetHumRatioFromTWetBulb(t, s["wet_bulb_c"], p)
            rh = min(100, 100 * psy.GetRelHumFromHumRatio(t, w, p))
        else:
            rh = s["rh_percent"]
            w = psy.GetHumRatioFromRelHum(t, rh/100, p)
        flow = s["volume_flow_m3_s"]/psy.GetMoistAirVolume(t, w, p)
        streams.append({"temperature_c": t, "rh_percent": rh, "dry_flow_kg_s": flow})
    td, water, liquid, _ = reference({"pressure_kpa": p/1000, "streams": streams})
    wet = psy.GetTWetBulbFromHumRatio(td, water, p)
    actual = mix(case)
    o = actual["outlet"]
    flows = [s["dry_flow_kg_s"] for s in streams]
    reference_total = sum(flows)
    row = {"case_json": json.dumps(case, separators=(",", ":")), "model_phase": o["phase"],
           "model_wet_bulb_c": o["wet_bulb_c"], "reference_wet_bulb_c": wet,
           "model_temperature_c": o["temperature_c"], "reference_temperature_c": td,
           "reference_dry_flow_kg_s": reference_total,
           "dry_flow_error_kg_s": actual["total_dry_flow_kg_s"] - reference_total,
           "dry_bulb_error_c": o["temperature_c"] - td,
           "wet_bulb_error_c": None if o["wet_bulb_c"] is None else o["wet_bulb_c"] - wet,
           "liquid_error_g_kg_da": 1000*(o["liquid_kg_kg_da"]-liquid)}
    if row["wet_bulb_error_c"] is None and wet > 0.01:
        raise AssertionError("Liquid-water wet bulb missing within model range")
    return row


def cases():
    yield json.loads((ROOT / "examples/handbook-measured.json").read_text())
    yield {"pressure_kpa": 101.325, "streams": [
        {"temperature_c": 0, "rh_percent": 1, "volume_flow_m3_s": 1},
        {"temperature_c": 2, "rh_percent": 5, "volume_flow_m3_s": 1}]}
    rng = random.Random(SEED)
    for i in range(240):
        pressure = rng.uniform(50, 120)
        streams = []
        for j in range(2 + i%4):
            td = rng.uniform(0, 60)
            rh = rng.uniform(.1, 1)
            tw = psy.GetTWetBulbFromRelHum(td, rh, pressure*1000)
            stream = {"temperature_c": td, "volume_flow_m3_s": rng.uniform(.2, 12)}
            if (i+j)%2 and tw >= 0:
                stream["wet_bulb_c"] = tw
            else:
                stream["rh_percent"] = rh*100
            streams.append(stream)
        yield {"pressure_kpa": pressure, "streams": streams}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", action="store_true")
    args = parser.parse_args()
    rows = [checked(c) for c in cases()]
    maxima = {key: max(abs(r[key]) for r in rows if r[key] is not None)
              for key in ["dry_bulb_error_c", "wet_bulb_error_c", "dry_flow_error_kg_s", "liquid_error_g_kg_da"]}
    tolerances = {"dry_bulb_error_c": .005, "wet_bulb_error_c": .005, "dry_flow_error_kg_s": .005,
                  "liquid_error_g_kg_da": .01}
    if args.csv:
        writer = csv.DictWriter(sys.stdout, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    else:
        print(json.dumps({"seed": SEED, "cases": len(rows), "fog_cases": sum(r["model_phase"] == "fog" for r in rows),
                          "below_liquid_range": sum(r["model_wet_bulb_c"] is None for r in rows),
                          "handbook_chart": CHART, "handbook_comparison": rows[0], "tolerances": tolerances,
                          "maximum_absolute_errors": maxima}, indent=2))
    assert all(maxima[k] <= tol for k, tol in tolerances.items())
    assert abs(rows[0]["model_temperature_c"] - CHART["dry_bulb_c"]) < .2
    assert abs(rows[0]["model_wet_bulb_c"] - CHART["wet_bulb_c"]) < .1


if __name__ == "__main__":
    main()
