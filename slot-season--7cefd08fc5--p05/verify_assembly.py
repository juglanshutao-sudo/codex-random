"""Reviewer counterexample and its symmetric/units/boundary cases."""
from copy import deepcopy
from fractions import Fraction as F
import json
from pathlib import Path
from season import solve

ROOT = Path(__file__).resolve().parent


def scale(job, k):
    other = deepcopy(job)
    other["unit"] = "in"
    for key in ("frame", "fit", "tolerance"):
        for field, value in other[key].items():
            other[key][field] = str(F(value) * k)
    for key in ("increment", "trial"):
        other[key] = str(F(other[key]) * k)
    return other


def main():
    wet = json.loads((ROOT / "examples/shop-wet.json").read_text(), parse_float=str)
    dry = deepcopy(wet)
    dry.update(moisture={"dry":14, "shop":6, "wet":14}, trial=502)
    for unit, factor in (("mm", F(1)), ("in", F(5, 127))):
        for job, bound, metric, deficit in ((wet, "limiting_maximum", "clearance_min", -3),
                                           (dry, "limiting_minimum", "engagement_min", 1)):
            j = scale(job, factor) if unit == "in" else job
            r = solve(j)
            assert r["status"] == "infeasible_continuous" and "recommendation" not in r
            assert {v["state"] for v in r["continuous"][bound]} == {"shop"}
            trial = r["measured_trial"]
            assert not trial["passes"]
            assert trial["states"]["shop"]["edges"]["left"][metric] == deficit * factor
            for state in ("dry", "wet"):
                for edge in trial["states"][state]["edges"].values():
                    assert min(edge["engagement_margin"], edge["clearance_margin"]) >= 0
            print(f"{unit} shop={j['moisture']['shop']}%: seasonal trial passes, assembly fails; {bound} at shop")
    point = deepcopy(wet)
    point.update(moisture={"dry":10,"shop":10,"wet":10}, fit={"engagement":7,"clearance":1}, trial=514)
    r = solve(point)
    assert r["grid"]["count"] == 1 and r["recommendation"]["cut"] == 514
    assert {v["state"] for v in r["continuous"]["limiting_minimum"]} == {"dry", "shop", "wet"}
    print("All three MCs equal: inclusive lower = upper = 514 mm; pass")


if __name__ == "__main__":
    main()
