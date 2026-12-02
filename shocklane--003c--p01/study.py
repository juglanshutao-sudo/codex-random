"""Run the registered deterministic traffic-shock study and write CSV results."""

import argparse
import csv
from dataclasses import dataclass
from math import fsum
from pathlib import Path

from solver import SCHEMES, exact_shock, l1_error, step


CASES = {
    "standing": (0.25, 0.75),
    "rightgoing": (0.15, 0.65),
    "leftgoing": (0.35, 0.85),
    "flat": (0.375, 0.375),
}
GRIDS = (100, 200, 400)
FINAL_TIME = 0.2
SCHEDULES = ("unsplit", "near", "half", "passive")
PHASE = {"near": 0.001, "half": 0.5, "passive": 0.001}


@dataclass
class Run:
    end: list
    observations: list
    steps: int
    mass_residual: float
    boundary_gain: float
    minimum: float
    maximum: float


def simulate(n, left, right, scheme, schedule):
    if schedule not in SCHEDULES:
        raise ValueError(f"unknown schedule {schedule}")
    dx = 2 / n
    count = round(FINAL_TIME / (0.5 * dx))
    if count < 1 or abs(count * 0.5 * dx - FINAL_TIME) > 1e-14:
        raise ValueError("grid must divide the observation horizon at macro CFL 0.5")
    dt = FINAL_TIME / count
    phase = PHASE.get(schedule)
    fractions = (phase, 1 - phase) if schedule in ("near", "half") else (1.0,)
    density = exact_shock(n, left, right, 0)
    initial_mass = dx * fsum(density)
    boundary_changes = []
    observations = []
    minimum, maximum = min(density), max(density)
    probe = n // 2 - 1  # cell just upstream of the initial jump on the registered even grids

    for k in range(count):
        before = density
        for j, fraction in enumerate(fractions):
            sub_dt = fraction * dt
            density, fin, fout = step(density, left, right, sub_dt / dx, scheme)
            boundary_changes.append(sub_dt * (fin - fout))
            minimum, maximum = min(minimum, min(density)), max(maximum, max(density))
            if j == 0 and schedule in ("near", "half"):
                observations.append(((k + phase) * dt, density[probe]))
        if schedule == "passive":
            # Linear in time at the diagnostic probe. No interpolated values feed back.
            value = (1 - phase) * before[probe] + phase * density[probe]
            observations.append(((k + phase) * dt, value))

    gain = fsum(boundary_changes)
    residual = dx * fsum(density) - initial_mass - gain
    return Run(density, observations, len(boundary_changes), residual, gain, minimum, maximum)


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def first_step_study():
    rows = []
    for n in GRIDS:
        dx = 2 / n
        initial = exact_shock(n, *CASES["standing"], 0.0)
        for epsilon in (0.5, 0.1, 0.01, 0.001):
            courant = epsilon / 2
            for scheme in SCHEMES:
                density, _, _ = step(initial, *CASES["standing"], courant, scheme)
                actual = l1_error(density, initial, dx) / (dx * 0.5)
                expected = {"godunov": 0.0, "classical_lf": 1.0, "fixed_rusanov": courant}[scheme]
                rows.append(dict(n=n, epsilon=epsilon, scheme=scheme, courant=courant,
                                 normalized_l1=actual, predicted=expected,
                                 residual=abs(actual - expected)))
    return rows


def study(out):
    out.mkdir(parents=True, exist_ok=True)
    first = first_step_study()
    endpoints, profiles, samples, ratios = [], [], [], []
    for case, (left, right) in CASES.items():
        for n in GRIDS:
            dx = 2 / n
            reference = exact_shock(n, left, right, FINAL_TIME)
            for scheme in SCHEMES:
                runs = {schedule: simulate(n, left, right, scheme, schedule) for schedule in SCHEDULES}
                errors = {}
                for schedule, run in runs.items():
                    error = l1_error(run.end, reference, dx)
                    errors[schedule] = error
                    maximum_error = max(abs(u - r) for u, r in zip(run.end, reference))
                    change = max(abs(u - b) for u, b in zip(run.end, runs["unsplit"].end))
                    endpoints.append(dict(case=case, n=n, scheme=scheme, schedule=schedule,
                                          steps=run.steps, events=len(run.observations),
                                          l1=error, linf=maximum_error, boundary_gain=run.boundary_gain,
                                          mass_residual=run.mass_residual, min_all_steps=run.minimum,
                                          max_all_steps=run.maximum, max_difference_from_unsplit=change))
                    if case == "standing" and n == 200 and scheme == "classical_lf":
                        for time, value in run.observations:
                            samples.append(dict(schedule=schedule, time=time, density=value))
                if case == "standing" and scheme == "classical_lf":
                    ratios.append(dict(n=n, base_l1=errors["unsplit"], near_l1=errors["near"],
                                       half_l1=errors["half"], near_ratio=errors["near"]/errors["unsplit"],
                                       half_ratio=errors["half"]/errors["unsplit"]))
                    if n == 200:
                        for i, exact in enumerate(reference):
                            record = dict(cell=i, xcenter=-1+(i+0.5)*dx, exact=exact)
                            record.update({s: run.end[i] for s, run in runs.items()})
                            profiles.append(record)
    for name, rows in [("first-step", first), ("endpoints", endpoints), ("ratios", ratios),
                       ("stationary-profile", profiles), ("observations", samples)]:
        write_csv(out / f"{name}.csv", rows)
    h1 = max(row["residual"] for row in first)
    h2 = min(row["near_ratio"] for row in ratios)
    mass = max(abs(row["mass_residual"]) for row in endpoints)
    passive = max(row["max_difference_from_unsplit"] for row in endpoints if row["schedule"] == "passive")
    bounded = all(CASES[row["case"]][0] - 1e-12 <= row["min_all_steps"] <= row["max_all_steps"]
                  <= CASES[row["case"]][1] + 1e-12 for row in endpoints)
    print(f"{len(first)} single-step observations, {len(endpoints)} endpoint experiments")
    print(f"H1 maximum identity residual {h1:.5g} (threshold 1e-10)")
    print(f"H2 smallest classical LF near/unsplit error ratio {h2:.6f} (threshold 1.25)")
    print(f"Worst mass residual {mass:.5g}; passive terminal difference {passive:g}; bounded {bounded}")
    if mass > 1e-12 or passive > 1e-12 or not bounded:
        raise RuntimeError("numerical invariant failed; inspect endpoint rows")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path, help="directory for five reproducible CSVs")
    study(parser.parse_args().out)
