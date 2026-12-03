"""Reproduce the locked panel, reference answers and strongest counterexample."""
import argparse
import csv
import json
from fractions import Fraction
from pathlib import Path
from random import Random
from statistics import median

from passage import Barrier, River, exhaustive, greedy, optimize, path_scorer


def generate(seed, shape, cost_mode):
    attributes, prices, parents = Random(seed), Random(seed + 1000), Random(seed + 2000)
    weights = tuple(attributes.randint(1, 12) for _ in range(8))
    passage = [Fraction(attributes.randrange(4), 4) for _ in range(7)]
    names = tuple(f"R{i}" for i in range(8))
    edges = []
    for i in range(1, 8):
        if shape == "chain":
            parent = i - 1
        elif shape == "binary":
            parent = (i - 1) // 2
        else:
            parent = parents.randrange(i)
        cost = 1 if cost_mode == "unit" else prices.randint(1, 5)
        edges.append(Barrier(f"B{i}", parent, i, passage[i - 1], cost))
    return River(names, weights, tuple(edges))


def serialize(river, budget):
    return {
        "reaches": dict(zip(river.names, river.weights)),
        "barriers": [{"id": e.name, "a": river.names[e.a], "b": river.names[e.b],
                      "passage": float(e.passage), "cost": e.cost} for e in river.edges],
        "budget": budget,
    }


def fixed(number):
    return f"{float(number):.9f}"


def experiment(output):
    output.mkdir(parents=True, exist_ok=True)
    records, gaps = [], []
    worst, witness = None, None
    for shape in ("chain", "binary", "recursive"):
        for seed in range(12):
            for cost_mode in ("unit", "varied"):
                river = generate(seed, shape, cost_mode)
                score = path_scorer(river)
                base = score(0)
                full_budget = sum(e.cost for e in river.edges)
                if optimize(river, 0).total != base:
                    raise RuntimeError("zero budget invariant failed")
                if river.index(optimize(river, full_budget).total) != 100:
                    raise RuntimeError("all-open invariant failed")
                for divisor in (4, 2):
                    budget = full_budget // divisor
                    solution = optimize(river, budget)
                    oracle, _ = exhaustive(river, budget, score)
                    heuristic, _ = greedy(river, budget, score)
                    if not (river.cost(solution.mask) == solution.cost <= budget and
                            river.cost(heuristic) <= budget and solution.total == oracle and
                            score(solution.mask) == oracle):
                        raise RuntimeError(f"invalid solution: {shape}, {seed}, {cost_mode}, {divisor}")
                    got = score(heuristic)
                    gap = Fraction(oracle - got, oracle - base) if oracle > base else None
                    row = dict(shape=shape, seed=seed, cost_mode=cost_mode,
                               budget_fraction=f"1/{divisor}", budget=budget,
                               baseline_dci=fixed(river.index(base)), greedy_dci=fixed(river.index(got)),
                               exact_dci=fixed(river.index(solution.total)), oracle_dci=fixed(river.index(oracle)),
                               greedy_spend=river.cost(heuristic), exact_spend=solution.cost,
                               greedy_ids=" ".join(river.ids(heuristic)),
                               exact_ids=" ".join(river.ids(solution.mask)),
                               loss_fraction="" if gap is None else fixed(gap))
                    records.append(row)
                    if gap is not None:
                        gaps.append(gap)
                        if worst is None or gap > worst:
                            worst = gap
                            witness = (serialize(river, budget), row)
    with (output / "panel.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)
    for name, obj in (("witness.json", witness[0]), ("summary.json", {
        "cases": len(records), "positive_optimal_gain": len(gaps),
        "oracle_exact_matches": len(records), "zero_and_full_budget_controls_each": 72,
        "greedy_optimal": sum(g == 0 for g in gaps),
        "loss_at_least_10pct": sum(g >= Fraction(1, 10) for g in gaps),
        "median_loss": float(median(gaps)), "worst_loss": float(worst), "witness": witness[1],
    })):
        (output / name).write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")
    print((output / "summary.json").read_text(), end="")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    experiment(parser.parse_args().out)
