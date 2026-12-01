"""Reproducible two-node Timoshenko cantilever experiment."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
RULES = ("full", "midpoint")


def strain_rows(length, xi):
    """Curvature and engineering shear rows at xi in [-1,1]."""
    curvature = np.array([0, -1 / length, 0, 1 / length])
    shear = np.array([-1 / length, -(1 - xi) / 2, 1 / length, -(1 + xi) / 2])
    return curvature, shear


def quadrature(rule):
    if rule == "midpoint":
        return ((0., 2.),)
    if rule == "full":
        return ((-1 / math.sqrt(3), 1.), (1 / math.sqrt(3), 1.))
    raise ValueError("shear rule must be full or midpoint")


def local_matrices(length, bending, shear, rule):
    curvature, _ = strain_rows(length, 0)
    kb = length * bending * np.outer(curvature, curvature)
    ks = np.zeros((4, 4))
    for xi, weight in quadrature(rule):
        _, row = strain_rows(length, xi)
        ks += length / 2 * weight * shear * np.outer(row, row)
    return kb, ks


def solve_case(config, slenderness, n, rule):
    length, width, young, nu, kappa, force = (config[key] for key in (
        "length", "width", "young_modulus", "poisson_ratio", "shear_coefficient", "tip_force"))
    if not all(math.isfinite(value) and value > 0 for value in (length, width, young, kappa, slenderness)):
        raise ValueError("dimensions, modulus, correction and aspect ratio must be finite and positive")
    if not math.isfinite(force) or force == 0 or not -1 < nu < 0.5:
        raise ValueError("require finite nonzero tip force and -1 < Poisson ratio < 0.5")
    if type(n) is not int or n < 1:
        raise ValueError("element count must be a positive integer")
    thickness = length / slenderness
    bending = young * width * thickness**3 / 12
    shear = kappa * young * width * thickness / (2 * (1 + nu))
    h = length / n
    kb, ks = local_matrices(h, bending, shear, rule)
    dofs = 2 * (n + 1)
    stiffness = np.zeros((dofs, dofs))
    for start in range(0, 2 * n, 2):
        stiffness[start:start+4, start:start+4] += kb + ks
    load = np.zeros(dofs)
    load[-2] = force
    u = np.zeros(dofs)
    u[2:] = np.linalg.solve(stiffness[2:, 2:], load[2:])
    residual = stiffness @ u - load

    energy_b = energy_s = 0.
    for start in range(0, 2 * n, 2):
        local = u[start:start+4]
        curvature, _ = strain_rows(h, 0)
        energy_b += bending * h / 2 * (curvature @ local)**2
        for xi, weight in quadrature(rule):
            _, row = strain_rows(h, xi)
            energy_s += shear * h * weight / 4 * (row @ local)**2

    cb = length**3 / (3 * bending)
    exact = cb + length / shear
    beta = shear * h*h / (12 * bending)
    prediction = 1 / (1 + beta) if rule == "full" else 1 - cb / (4 * n*n * exact)
    compliance = u[-2] / force
    measured = compliance / exact
    return dict(slenderness=slenderness, elements=n, rule=rule, element_aspect=h/thickness,
                beta=beta, tip=u[-2], compliance=compliance, stiffness=1/compliance,
                continuum_compliance=exact, eb_compliance=cb, ratio=measured,
                prediction=prediction, law_error=abs(prediction-measured),
                root_force=residual[0], root_moment=residual[1],
                max_scaled_free_residual=max(abs(residual[2::2]).max()/abs(force),
                                             abs(residual[3::2]).max()/abs(force*length)),
                bending_energy=energy_b, shear_energy=energy_s,
                relative_work_error=abs(2*(energy_b+energy_s)/(force*u[-2])-1))


def sweep(config):
    return [solve_case(config, s, n, rule) for s in config["slenderness"]
            for n in config["elements"] for rule in RULES]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "inputs/sweep.json")
    parser.add_argument("--case", nargs=2, metavar=("L_over_t", "N"))
    parser.add_argument("--output", type=Path, help="save sweep data as CSV")
    args = parser.parse_args()
    try:
        config = json.loads(args.input.read_text())
        if args.case:
            rows = [solve_case(config, float(args.case[0]), int(args.case[1]), r) for r in RULES]
        else:
            rows = sweep(config)
        if args.output:
            with args.output.open("w", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
        else:
            print(json.dumps(rows, indent=2, default=float))
    except (ValueError, KeyError, OSError, np.linalg.LinAlgError) as exc:
        parser.exit(2, f"beam: {exc}\n")


if __name__ == "__main__":
    main()
