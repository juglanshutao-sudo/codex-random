"""Reproducible comparison of a direct exhaustive oracle, DP and greedy witness."""
from collections import Counter
from dataclasses import astuple
from fractions import Fraction
import json
from pathlib import Path
import random
from foundry import Policy, compose
from oracle import reference

ROOT = Path(__file__).resolve().parent


def check_witness(source, policy, result):
    if result["status"] != "ok":
        return
    pos, cost = 0, 0
    for line in result["lines"]:
        lo, hi = line["span"]
        assert lo == pos and line["source"] == source[lo:hi]
        assert sum(line["charges"].values()) == line["line_cost"]
        assert line["natural_quarters"] + line["adjustment_quarters"] + line["right_margin_quarters"] == policy.width * 4
        gaps = line["glue_offsets"]
        if gaps:
            assert all(lo <= x < hi and source[x] == " " for x in gaps)
            assert len(gaps) * (Fraction(line["each_glue_quarters"]) - 4) == line["adjustment_quarters"]
        assert len(line["preview"]) * 4 == line["natural_quarters"]
        pos, cost = hi, cost + line["line_cost"]
    assert pos == len(source) and cost == result["total_cost"]


def compare(source, policy):
    report = compose(source, policy)
    optimum, ties = reference(source, policy.width, astuple(policy)[1:])
    for algorithm in ("optimal", "greedy"):
        check_witness(source, policy, report[algorithm])
    found, greedy = (report[key].get("total_cost") for key in ("optimal", "greedy"))
    assert found == optimum, (source, policy, optimum, found)
    assert greedy is None or optimum is not None and greedy >= optimum
    return {"optimum": optimum, "greedy": greedy, "ties": ties}


def run():
    fixtures = json.loads((ROOT / "examples/corpus.json").read_text())
    rows = []
    for case in fixtures:
        rows.append({**case, **compare(case["text"], Policy(case["width"]))})
    randomizer = random.Random(891216)
    counter = Counter()
    for _ in range(640):
        n = randomizer.randint(2, 8)
        parts = ["X" * randomizer.randint(1, 5) for _ in range(n)]
        source = parts[0]
        for part in parts[1:]:
            source += randomizer.choice([" ", " ", "  ", "\u00ad", "\u00a0", "\r\n"]) + part
        policy = Policy(randomizer.randint(3, 15), randomizer.choice([0, 45]),
                        randomizer.choice([0, 160]), randomizer.choice([0, 70]))
        result = compare(source, policy)
        counter["generated"] += 1
        counter["infeasible"] += result["optimum"] is None
        counter["tied_minimum"] += result["ties"] > 1
        counter["greedy_costlier"] += result["greedy"] is not None and result["optimum"] < result["greedy"]
    return {"seed": 891216, "generated": dict(counter), "cases": rows}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
