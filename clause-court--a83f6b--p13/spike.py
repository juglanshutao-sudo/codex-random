"""V0: exercise every subset of the 9 non-tautological clauses over 2 variables."""
from itertools import product
import json
from solver import solve


def satisfied(clause, assignment):
    return any(assignment[abs(literal) - 1] == (literal > 0) for literal in clause)


def census():
    clauses = [tuple(i * sign for i, sign in enumerate(signs, 1) if sign)
               for signs in product((-1, 0, 1), repeat=2)]
    assignments = list(product((False, True), repeat=2))
    counts = {"formulas": 0, "SAT": 0, "UNSAT": 0, "deletion_witnesses": 0}
    for mask in range(1 << len(clauses)):
        formula = [clause for i, clause in enumerate(clauses) if mask & (1 << i)]
        models = [row for row in assignments if all(satisfied(c, row) for c in formula)]
        result = solve(2, formula)
        assert result["status"] == ("SAT" if models else "UNSAT"), mask
        counts["formulas"] += 1
        counts[result["status"]] += 1
        if models:
            assert tuple(result["model"]) in models, mask
        else:
            core = result["core"]
            assert all(any(not satisfied(formula[i - 1], row) for i in core)
                       for row in assignments), mask
            assert [w["removed"] for w in result["witnesses"]] == core, mask
            for w in result["witnesses"]:
                assert [i for i in core if not satisfied(formula[i - 1], w["model"])] == [w["removed"]], mask
                counts["deletion_witnesses"] += 1
    return counts


if __name__ == "__main__":
    print(json.dumps(census(), indent=2))
