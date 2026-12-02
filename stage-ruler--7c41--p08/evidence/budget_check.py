"""Cross-check the saved CLI reports against rational endpoint and scale calculations."""
from fractions import Fraction
from itertools import combinations
import math
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import stage_ruler as sr


def check_offsets():
    for name, expected in [("v1-offset", [.25, 0, 0]), ("v2-offset", [.25, .25, 0])]:
        rows = sr.replay(sr.read_json(ROOT / "evidence" / f"{name}.json"))["results"]
        lengths = [row["length_um"] for row in rows]
        assert lengths == expected
        print(f"{name}: local, translated, coincident [um] = {lengths}")

    rng = random.Random(7)
    count = 10000
    for _ in range(count):
        a, b = [f"{rng.randint(-10**55, 10**55)}e{rng.randint(-600, 200)}" for _ in range(2)]
        exact = Fraction(b) - Fraction(a)
        try:
            calculated = sr.pixel_delta(a, b)
        except ValueError:
            assert exact and float(exact) == 0
        else:
            assert calculated == float(exact)
    print(f"Random seed 7: {count} endpoint differences matched exact rational rounding or underflow rejection")


def check_budget():
    report = sr.replay(sr.read_json(ROOT / "evidence/v3-report.json"))
    result, = report["results"]
    source, = report["calibration"]["reference_rows"]
    pitch = Fraction(source["pitch"])
    u_pitch = Fraction(source["expanded_u"]) / Fraction(source["k"])
    displacements = []
    for axis in "xy":
        points = [(int(row["index"]), Fraction(row["px"])) for row in report["calibration"]["marks"]
                  if row["axis"] == axis]
        # Pairwise differences give the least-squares pixels per division without an intercept.
        pairs = [(j - i, y - x) for (i, x), (j, y) in combinations(points, 2)]
        px_per_division = sum(di * dp for di, dp in pairs) / sum(di * di for di, dp in pairs)
        dx = Fraction(result[f"{axis}2"]) - Fraction(result[f"{axis}1"])
        displacements.append(dx / abs(px_per_division))

    def length(p):
        return math.hypot(*(float(d * p) for d in displacements))

    nominal, below, above = [length(p) for p in (pitch, pitch - u_pitch, pitch + u_pitch)]
    joint_u = (above - below) / 2
    assert math.isclose(nominal, result["length_um"], rel_tol=1e-14)
    assert math.isclose(joint_u, result["u_shared_pitch_um"], rel_tol=1e-14)
    combined = math.hypot(result["u_fit_um"], joint_u)
    assert math.isclose(combined, result["u_fit_and_pitch_um"], rel_tol=1e-14)
    assert round(float(u_pitch / pitch * 100), 2) == 2.49  # NIST SP 250-96, Appendix A
    print(f"Feature C relative pitch standard uncertainty = {float(u_pitch / pitch * 100):.8f}%")
    print(f"Joint pitch perturbation: L(p-u), L(p), L(p+u) [um] = {below:.12f}, {nominal:.12f}, {above:.12f}")
    print(f"Fit, shared pitch, combined standard uncertainties [um] = {result['u_fit_um']:.12f}, "
          f"{joint_u:.12f}, {combined:.12f}")


if __name__ == "__main__":
    check_offsets()
    check_budget()
