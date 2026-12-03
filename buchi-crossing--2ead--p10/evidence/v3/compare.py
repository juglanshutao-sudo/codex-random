"""Reproduce V1/V3 and phase-product comparisons, using the frozen V1 source."""
import importlib.util
from itertools import product
import json
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import crossing
from test_witness import oracle, verify_in_test

spec = importlib.util.spec_from_file_location("frozen_v1", ROOT / "evidence/v1/crossing.py")
v1 = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = v1
spec.loader.exec_module(v1)


def cases():
    alphabet = ["a", "b"]
    variants = [dict(states=["s"], initial=["s"] if start else [], accepting=["s"] if mark else [],
                     transitions=[["s", x, "s"] for flag, x in zip((a, b), alphabet) if flag])
                for start, mark, a, b in product((False, True), repeat=4)]
    for left, right in product(variants, repeat=2):
        yield dict(alphabet=alphabet, left=left, right=right)
    rng = random.Random(20261202)
    def machine():
        states = [str(i) for i in range(rng.randint(1, 3))]
        return dict(states=states, initial=[s for s in states if rng.random() < .65],
                    accepting=[s for s in states if rng.random() < .5],
                    transitions=[[s, x, t] for s, x, t in product(states, alphabet, states)
                                 if rng.random() < .34])
    for _ in range(500):
        yield dict(alphabet=alphabet, left=machine(), right=machine())


def main():
    totals = dict(models=0, positive=0, verified_empty=0, shortened_prefixes=0, removed_steps=0)
    for raw in cases():
        truth = oracle(raw)
        old = v1.solve(v1.parse(raw))
        problem = crossing.parse(raw)
        current = crossing.solve(problem)
        assert old["verdict"] == current["verdict"] == ("nonempty" if truth else "empty")
        totals["models"] += 1
        if truth:
            totals["positive"] += 1
            assert verify_in_test(raw, current["witness"])
            assert verify_in_test(raw, old["witness"])
            shorter = len(old["witness"]["prefix"]["symbols"]) - len(current["witness"]["prefix"]["symbols"])
            assert shorter >= 0
            totals["shortened_prefixes"] += shorter > 0
            totals["removed_steps"] += shorter
        else:
            crossing.verify_empty(problem, current)
            totals["verified_empty"] += 1
    print(json.dumps(totals, indent=2))


if __name__ == "__main__":
    main()
