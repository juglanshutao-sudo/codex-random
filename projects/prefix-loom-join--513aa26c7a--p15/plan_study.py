"""Reproduce the V3 study, including the independent SQL and materialized baselines."""
import itertools
import json
from pathlib import Path

from baseline import binary
from engine import validate, variables
from planner import plan
from verify import oracle


ROOT = Path(__file__).resolve().parent


def main():
    tables = validate(json.loads((ROOT / "examples/greedy-trap.json").read_text()))
    by_name = {t.name: t for t in tables}
    chosen = plan(tables)
    observed = []
    for order in itertools.permutations(by_name):
        _, _, stages = binary(tables, order)
        actual = [s["rows"] for s in stages]
        sql = []
        for size in range(1, len(order) + 1):
            group = [by_name[name] for name in order[:size]]
            sql.append(len(oracle(group, variables(group))))
        assert actual == sql
        observed.append({"order": order, "stages_sqlite": sql,
                         "stages_materialized": actual, "objective": sum(sql[1:-1])})
    assert (chosen["intermediate_total"], tuple(chosen["plan"])) == min(
        (r["objective"], r["order"]) for r in observed)
    # This analytical scale case can use the frequency path for every proper subset.
    n = 5000
    large = validate({"relations": [
        {"name": "R", "columns": ["a", "b"], "rows": [[i, 0] for i in range(n)]},
        {"name": "S", "columns": ["b", "c"], "rows": [[0, i] for i in range(n)]},
        {"name": "T", "columns": ["a", "c"], "rows": [[i, i] for i in range(n)]},
    ]})
    model = plan(large)
    assert [s["rows"] for s in model["subsets"]] == [n*n, n, n]
    print(json.dumps({"greedy_trap": observed, "skew_n": n, "skew_plan": model}, indent=2))


if __name__ == "__main__":
    main()
