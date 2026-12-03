"""Re-run matched small-instance checks; CSV to stdout, summary to stderr."""
import csv
import itertools
import random
import sys
from grove import check_saved, compare, parse
from oracle import closure_by_height, oracle_layers


def random_case(seed):
    rng = random.Random(seed)
    alphabet = {"a": 0, "s": 1, "b": 2}
    states = ["p", "q"]
    def machine():
        rules = []
        for op, rank in alphabet.items():
            for children in itertools.product(states, repeat=rank):
                if rng.random() < 0.68:
                    rules.append([op, list(children), rng.choice(states)])
        return {"states": states, "final": [s for s in states if rng.randrange(2)], "rules": rules}
    return {"alphabet": alphabet, "left": machine(), "right": machine()}


def one_state(mask):
    rules = []
    if mask & 1:
        rules.append(["a", [], "q"])
    if mask & 2:
        rules.append(["b", ["q", "q"], "q"])
    return {"states": ["q"], "final": ["q"] if mask & 4 else [], "rules": rules}


def cases():
    for left, right in itertools.product(range(8), repeat=2):
        yield f"all1-{left}-{right}", {"alphabet": {"a": 0, "b": 2},
                                       "left": one_state(left), "right": one_state(right)}
    for seed in range(160):
        yield f"rand2-{seed}", random_case(seed)


def check_id(label, obj):
    alphabet, machines = parse(obj)
    result = compare(alphabet, machines)
    check_saved(alphabet, machines, result)
    closure = closure_by_height(obj)
    equivalent = all((a in obj["left"]["final"]) == (b in obj["right"]["final"]) for a, b in closure)
    assert equivalent == result["equivalent"], label
    if equivalent:
        assert len(closure) == result["settled_pairs"], label
    layers = oracle_layers(obj, 7)
    first = next((row["nodes"] for row in layers if row["different"]), None)
    size = result.get("witness", {}).get("node_count")
    assert first == (size if size is not None and size <= 7 else None), label
    return (label, sum(r["tested"] for r in layers), first, len(closure), equivalent, size)


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("case", "ground_trees_through_7", "brute_first", "closure_pairs", "equivalent", "solver_nodes"))
    totals = [0, 0, 0]
    for label, case in cases():
        row = check_id(label, case)
        writer.writerow(row)
        totals[0] += 1
        totals[1] += row[1]
        totals[2] += row[4]
    print(f"{totals[0]} matched cases, {totals[1]} tree comparisons, {totals[2]} equivalent", file=sys.stderr)
