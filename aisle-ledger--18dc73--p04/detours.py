"""Reconcile paired cross-aisle effects and the cost of building distance closures."""
import json
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
METHODS = ("nearest", "two-opt", "exact")


def analyze(path):
    records = [json.loads(line) for line in path.read_text().splitlines()]
    pairs = {(r["layout"], r["n"], r["seed"]): r for r in records}
    changed = []
    counts = {m: {"shorter": 0, "same": 0, "longer": 0} for m in METHODS}
    for (layout, n, seed), before in pairs.items():
        if layout != "ends":
            continue
        after = pairs["middle", n, seed]
        assert before["picks"] == after["picks"]
        distances = {}
        for method in METHODS:
            first, second = (r["routes"][method]["steps"] for r in (before, after))
            counts[method]["shorter" if second < first else "longer" if second > first else "same"] += 1
            distances[method] = [first, second]
        if distances["nearest"][1] > distances["nearest"][0]:
            changed.append({"picks": n, "seed": seed, "steps_before_after": distances})
    ratios = []
    for n in sorted({r["n"] for r in records}):
        batch = [r for r in records if r["n"] == n]
        def cost(method, include_build):
            return median(r["routes"][method]["median_cpu_ns"] + (r["build_cpu_ns"] if include_build else 0)
                          for r in batch)
        ratios.append({"picks": n, "solver_only": cost("exact", False)/cost("two-opt", False),
                       "including_build": cost("exact", True)/cost("two-opt", True)})
    return {"pairs": len(records)//2, "path_length_change": counts, "greedy_counterexamples": changed,
            "cpu_ratio_exact_over_two_opt": ratios}


if __name__ == "__main__":
    print(json.dumps(analyze(HERE / "evidence/experiment/raw.jsonl"), indent=2))
