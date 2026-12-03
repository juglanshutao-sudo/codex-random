"""Independent SQLite oracle and end-to-end tests. Run with python3 -B verify.py."""
import itertools
import json
from pathlib import Path
import random
import sqlite3
import subprocess
import sys
import tempfile
import unittest

from baseline import binary
from engine import execute, validate, variables
from planner import plan

ROOT = Path(__file__).resolve().parent


def case(*spec):
    return validate({"relations": [
        {"name": f"T{i}", "columns": list(cols), "rows": [list(r) for r in rows]}
        for i, (cols, rows) in enumerate(spec)]})


def oracle(tables, order):
    # Use synthetic SQLite column identifiers: user columns A/a are distinct.
    aliases = {c: f"v{i}" for i, c in enumerate(variables(tables))}
    with sqlite3.connect(":memory:") as db:
        names = []
        for i, t in enumerate(tables):
            name = f"t{i}"
            names.append(name)
            cols = [aliases[c] for c in t.columns] or [f"unit{i}"]
            schema = ",".join(f"{col} INTEGER NOT NULL" for col in cols)
            db.execute(f"CREATE TABLE {name} ({schema})")
            placeholders = ",".join("?" for _ in cols)
            db.executemany(f"INSERT INTO {name} VALUES ({placeholders})",
                           [r or (1,) for r in t.rows])
        cols = ",".join(aliases[c] for c in order) or "1"
        query = f"SELECT DISTINCT {cols} FROM " + " NATURAL JOIN ".join(names) + f" ORDER BY {cols}"
        result = db.execute(query).fetchall()
        return result if order else [() for _ in result]


