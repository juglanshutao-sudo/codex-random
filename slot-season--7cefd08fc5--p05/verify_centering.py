"""Check signed locating limits directly on physical panel and groove coordinates."""
from copy import deepcopy
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path
from season import solve

ROOT = Path(__file__).resolve().parent


def load(name):
    return json.loads((ROOT / "examples" / f"{name}.json").read_text(), parse_float=str)


def fits(j, width, uncertainty, target, drift):
    """Enumerate actual geometries, one season and tolerance corner at a time."""
    tol = j["tolerance"]
    threshold = F(j["fit"]["engagement"])
    gap = F(j["fit"]["clearance"])
    for moisture, opening_sign, width_sign, left_sign, right_sign, position_sign in product(
            j["moisture"].values(), (-1, 1), (-1, 1), (-1, 1), (-1, 1), (-1, 1)):
        opening = F(j["frame"]["opening"]) + opening_sign * F(tol["opening"])
        width_here = (width + width_sign * uncertainty) * (1 + F("0.00245") * (moisture - j["moisture"]["shop"]))
        mid = opening/2 + target + position_sign * drift
        edge_left, edge_right = mid - width_here/2, mid + width_here/2
        bottom_left = -F(j["frame"]["left"]) - left_sign * F(tol["groove"])
        bottom_right = opening + F(j["frame"]["right"]) + right_sign * F(tol["groove"])
        if min(-edge_left, edge_right-opening) < threshold or min(edge_left-bottom_left, bottom_right-edge_right) < gap:
            return False
    return True


def main():
    j = load("centering-jig")
    centered = deepcopy(j)
    centered.pop("centering")
    base = solve(centered)
    r = solve(j)
    assert base["grid"]["count"] == 6 and r["grid"]["count"] == 2
    assert r["recommendation"]["cut"] == 412
    print("Cabinet: 6 centered marks; 2 marks survive ±0.5 mm jig drift")
    count = 0
    endpoints_checked = 0
    for nominal, drift in product((F("-0.75"), F(0), F("0.75")), (F(0), F("0.5"))):
        for right_depth in (10, 11):
            j["frame"]["right"] = right_depth
            j["centering"] = {"offset":str(nominal), "error":str(drift)}
            r = solve(j)
            size_error = F(j["tolerance"]["cut"])
            predicted = r["grid"]
            for i in range(816, 837):
                cut = F(i, 2)
                ok = fits(j, cut, size_error, nominal, drift)
                assert ok == (predicted["first_at_or_above_min"] <= cut <= predicted["last_at_or_below_max"])
                count += 1
            trial = r["measured_trial"]
            place = trial["placement"]
            if place["nearest_feasible_target"] is None:
                assert place["target_min"] > place["target_max"]
                continue
            for key, outside in (("target_min", F("-0.000001")), ("target_max", F("0.000001"))):
                t = place[key]
                assert fits(j, trial["cut"], 0, t, drift)
                assert not fits(j, trial["cut"], 0, t + outside, drift)
                endpoints_checked += 1
    print(f"Signed geometry oracle: {count} marked cuts; {endpoints_checked} inclusive target endpoints and outward 0.000001 mm perturbations agree")
    j = load("relocate-trial")
    r = solve(j)["measured_trial"]
    assert not r["passes"]
    assert r["placement"]["target_min"] == F("-0.7562")
    assert r["placement"]["target_max"] == F("-0.3938")
    j["centering"]["offset"] = "-0.5"
    t = solve(j)["measured_trial"]
    assert t["passes"] and t["placement"]["nearest_feasible_target"] == F("-0.5")
    tolerance = t["placement"]["max_error_at_target"]
    assert fits(j, F(412), 0, F("-0.5"), tolerance)
    assert not fits(j, F(412), 0, F("-0.5"), tolerance + F("0.000001"))
    print(f"412 mm trial: target −0.5 mm passes, maximum drift {float(tolerance):.4f} mm")
    # Reflect the asymmetrical frame left-to-right. Allowed cuts must be identical.
    j["frame"]["left"], j["frame"]["right"] = j["frame"]["right"], j["frame"]["left"]
    j["centering"]["offset"] = "0.5"
    mirrored = solve(j)["measured_trial"]
    assert mirrored["placement"]["target_min"] == -t["placement"]["target_max"]
    assert mirrored["placement"]["target_max"] == -t["placement"]["target_min"]
    assert mirrored["passes"] == t["passes"]
    for bad in ({"offset":1,"error":-1}, {"error":0}, [], {"offset":None,"error":0}):
        j["centering"] = bad
        try:
            solve(j)
        except ValueError:
            continue
        raise AssertionError("invalid centering accepted")
    print("Mirrored placement and 4 invalid centering inputs pass")


if __name__ == "__main__":
    main()
