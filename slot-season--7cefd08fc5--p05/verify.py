"""Recompute the envelope by enumerating marked cuts and tolerance corners."""
from copy import deepcopy
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
from season import exact, solve, width_factor

ROOT = Path(__file__).resolve().parent


def load(name):
    return json.loads((ROOT / "examples" / (name + ".json")).read_text(), parse_float=str)


def run_cli(job, fmt="json"):
    return subprocess.run([sys.executable, "-B", str(ROOT / "slot_season.py"), "-", "--format", fmt],
                          input=job, text=True, capture_output=True)


def corner_test(job, cut):
    # From physical coordinates: put left face at x=0, right face at x=opening.
    # Explicitly vary the sign of each error and inspect each physical edge.
    tol = job["tolerance"]
    for moisture, opening_sign, cut_sign, groove_sign in product(
            (job["moisture"]["dry"], job["moisture"]["wet"]), (-1, 1), (-1, 1), (-1, 1)):
        opening = F(job["frame"]["opening"]) + opening_sign * F(tol["opening"])
        milled = cut + cut_sign * F(tol["cut"])
        movement = milled * F("0.00245") * (moisture - job["moisture"]["shop"])
        left_edge = (opening - milled - movement) / 2
        right_edge = opening - left_edge
        for side, penetration in (("left", -left_edge), ("right", right_edge - opening)):
            depth = F(job["frame"][side]) + groove_sign * F(tol["groove"])
            if penetration < F(job["fit"]["engagement"]) or depth - penetration < F(job["fit"]["clearance"]):
                return False
    return True


def main():
    assert 232 * width_factor(F("0.00245"), 11, 8) == F("233.7052")
    print("USDA white fir: 233.7052 mm, handbook rounded 233.7")
    for name, status in (("cabinet", "feasible"), ("shallow", "infeasible_continuous"),
                         ("no-mark", "infeasible_grid"), ("inch", "feasible"),
                         ("shop-wet", "infeasible_continuous"), ("centering-jig", "feasible"),
                         ("relocate-trial", "feasible")):
        job = load(name)
        raw = (ROOT / "examples" / (name + ".json")).read_text()
        for fmt, suffix in (("json","json"),("ticket","txt")):
            proc = run_cli(raw, fmt)
            assert proc.returncode == 0 and not proc.stderr
            assert proc.stdout == (ROOT / "evidence" / "v3" / f"{name}.{suffix}").read_text()
        assert solve(job)["status"] == status
        print(f"{name}: {status}; JSON and ticket reproduced byte for byte")
    r = solve(load("cabinet"))
    assert r["grid"]["count"] == 6 and r["recommendation"]["cut"] == 412
    assert r["measured_trial"]["states"]["dry"]["edges"]["left"]["engagement_margin"] == F("-0.134")
    assert not r["measured_trial"]["passes"]
    base = load("cabinet")
    total = 0
    for left, right, increment, shop in product((9, 11), (8, 10, 13), ("0.5", 2), (6, 10, 14)):
        job = deepcopy(base)
        job["frame"].update(left=left, right=right)
        job["moisture"]["shop"] = shop
        job["increment"] = increment
        result = solve(job)
        g = result["grid"]
        step = F(increment)
        candidates = [i*step for i in range(int(390/step), int(440/step)+1)]
        oracle = [v for v in candidates if corner_test(job, v)]
        actual = [] if not g["count"] else [g["first_at_or_above_min"] + i*step for i in range(g["count"])]
        assert oracle == actual, (job, oracle, actual)
        total += len(candidates)
    print(f"Independent coordinate/corner enumeration: 36 frame/MC/grid variants; {total} trial marks agree")
    # Exact equality at both ends; compare a one-sided physical clearance calculation.
    j = deepcopy(base)
    j["moisture"] = dict(dry=10, shop=10, wet=10)
    j["tolerance"] = dict(opening=0, groove=0, cut=0)
    j["frame"] = dict(opening=500, left=10, right=10)
    j["fit"] = dict(engagement=8, clearance=2)
    r = solve(j)
    assert r["continuous"]["minimum"] == r["continuous"]["maximum"] == 516
    assert r["recommendation"]["cut"] == 516 and r["grid"]["count"] == 1
    j["frame"]["opening"] = "500.000000000001"
    assert solve(j)["status"] == "infeasible_grid"
    print("Tradefox 516 mm static fit, exact point and 10^-12 mm grid miss pass")
    for group, key, bad in (("panel","species","unknown"),("panel","grain","rift"),
                            ("moisture","dry",15),("moisture","shop",3),("tolerance","cut",-1),
                            ("frame","left","0.15"),("fit","engagement",0)):
        bad_job = deepcopy(base)
        bad_job[group][key] = bad
        p = run_cli(json.dumps(bad_job))
        assert p.returncode == 2 and not p.stdout and "Input error:" in p.stderr and "Traceback" not in p.stderr
    for bad_input in ("[]", '{"unit":"in","unit":"mm"}', "{"):
        assert run_cli(bad_input).returncode == 2
    print("10 invalid inputs report an input error")
    import verify_assembly
    import verify_centering
    verify_assembly.main()
    verify_centering.main()
    print("All checks passed")


if __name__ == "__main__":
    main()