class Conformance(unittest.TestCase):
    def orders(self, tables):
        default = variables(tables)
        for order in itertools.permutations(default):
            actual = execute(tables, order, 7)
            expected = oracle(tables, order)
            self.assertEqual(actual["rows"], expected)
            self.assertEqual(actual["unrecorded_hits"] + len(actual["hit_prefixes"]),
                             sum(l["hits"] for l in actual["levels"]))
        cols, rows, _ = binary(tables, [t.name for t in tables])
        self.assertEqual(sorted(rows), oracle(tables, cols))

    def test_known_inputs(self):
        for filename in ("tiny", "skew", "sparse"):
            doc = json.loads((ROOT / "examples" / (filename + ".json")).read_text())
            self.orders(validate(doc))

    def test_empty_product_duplicates_and_nullary(self):
        for tables in [
            case(("x", []), ("xy", [(1, 2)])),
            case(("x", [(4,), (4,), (-1,)]), ("y", [(0,), (-5,)])),
            case(("", [(), ()]), ("x", [(3,), (3,)])),
            case(("", []), ("x", [(3,)])),
            case(("", [()]), ("", [()])), case(("", [])),
            case(("xa", [(1, 2), (1, 3)]), ("ax", [(2, 1), (9, 0)])),
            case(("A", [(2**63-1,), (-2**63,)]), ("a", [(-2**63,)])),
        ]:
            self.orders(tables)

    def test_seeded_differential(self):
        rng = random.Random(19081)
        for _ in range(80):
            tables = []
            for _ in range(rng.randint(1, 5)):
                cols = rng.sample(list("xyzw"), rng.randint(1, 3))
                rows = [tuple(rng.randint(-2, 2) for _ in cols) for _ in range(rng.randint(0, 16))]
                tables.append((cols, rows))
            self.orders(case(*tables))

    def test_skipped_levels_and_metrics(self):
        data = case(("x", [(-2,), (0,), (1,), (3,)]), ("x", [(1,), (4,)]))
        r = execute(data, ("x",), 1)
        self.assertEqual(r["rows"], [(1,)])
        self.assertEqual(r["hit_prefixes"], [(1,)])
        self.assertEqual([r["levels"][0][k] for k in ("opens","seeks","nexts","keys_skipped")], [2,2,1,4])
        tables = case(("xz", [(1, 1), (2, 2)]), ("y", [(4,), (5,)]), ("z", [(1,), (2,)]))
        self.orders(tables)

    def test_explained_seek_equality_overshoot_exhaustion(self):
        source = ROOT / "examples/seek-gap.json"
        tables = validate(json.loads(source.read_text()))
        order = ("g", "x")
        plain = execute(tables, order, 8)
        full = execute(tables, order, 8, 20)
        expected = [
            ("x", (0,), "R", -2, 1, 1, 2), ("x", (0,), "R", 1, 4, None, 2),
            ("g", (), "S", 0, 1, 1, 1), ("x", (1,), "R", 1, 3, 5, 1),
            ("x", (1,), "S", 3, 5, 7, 1), ("x", (1,), "R", 5, 7, None, 1),
        ]
        fields = ("column", "prefix", "relation", "from", "target", "reached", "skipped")
        self.assertEqual([tuple(e[k] for k in fields) for e in full["seek_events"]], expected)
        for level in full["levels"]:
            events = [e for e in full["seek_events"] if e["column"] == level["column"]]
            self.assertEqual(len(events), level["seeks"])
            self.assertEqual(sum(e["skipped"] for e in events), level["keys_skipped"])
        self.assertEqual(full["rows"], oracle(tables, order))
        for limit in (0, 1, 3, 6, 10):
            observed = execute(tables, order, 8, limit)
            for field in ("levels", "rows", "build", "hit_prefixes", "unrecorded_hits"):
                self.assertEqual(observed[field], plain[field])
            self.assertEqual(observed["seek_events"], full["seek_events"][:limit])
            self.assertEqual(observed["unrecorded_seeks"], max(6-limit, 0))
        with self.assertRaises(ValueError):
            execute(tables, order, 8, -1)

    def test_quadratic_binary_and_alternative_plan(self):
        t = validate(json.loads((ROOT / "examples/skew.json").read_text()))
        _, _, stages = binary(t, "RST")
        self.assertEqual([s["rows"] for s in stages], [32, 1024, 32])
        _, _, stages = binary(t, "RTS")
        self.assertEqual([s["rows"] for s in stages], [32, 32, 32])

    def test_plan_matches_all_sqlite_subset_costs_and_optimum(self):
        rng = random.Random(1045)
        samples = [case(("", [(), ()]), ("x", [(1,), (1,)]), ("y", [(-2,), (4,)]), ("z", [])),
                   case(("", [])), case(("x", [(1,)]), ("x", [(2,)]))]
        for filename in ("greedy-trap", "skew", "sparse"):
            samples.append(validate(json.loads((ROOT / f"examples/{filename}.json").read_text())))
        for _ in range(20):
            spec = []
            for _ in range(4):
                cols = rng.sample(list("xyz"), rng.randint(1, 3))
                rows = [tuple(rng.randint(-1, 2) for _ in cols) for _ in range(rng.randint(0, 8))]
                spec.append((cols, rows))
            samples.append(case(*spec))
        for tables in samples:
            result = plan(tables)
            costs = {}
            for size in range(2, len(tables)):
                for group in itertools.combinations(tables, size):
                    costs[frozenset(t.name for t in group)] = len(oracle(group, variables(group)))
            actual = {frozenset(s["tables"]): s["rows"] for s in result["subsets"]}
            self.assertEqual(actual, costs)
            options = [(sum(costs[frozenset(p[:i])] for i in range(2, len(p))), p)
                       for p in itertools.permutations(t.name for t in tables)]
            self.assertEqual((result["intermediate_total"], tuple(result["plan"])), min(options))
            _, _, stages = binary(tables, result["plan"])
            self.assertEqual(result["intermediate_rows"], [s["rows"] for s in stages[1:-1]])
            counted = execute(tables, variables(tables), collect_rows=False)
            self.assertEqual(counted["rows"], [])
            self.assertEqual(counted["row_count"], len(oracle(tables, variables(tables))))

    def test_plan_limit_and_greedy_trap(self):
        t = validate(json.loads((ROOT / "examples/greedy-trap.json").read_text()))
        chosen = plan(t)
        self.assertEqual(chosen["intermediate_total"], 30)
        _, _, greedy = binary(t, "TUSR")
        self.assertEqual([s["rows"] for s in greedy[1:-1]], [7, 25])
        self.assertEqual(chosen["intermediate_rows"], [12, 18])
        with self.assertRaisesRegex(ValueError, "at most 7"):
            plan(case(*[("x", []) for _ in range(8)]))

    def test_input_validation(self):
        def table(columns, rows):
            return {"name": "R", "columns": columns, "rows": rows}
        for spec in [None, {}, {"relations": []}, {"relations": [1]},
                     {"relations": [table(["a","a"], [])]},
                     {"relations": [table(["a"], [[True]])]},
                     {"relations": [table(["a"], [[2**63]])]},
                     {"relations": [table(["a"], [[]])]},
                     {"relations": [table(["a"], [[1.0]])]},
                     {"relations": [table(["some name"], [])]},
                     {"relations": [table([], []),table([], [])]}]:
            with self.assertRaises(ValueError):
                validate(spec)

    def test_cli_export_reopen_and_errors(self):
        def call(*args):
            return subprocess.run([sys.executable, "-B", str(ROOT / "loom.py"), *map(str, args)],
                                  capture_output=True, text=True)
        tiny = ROOT / "examples/tiny.json"
        with tempfile.TemporaryDirectory() as directory:
            export = Path(directory)/"joined.json"
            self.assertEqual(call("run", tiny, "--order", "b", "c", "a", "-o", export).returncode, 0)
            first = json.loads(export.read_text())
            self.assertEqual(first["relations"][0]["rows"], [[0,1,1], [0,2,2]])
            second = call("run", export, "--order", "a","b","c")
            self.assertEqual(json.loads(second.stdout)["relations"][0]["rows"], [[1,0,1],[2,0,2]])
            check = call("compare", tiny, "--order","a","b","c","--order","b","c","a")
            self.assertEqual(len(json.loads(check.stdout)["comparisons"]), 2)
            before = export.read_bytes()
            for args in [("run", tiny, "--order", "a", "-o", export),
                         ("run", tiny, "--trace", "-1", "-o", export),
                         ("run", tiny, "--binary-plan", "R", "S", "-o", export),
                         ("run", export, "-o", export),
                         ("run", export.parent/"missing.json")]:
                p = call(*args)
                self.assertEqual(p.returncode, 2)
                self.assertIn("loom:", p.stderr)
                self.assertEqual(export.read_bytes(), before)


if __name__ == "__main__":
    unittest.main(verbosity=2)
