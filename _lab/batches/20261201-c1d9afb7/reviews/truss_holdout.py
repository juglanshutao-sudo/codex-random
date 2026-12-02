"""Audit the frozen P16 holdout with 55-digit joint equilibrium and complementary energy.

Usage: python truss_holdout.py path/to/lattice.py > truss-holdout-data.json
Dependencies: mpmath, plus the separate solver's own requirements.
"""
import itertools
import json
import subprocess
import sys
from pathlib import Path

import mpmath as mp


mp.mp.dps = 55
NODES = "ABCD"
MEMBERS = ("AB", "BC", "CD", "DA", "AC", "BD")
AREAS_MM2 = (80, 110, 90, 130, 65, 150)
FREE = (("B", 0), ("C", 0), ("C", 1), ("D", 0), ("D", 1))
LOADS = {"I": {"C": [317, -955]}, "II": {"D": [-421, 219]}}
SOLVER_PIN = "870383fa821f86b17f5f88fa9173595caf10ca04"
PROTOCOL_PIN = "272c2b749f4b0be93661198a4a212e42cd895eed"


def geometry(c, d, multiplier):
    coords = {"A": [0, 0], "B": [4, 0], "C": [3 + c, 2], "D": [d, 3]}
    return {
        "units": "m-N-Pa", "nodes": coords, "supports": {"A": "xy", "B": "y"},
        "members": {m: {"nodes": list(m), "A": area * multiplier / 1e6,
                        "E": 70_000_000_000} for m, area in zip(MEMBERS, AREAS_MM2)},
        "cases": LOADS,
    }


def reference(model):
    # Positive tension pulls an endpoint toward the opposite joint.
    equilibrium = mp.matrix(5, 6)
    compliance = []
    for column, name in enumerate(MEMBERS):
        member = model["members"][name]
        a, b = member["nodes"]
        assert a + b == name
        xa, xb = (list(map(lambda x: mp.mpf(str(x)), model["nodes"][i])) for i in (a, b))
        dx = [right - left for left, right in zip(xa, xb)]
        length = mp.sqrt(sum(v*v for v in dx))
        compliance.append(length / (mp.mpf(str(member["A"])) * member["E"]))
        for row, (node, axis) in enumerate(FREE):
            orientation = int(node == a) - int(node == b)
            equilibrium[row, column] = orientation * dx[axis] / length

    determinate = equilibrium[:, :5]  # Remove BD, leaving two triangles.
    stress = list(mp.lu_solve(determinate, -equilibrium[:, 5])) + [mp.mpf(1)]

    def force(loads):
        rhs = mp.matrix([-loads.get(node, (0, 0))[axis] for node, axis in FREE])
        particular = list(mp.lu_solve(determinate, rhs)) + [mp.mpf(0)]
        numerator = sum(k*n*s for k, n, s in zip(compliance, particular, stress))
        denominator = sum(k*s*s for k, s in zip(compliance, stress))
        return [n - numerator/denominator*s for n, s in zip(particular, stress)]

    unit_results = []
    for node, axis in FREE:
        unit = [0, 0]
        unit[axis] = 1
        unit_results.append(force({node: unit}))
    answers = {}
    for case, loads in LOADS.items():
        tension = force(loads)
        displacements = {node: [0., 0.] for node in NODES}
        for (node, axis), virtual in zip(FREE, unit_results):
            displacements[node][axis] = float(sum(k*n*v for k,n,v in
                                                  zip(compliance, tension, virtual)))
        answers[case] = (dict(zip(MEMBERS, map(float, tension))), displacements)
    return answers


def max_displacement_difference(first, second, factor=1.0):
    return max(abs(first[n][axis] / factor - second[n][axis])
               for n in NODES for axis in (0, 1))


def work(load, displacement):
    return sum(f*u for node, vector in load.items() for f,u in zip(vector, displacement[node]))


def run(solver):
    rows, pairs, failures = [], [], []
    for c, d in itertools.product((-0.6, 0.25, 1.25), (-0.4, 0.8)):
        first = None
        for multiplier in (1, 7):
            model = geometry(c, d, multiplier)
            call = subprocess.run([sys.executable, str(solver), "-", "--work", "I", "II"],
                                  input=json.dumps(model), text=True, capture_output=True)
            if call.returncode:
                failures.append({"input": model, "code": call.returncode, "stderr": call.stderr})
                continue
            response = json.loads(call.stdout)
            cases = response["cases"]
            oracle = reference(model)
            diff = abs(work(LOADS["I"], cases["II"]["displacement_m"])
                       - work(LOADS["II"], cases["I"]["displacement_m"]))
            if diff > 1e-10:
                failures.append({"c": c, "d": d, "area_multiplier": multiplier,
                                 "reciprocity_error_J": diff})
            for name, (forces, displacements) in oracle.items():
                case = cases[name]
                errors = {m: abs(case["axial_N"][m] - forces[m]) for m in MEMBERS}
                if max(errors.values()) > 1e-6:
                    failures.append({"input": model, "case": name, "force_errors_N": errors})
                rows.append({"c": c, "d": d, "area_multiplier": multiplier, "case": name,
                             "model": model, "reference_force_N": forces, "cli_force_N": case["axial_N"],
                             "abs_force_error_N": errors, "cli_displacement_m": case["displacement_m"],
                             "reference_displacement_m": displacements,
                             "reference_max_abs_displacement_error_m": max_displacement_difference(
                                 displacements, case["displacement_m"]),
                             "reciprocity_error_J": diff})
                if multiplier == 7 and first:
                    deviation = max(abs(first[name]["axial_N"][m] - case["axial_N"][m]) for m in MEMBERS)
                    disp_gap = max_displacement_difference(first[name]["displacement_m"],
                                                           case["displacement_m"], factor=7)
                    pair = {"c": c, "d": d, "case": name, "max_force_change_N": deviation,
                            "max_displacement_scaling_error_m": disp_gap}
                    pairs.append(pair)
                    if deviation > 1e-6 or disp_gap > 1e-10:
                        failures.append(pair)
            if multiplier == 1:
                first = cases

    return {"solver_revision": SOLVER_PIN, "protocol_revision": PROTOCOL_PIN,
            "reference": "Joint equilibrium after removal of BD, complementary-energy minimum, virtual-unit-load deflections",
            "mpmath_version": mp.__version__, "decimal_digits": mp.mp.dps,
            "cases": rows, "scale_pairs": pairs, "failures": failures,
            "passed": len(rows) == 24 and len(pairs) == 12 and not failures}


if __name__ == "__main__":
    result = run(Path(sys.argv[1]).resolve())
    print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))
    raise SystemExit(0 if result["passed"] else 1)
