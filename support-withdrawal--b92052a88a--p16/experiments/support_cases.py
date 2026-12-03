"""Check root supports and counterfactual cuts with an exhaustive root-subset oracle."""
import itertools
import json
import random
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
from engine import Engine
from support import RootSearch


def closure(model, roots):
    true = set(roots)
    while True:
        added = {rule["then"] for rule in model["rules"]
                 if rule["id"] not in model.get("disabled", ()) and set(rule["if"]) <= true}
        if added <= true:
            return true
        true.update(added)


def exhaustive(model, query):
    roots = set(model["roots"])
    supports, cuts = [], []
    for size in range(len(roots) + 1):
        for subset in itertools.combinations(sorted(roots), size):
            subset = set(subset)
            if query in closure(model, subset) and not any(s <= subset for s in supports):
                supports.append(subset)
            if query not in closure(model, roots - subset) and not any(c <= subset for c in cuts):
                cuts.append(subset)
    return [sorted(s) for s in supports], [sorted(c) for c in cuts]


def check(model, query):
    machine = Engine(model)
    search = RootSearch(machine, query)
    supports = search.minimal(2048, 50000)
    cuts = search.minimal(2048, 50000, withdrawals=True)
    assert supports["complete"] and cuts["complete"]
    expected = exhaustive(model, query)
    assert (supports["sets"], cuts["sets"]) == expected
    return {"supports": supports["sets"], "cuts": cuts["sets"]}


def pressure(pairs):
    roots, rules, terms = [], [], []
    for i in range(pairs):
        term = f"stage-{i}"
        terms.append(term)
        for side in ("left", "right"):
            name = f"{side}-{i}"
            roots.append(name)
            rules.append({"id": name, "if": [name], "then": term})
    rules.append({"id": "all", "if": terms, "then": "q"})
    return {"roots": roots, "rules": rules}


def main():
    if sys.argv[1:] == ["--pressure-model"]:
        print(json.dumps(pressure(8), indent=2))
        return
    shared = json.loads((BASE / "examples/shared-cuts.json").read_text())
    sample = check(shared, "badge")
    assert sample["cuts"] == [["approval", "badge"], ["badge", "permit", "waiver"]]
    shared["roots"].remove("badge")
    without_badge = check(shared, "badge")
    shared["roots"].remove("approval")
    absent = check(shared, "badge")
    assert absent == {"supports": [], "cuts": [[]]}
    nested = json.loads((BASE / "reviews/nested-support.json").read_text())
    original = check(nested, "q")
    assert original == {"supports": [["a"], ["b"]], "cuts": [["a","b"]]}
    for seed in range(50):
        randomizer = random.Random(seed)
        symbols = list("abcdefghij")
        rules = [{"id": str(i), "if": randomizer.sample(symbols, randomizer.randint(1, 3)),
                  "then": randomizer.choice(symbols)} for i in range(16)]
        model = {"roots": randomizer.sample(symbols, 6), "rules": rules,
                 "disabled": [str(randomizer.randrange(16))]}
        for target in symbols:
            check(model, target)
    search = RootSearch(Engine(pressure(8)), "q")
    capped = search.minimal(4, 5000)
    exact = search.minimal(256, 50000)
    limited = search.minimal(256, 5)
    interventions = search.minimal(8, 50000, withdrawals=True)
    assert len(capped["sets"]) == 4 and capped["stop_reason"] == "limit"
    assert limited["stop_reason"] == "budget" and all(s in exact["sets"] for s in limited["sets"])
    expected = {tuple(sorted(f"{side}-{i}" for i, side in enumerate(combination)))
                for combination in itertools.product(("left", "right"), repeat=8)}
    assert exact["complete"] and set(map(tuple, exact["sets"])) == expected
    assert interventions["complete"] and interventions["sets"] == [[f"left-{i}", f"right-{i}"] for i in range(8)]
    print(json.dumps({"nested": original, "shared_and_direct": sample,
                      "withdraw_badge": without_badge, "withdraw_badge_and_approval": absent,
                      "exhaustive_comparisons": 500, "random_seed_range": [0, 49],
                      "roots_per_random_model": 6, "root_subsets_per_query": 64,
                      "pressure_8_pairs": {"capped": capped, "budget_limited": limited,
                                           "exact_count": len(exact["sets"]),
                                           "exact_evaluations": exact["evaluations"],
                                           "minimal_withdrawals": interventions}}, indent=2))


if __name__ == "__main__":
    main()
