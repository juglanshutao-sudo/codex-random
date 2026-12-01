#!/usr/bin/env python3
"""Design-based sampling risk on a completely enumerated one-dimensional transect."""
from __future__ import annotations

import argparse
import csv
import itertools
import json
import math
import random
from dataclasses import asdict, dataclass
from pathlib import Path

N = 512
DETUNINGS = (-2, -1, -0.5, -0.25, 0, 0.25, 0.5, 1, 2)
PHASES = (0, 0.125, 0.25)
JITTERS = (0, 0.125, 0.25)
SEEDS = (11, 23, 41)


@dataclass(frozen=True)
class Condition:
    budget: int
    detuning: float
    phase: float
    jitter: float
    field_seed: int

    def population(self) -> list[float]:
        rng = random.Random(self.field_seed)
        # A whole turn in phase or N cycles of detuning is invisible on integer sites.
        phase = math.remainder(self.phase, 1.0)
        detuning = math.remainder(self.detuning, N)
        values = []
        for i in range(N):
            noise = rng.uniform(-1, 1)
            if self.jitter <= 1:
                shift = self.jitter * noise
            else:
                # Multiply the represented binary floats exactly before reducing to a
                # single turn. A large amplitude would otherwise erase the fraction.
                j_num, j_den = self.jitter.as_integer_ratio()
                u_num, u_den = noise.as_integer_ratio()
                denominator = j_den * u_den
                shift = ((j_num * u_num) % denominator) / denominator
            angle = (self.budget + detuning) * i / N + phase + shift
            values.append(math.sin(math.tau * angle))
        return values


def mean(values):
    return math.fsum(values) / len(values)


def width(size: int, budget: int) -> int:
    if budget <= 0 or size == 0 or size % budget:
        raise ValueError("budget must be a positive divisor of the population size")
    return size // budget


@dataclass(frozen=True)
class Risk:
    truth: float
    systematic: float
    stratified: float
    srs: float


def design_risk(population: list[float], budget: int) -> tuple[Risk, list[float]]:
    size = len(population)
    k = width(size, budget)
    truth = mean(population)
    starts = [mean(population[offset::k]) for offset in range(k)]
    systematic_mse = mean([(estimate - truth)**2 for estimate in starts])
    within = []
    for i in range(0, size, k):
        block = population[i:i + k]
        center = mean(block)
        within.append(mean([(y - center)**2 for y in block]))
    stratified_var = math.fsum(within) / budget**2
    if size == 1:
        srs_var = 0.0
    else:
        finite_variance = math.fsum((y - truth)**2 for y in population) / (size - 1)
        srs_var = (1 - budget / size) * finite_variance / budget
    return Risk(truth, math.sqrt(systematic_mse), math.sqrt(stratified_var),
                math.sqrt(srs_var)), starts


def sample_sites(size: int, budget: int, design: str, rng: random.Random) -> list[int]:
    k = width(size, budget)
    if design == "systematic":
        return list(range(rng.randrange(k), size, k))
    if design == "stratified":
        return [start + rng.randrange(k) for start in range(0, size, k)]
    if design == "srs":
        return sorted(rng.sample(range(size), budget))
    raise ValueError(f"unknown design: {design}")


def conditions():
    for n, d, p, j in itertools.product((16, 32, 64), DETUNINGS, PHASES, JITTERS):
        for seed in SEEDS if j else (SEEDS[0],):
            yield Condition(n, d, p, j, seed)


def write_table(file, rows):
    rows = iter(rows)
    first = next(rows)
    writer = csv.DictWriter(file, fieldnames=list(first), lineterminator="\n")
    writer.writeheader()
    writer.writerow(first)
    writer.writerows(rows)


def study(out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    risks, offsets = [], []
    verdicts = {"H1": [], "H2": []}
    for cond in conditions():
        risk, starts = design_risk(cond.population(), cond.budget)
        key = asdict(cond)
        risks.append(key | asdict(risk))
        for i, estimate in enumerate(starts):
            offsets.append(key | {"offset": i, "estimate": estimate, "error": estimate-risk.truth})
        if cond.budget == 32 and abs(cond.detuning) <= 0.25 and cond.jitter <= 0.125:
            verdicts["H1"].append((risk.systematic / risk.stratified, key))
        if cond.budget == 32 and abs(cond.detuning) == 1 and not cond.jitter:
            verdicts["H2"].append((risk.systematic / risk.stratified, key))
    for name, rows in (("risks", risks), ("systematic_starts", offsets)):
        with (out / f"{name}.csv").open("w", newline="") as f:
            write_table(f, rows)
    result = {"population_size": N, "conditions": len(risks), "start_rows": len(offsets)}
    for label, ratios in verdicts.items():
        if label == "H1":
            worst = min(ratios, key=lambda item: item[0])
            passed = sum(value >= 2 for value, _ in ratios)
        else:
            worst = max(ratios, key=lambda item: item[0])
            passed = sum(value <= 0.1 for value, _ in ratios)
        result[label] = {"cells": len(ratios), "passed": passed,
                         "supported": passed == len(ratios),
                         "worst_sys_over_str": worst[0], "worst_condition": worst[1]}
    (out / "summary.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("study", help="write all preregistered conditions and decisions")
    run.add_argument("--out", type=Path, required=True)
    replay = sub.add_parser("replay", help="show each selected site and its observation")
    replay.add_argument("--budget", type=int, default=32)
    replay.add_argument("--detuning", type=float, default=0)
    replay.add_argument("--phase", type=float, default=0)
    replay.add_argument("--jitter", type=float, default=0)
    replay.add_argument("--field-seed", type=int, default=11)
    replay.add_argument("--draw-seed", type=int, default=43)
    replay.add_argument("--design", choices=("systematic", "stratified", "srs"),
                        default="systematic")
    args = parser.parse_args()
    if args.command == "study":
        print(json.dumps(study(args.out), indent=2))
        return
    if not all(map(math.isfinite, (args.detuning, args.phase, args.jitter))) or args.jitter < 0:
        parser.error("detuning, phase and jitter must be finite; jitter must be nonnegative")
    try:
        sites = sample_sites(N, args.budget, args.design, random.Random(args.draw_seed))
    except ValueError as exc:
        parser.error(str(exc))
    condition = Condition(args.budget, args.detuning, args.phase, args.jitter, args.field_seed)
    population = condition.population()
    truth = mean(population)
    sample_mean = mean([population[i] for i in sites])
    print(json.dumps({
        "condition": asdict(condition), "design": args.design, "draw_seed": args.draw_seed,
        "truth": truth, "estimate": sample_mean, "error": sample_mean - truth,
        "sites": [{"index": i, "value": population[i]} for i in sites],
    }, indent=2))


if __name__ == "__main__":
    main()
