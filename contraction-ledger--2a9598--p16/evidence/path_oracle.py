"""独立查核。遍历活跃表中的所有配对顺序，在逐项数值计算发生处计数；只通过 CLI 调用作品。"""
from itertools import combinations, product
import json
from math import prod
from pathlib import Path
import random
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def indices(axes, dims):
    return product(*(range(dims[a]) for a in axes))


def all_outcomes(problem):
    left, output = problem["expression"].split("->")
    dims, initial = {}, []
    for axes, tensor in zip(left.split(","), problem["operands"]):
        dims.update(zip(axes, tensor["shape"]))
        cells = dict(zip(indices(axes, dims), tensor["values"]))
        initial.append((axes, cells))
    outcomes = []

    def visit(active, ops, peak):
        pairs = combinations(range(len(active)), 2) if len(active) > 1 else [(0,)]
        for selected in pairs:
            factors = [active[i] for i in selected]
            rest = [x for i, x in enumerate(active) if i not in selected]
            union = sorted(set("".join(a for a, _ in factors)))
            wanted = set(output + "".join(a for a, _ in rest))
            keep = [a for a in union if a in wanted] if rest else list(output)
            # None distinguishes an only term from a previously accumulated zero.
            sums = dict.fromkeys(indices(keep, dims))
            count = ops
            for key in indices(union, dims):
                coords = dict(zip(union, key))
                vals = [cells[tuple(coords[a] for a in axes)] for axes, cells in factors]
                term = vals[0]
                if len(vals) == 2:
                    term *= vals[1]
                    count += 1
                bucket = tuple(coords[a] for a in keep)
                if sums[bucket] is None:
                    sums[bucket] = term
                else:
                    sums[bucket] += term
                    count += 1
            for k in sums:
                if sums[k] is None:
                    sums[k] = 0
            if rest:
                visit(rest + [("".join(keep), sums)], count, max(peak, len(sums)))
            else:
                outcomes.append((count, peak, list(sums.values())))

    visit(initial, 0, 0)
    return outcomes


def actual(p, cap):
    args = [sys.executable, "-B", str(ROOT / "cli.py"), "optimize", "-", "--json"]
    if cap is not None:
        args.extend(["--max-intermediate", str(cap)])
    return subprocess.run(args, input=json.dumps(p), capture_output=True, text=True)


def check(p, budgets):
    results = all_outcomes(p)
    assert all(row[2] == results[0][2] for row in results)
    for cap in budgets:
        allowed = [r for r in results if cap is None or r[1] <= cap]
        run = actual(p, cap)
        if not allowed:
            assert run.returncode == 2 and "没有可执行" in run.stderr, (p, cap, run)
            continue
        assert run.returncode == 0, run.stderr
        cert = json.loads(run.stdout)
        s = cert["optimizer"]
        assert (s["operations"], s["peak_intermediate"]) == min(r[:2] for r in allowed), (p, cap, s, allowed)
        assert cert["result"]["values"] == results[0][2], (p, cap)
    return results


if __name__ == "__main__":
    p = json.loads((ROOT / "examples/budget.json").read_text())
    outcomes = check(p, [None, 15, 16, 19, 20])
    print("4×2 · 2×4 · 4×10, first pair (0,1), (0,2), (1,2):", [r[:2] for r in outcomes])
    rng = random.Random(328260)
    schedules, trials = 0, 0
    for case in range(48):
        labels = ["".join(rng.choices("abc", k=rng.randrange(4))) for _ in range(1 + case % 5)]
        used = sorted(set("".join(labels)))
        dims = {a: rng.randrange(4) for a in used}
        output = "".join(rng.sample(used, rng.randrange(len(used) + 1)))
        operands = []
        for term in labels:
            shape = [dims[a] for a in term]
            operands.append({"shape": shape, "values": [rng.randint(-2, 3) for _ in range(prod(shape))]})
        p = {"expression": ",".join(labels) + "->" + output, "operands": operands}
        caps = [None, rng.randrange(5)]
        schedules += len(check(p, caps))
        trials += len(caps)
    print(f"seed 328260 / 48 expressions / {schedules} complete schedules / {trials} budget checks: PASS")
