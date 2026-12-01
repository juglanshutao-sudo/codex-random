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


def section(config, slenderness):
    length, width, young, nu, kappa, force = (config[key] for key in (
        "length", "width", "young_modulus", "poisson_ratio", "shear_coefficient", "tip_force"))
    if not all(math.isfinite(value) and value > 0 for value in (length, width, young, kappa, slenderness)):
        raise ValueError("dimensions, modulus, correction and aspect ratio must be finite and positive")
    if not math.isfinite(force) or force == 0 or not -1 < nu < 0.5:
        raise ValueError("require finite nonzero tip force and -1 < Poisson ratio < 0.5")
    thickness = length / slenderness
    bending = young * width * thickness**3 / 12
    shear = kappa * young * width * thickness / (2 * (1 + nu))
    if not all(math.isfinite(v) and v > 0 for v in (thickness, bending, shear)):
        raise ValueError("section rigidity is outside the representable numerical range")
    return length, thickness, bending, shear, force

def assemble_tip(widths, bending, shear, force, rule):
    """Solve a straight cantilever with arbitrary positive element lengths."""
    n = len(widths)
    if not n or not all(math.isfinite(h) and h > 0 for h in widths):
        raise ValueError("mesh must contain finite positive element lengths")
    length = math.fsum(widths)
    dofs = 2 * (n + 1)
    stiffness = np.zeros((dofs, dofs))
    for i, h in enumerate(widths):
        kb, ks = local_matrices(h, bending, shear, rule)
        start = 2*i
        stiffness[start:start+4, start:start+4] += kb + ks
    load = np.zeros(dofs)
    load[-2] = force
    u = np.zeros(dofs)
    try:
        u[2:] = np.linalg.solve(stiffness[2:, 2:], load[2:])
    except np.linalg.LinAlgError as exc:
        raise ValueError("numerically unreliable solve: singular stiffness matrix") from exc
    residual = stiffness @ u - load

    energy_b = energy_s = 0.
    for i, h in enumerate(widths):
        local = u[2*i:2*i+4]
        curvature, _ = strain_rows(h, 0)
        energy_b += bending * h / 2 * (curvature @ local)**2
        for xi, weight in quadrature(rule):
            _, row = strain_rows(h, xi)
            energy_s += shear * h * weight / 4 * (row @ local)**2
    tip = u[-2]
    work = force*tip
    if not math.isfinite(work) or work <= 0:
        raise ValueError("numerically unreliable solve: nonpositive or nonfinite external work")
    work_error = abs(2*(energy_b+energy_s)/work-1)
    free_error = max(abs(residual[2::2]).max()/abs(force),
                     abs(residual[3::2]).max()/abs(force*length))
    reaction_error = max(abs(residual[0]/force+1), abs(residual[1]/(force*length)+1))
    # Compare independent statics/virtual-work compliance in addition to local equilibrium.
    expected = flexibility_sum(widths, bending, shear, rule)
    oracle_error = abs(tip/force/expected-1)
    diagnostics = dict(work=work_error, equilibrium=free_error,
                       reaction=reaction_error, flexibility=oracle_error)
    for name, error in diagnostics.items():
        if not math.isfinite(error) or error > 1e-7:
            raise ValueError(f"numerically unreliable solve: {name} relative discrepancy "
                             f"{error:.3g} exceeds 1e-7; change the mesh or parameter scale")
    return tip, residual, energy_b, energy_s, free_error, work_error


def flexibility_sum(widths, bending, shear, rule):
    """Independent tip unit-load calculation, integrating from free end to clamp."""
    lever_at_tip_side = 0
    total = 0
    for h in reversed(widths):
        lever = lever_at_tip_side + h/2
        rigidity = bending if rule == "midpoint" else bending + shear*h*h/12
        total += h/shear + h*lever**2/rigidity
        lever_at_tip_side += h
    return total


def solve_case(config, slenderness, n, rule):
    if type(n) is not int or n < 1:
        raise ValueError("element count must be a positive integer")
    length, thickness, bending, shear, force = section(config, slenderness)
    h = length / n
    tip, residual, energy_b, energy_s, free_error, work_error = assemble_tip(
        [h]*n, bending, shear, force, rule)
    cb = length**3 / (3 * bending)
    exact = cb + length / shear
    beta = shear * h*h / (12 * bending)
    prediction = 1 / (1 + beta) if rule == "full" else 1 - cb / (4 * n*n * exact)
    compliance = tip / force
    measured = compliance / exact
    return dict(slenderness=slenderness, elements=n, rule=rule, element_aspect=h/thickness,
                beta=beta, tip=tip, compliance=compliance, stiffness=1/compliance,
                continuum_compliance=exact, eb_compliance=cb, ratio=measured,
                prediction=prediction, law_error=abs(prediction-measured),
                root_force=residual[0], root_moment=residual[1],
                max_scaled_free_residual=free_error,
                bending_energy=energy_b, shear_energy=energy_s,
                relative_work_error=work_error)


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
    except (ValueError, KeyError, OSError, ArithmeticError, np.linalg.LinAlgError) as exc:
        parser.exit(2, f"beam: {exc}\n")


if __name__ == "__main__":
    main()
