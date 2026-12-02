"""Explore detuning on both sides of resonance and budgets on identical fields."""
import argparse
from dataclasses import asdict
from pathlib import Path

from phase_walk import Condition, JITTERS, PHASES, SEEDS, design_risk, write_table

STEPS = 128
BUDGET = 32


def sweep():
    for phase in PHASES:
        for jitter in JITTERS:
            for seed in SEEDS if jitter else (SEEDS[0],):
                for tick in range(-2 * STEPS, 2 * STEPS + 1):
                    field = Condition(BUDGET, tick / STEPS, phase, jitter, seed)
                    risk, _ = design_risk(field.population(), BUDGET)
                    yield asdict(field) | asdict(risk) | {
                        "sys_over_str": risk.systematic / risk.stratified,
                    }


def first_reversals(rows):
    by_field = {}
    for row in rows:
        key = (row["phase"], row["jitter"], row["field_seed"])
        by_field.setdefault(key, {})[row["detuning"]] = row["sys_over_str"]
    for (phase, jitter, seed), ratios in by_field.items():
        for direction in (-1, 1):
            crossing = {"inner_d": None, "inner_ratio": None,
                        "outer_d": None, "outer_ratio": None}
            for tick in range(1, 2 * STEPS + 1):
                inner, outer = direction * (tick - 1) / STEPS, direction * tick / STEPS
                if ratios[inner] > 1 >= ratios[outer]:
                    crossing.update(inner_d=inner, outer_d=outer,
                                    inner_ratio=ratios[inner], outer_ratio=ratios[outer])
                    break
            yield {"phase": phase, "jitter": jitter, "field_seed": seed,
                   "direction": direction, **crossing}


def fixed_fields():
    for jitter in JITTERS:
        for seed in SEEDS if jitter else (SEEDS[0],):
            condition = Condition(BUDGET, 0.25, 0, jitter, seed)
            field = condition.population()
            for budget in (16, 32, 64):
                risk, _ = design_risk(field, budget)
                yield {"field_cycles": 32.25, "phase": 0, "jitter": jitter, "field_seed": seed,
                       "sample_budget": budget, **asdict(risk)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    target = parser.parse_args().out
    target.mkdir(parents=True, exist_ok=True)
    rows = list(sweep())
    crossings = list(first_reversals(rows))
    for filename, table in (("detuning.csv", rows), ("crossings.csv", crossings),
                            ("fixed_fields.csv", fixed_fields())):
        with (target / filename).open("w", newline="") as f:
            write_table(f, table)
    found = [row for row in crossings if row["outer_d"] is not None]
    print(f"{len(rows)} risks, {len(found)}/{len(crossings)} directions contain a reversal.")
    if found:
        print(f"Absolute outer-grid detunings range from "
              f"{min(abs(row['outer_d']) for row in found):.6f} to "
              f"{max(abs(row['outer_d']) for row in found):.6f} cycles.")


if __name__ == "__main__":
    main()
