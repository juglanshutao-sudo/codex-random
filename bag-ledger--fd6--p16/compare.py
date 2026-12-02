"""Seeded differential checks. SQLite executes one SELECT per common-subset node.
Bag intersection/difference use physically expanded lists and one-at-a-time removal.
"""
import argparse
import csv
import random
import sqlite3
import sys
from collections import Counter

from ledger import evaluate, inspect, plan, workbook


def scan(key):
    return {"op": "scan", "table": key}


def check_node(node, expanded):
    expected = Counter(expanded)
    observed = inspect(node)
    assert node.rows == expected, (node.path, node.rows, expected)
    assert observed["total"] == len(expanded), (node.path, "total")
    assert observed["distinct"] == len(set(expanded)), (node.path, "distinct")
    assert all(type(n) is int and n > 0 for n in node.rows.values())


def compare(seed):
    rng = random.Random(seed)
    # Vary density, emptiness, operand order, threshold, output column and join arity.
    colors = ["blue", "green", "茶"]
    generated = {t: [(rng.randrange(4), rng.choice(colors)) for _ in range(rng.randrange(16))]
                 for t in ("a", "b", "r")}
    schema = [["k", "int"], ["tag", "text"]]
    catalog, _ = workbook({"tables": {
        t: {"schema": schema if t != "r" else [["rk", "int"], ["rtag", "text"]],
            "rows": [list(row) for row in rows]} for t, rows in generated.items()}, "queries": {}})
    db = sqlite3.connect(":memory:")
    try:
        for t, rows in generated.items():
            cols = "rk INTEGER, rtag TEXT" if t == "r" else "k INTEGER, tag TEXT"
            db.execute(f"CREATE TABLE {t} ({cols})")
            db.executemany(f"INSERT INTO {t} VALUES (?, ?)", rows)
        cutoff, cmp = rng.randrange(5), rng.choice(["<", ">=", "=", "!="])
        first, second = rng.sample(["a", "b"], 2)
        pairs = [["k", "rk"]]
        if rng.randrange(2):
            pairs.append(["tag", "rtag"])
        cols = rng.choice([["rtag"], ["k"], ["tag", "rtag"], ["rtag", "k"]])
        expr = {"op": "distinct" if rng.randrange(2) else "project"}
        if expr["op"] == "project":
            expr["columns"] = cols
        expr["input"] = {
            "op": "project", "columns": cols, "input": {
                "op": "join", "on": pairs, "left": {
                    "op": "filter", "where": {"left": {"col": "k"}, "cmp": cmp, "right": {"lit": cutoff}},
                    "input": {"op": "union_all", "left": scan(first), "right": scan(second)}
                }, "right": scan("r")
            }
        }
        sql_union = f"SELECT * FROM {first} UNION ALL SELECT * FROM {second}"
        sql_filter = f"SELECT * FROM ({sql_union}) WHERE k {cmp} :cutoff"
        on = " AND ".join(f"{a}={b}" for a, b in pairs)
        sql_join = f"SELECT k, tag, rk, rtag FROM ({sql_filter}) AS u JOIN r ON {on}"
        sql_project = f"SELECT {', '.join(cols)} FROM ({sql_join})"
        sql_final = f"SELECT {'DISTINCT ' if expr['op'] == 'distinct' else ''}* FROM ({sql_project})"
        root = plan(expr, catalog)
        evaluate(root)
        projection = root.children[0]
        join = projection.children[0]
        filtering, lookup = join.children
        union = filtering.children[0]
        comparisons = [(root, sql_final), (projection, sql_project), (join, sql_join),
                       (lookup, "SELECT * FROM r"), (filtering, sql_filter), (union, sql_union),
                       (union.children[0], f"SELECT * FROM {first}"), (union.children[1], f"SELECT * FROM {second}")]
        for node, sql in comparisons:
            check_node(node, list(db.execute(sql, {"cutoff": cutoff})))
        bag_checks = 0
        for op in ("except_all", "intersect_all"):
            # Compose these with projection and UNION ALL to challenge intermediate multiplicity.
            base = {"op": op, "left": scan(first), "right": scan(second)}
            expr = {"op": "project", "columns": ["tag"], "input": {
                "op": "union_all", "left": base, "right": scan(second)}}
            checked = plan(expr, catalog)
            evaluate(checked)
            unmatched = list(generated[second])
            survivors = []
            for row in generated[first]:
                paired = row in unmatched
                if paired:
                    unmatched.remove(row)
                if paired == (op == "intersect_all"):
                    survivors.append(row)
            joined = survivors + generated[second]
            bag_union = checked.children[0]
            bag_op, second_scan = bag_union.children
            cases = [(checked, [(tag,) for k, tag in joined]), (bag_union, joined),
                     (bag_op, survivors), (second_scan, generated[second]),
                     (bag_op.children[0], generated[first]), (bag_op.children[1], generated[second])]
            for node, expanded in cases:
                check_node(node, expanded)
                bag_checks += 1
        return [seed, len(generated["a"]), len(generated["b"]), len(generated["r"]), len(pairs),
                root.op, sum(root.rows.values()), len(comparisons), bag_checks]
    finally:
        db.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seeds", default=256, type=int, help="number of seeds beginning with 0")
    count = p.parse_args().seeds
    if count < 1:
        p.error("--seeds must be positive")
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    writer.writerow("seed a_rows b_rows r_rows join_keys root_op result_rows sql_nodes list_nodes".split())
    for seed in range(count):
        writer.writerow(compare(seed))
