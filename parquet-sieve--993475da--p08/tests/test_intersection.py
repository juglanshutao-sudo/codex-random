import itertools
import math
import operator
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import pyarrow as pa
import pyarrow.parquet as pq

from sieve import explain


def evaluate(value, clause):
    """Python scalar oracle, independent of the planner and the Arrow scanner."""
    op, *literal = clause
    if op == "is-null":
        return value is None
    if value is None:
        return False
    if op == "not-null":
        return True
    if op == "is-nan":
        return math.isnan(value)
    ops = {"eq": operator.eq, "ne": operator.ne, "le": operator.le, "lt": operator.lt,
           "ge": operator.ge, "gt": operator.gt}
    return ops[op](value, float(literal[0]))


class IntersectionTests(unittest.TestCase):
    def test_every_pair_float_truth_table(self):
        # NaN, infinities, null and negative zero deliberately coexist in this file.
        values = [None, float("nan"), -math.inf, -1., -0., 0., 1., math.inf]
        clauses = [(op, v) for op in ("eq", "ne", "le", "lt", "ge", "gt") for v in ("0", "1")]
        clauses += [(op,) for op in ("is-null", "not-null", "is-nan")]
        with TemporaryDirectory() as directory:
            path = Path(directory) / "float.parquet"
            pq.write_table(pa.table({"x": values}), path, row_group_size=2, write_statistics=False)
            for pair in itertools.combinations_with_replacement(clauses, 2):
                report = explain(path, [("x", *clause) for clause in pair], True)
                for g in report["row_groups"]:
                    begin = g["group"] * 2
                    expected = sum(all(evaluate(v, clause) for clause in pair)
                                   for v in values[begin:begin + 2])
                    self.assertEqual(g["matching_rows"], expected, pair)
                    if expected:
                        self.assertEqual(g["decision"], "keep", pair)
                if report["constraint_conflicts"]:
                    self.assertEqual(report["summary"]["skipped_groups"], 4, pair)

    def test_typed_witnesses_and_proofs(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "types.parquet"
            decimal = pa.decimal128(38, 3)
            huge1 = "123456789012345678901234567890.001"
            huge2 = "123456789012345678901234567890.002"
            table = pa.table({
                "int": pa.array([0, 1, 2, 3, None], pa.uint8()),
                "bool": [True, False, None, True, False],
                "f": [float("nan"), 0., -0., 1., None],
                "ts": pa.array([1, 2, 3, None, 4], pa.timestamp("ns", tz="UTC")),
                "dec": pa.array([huge1, huge2, None, "0", "0"]).cast(decimal),
                "day": pa.array(["2024-02-28", "2024-02-29", "2024-03-01", None, None]).cast(pa.date32()),
                "word": ["é", "東京", "à", None, "á"],
            })
            t1 = "1970-01-01T00:00:00.000000001Z"
            t2 = "1970-01-01T01:00:00.000000002+01:00"
            impossible = [
                [("int","gt","5"), ("int","le","5")],
                [("int","gt","1"), ("int","lt","2")],
                [("int","ge","1"), ("int","lt","3"), ("int","ne","1"), ("int","ne","2")],
                [("int","gt","255")], [("bool","ne","true"), ("bool","ne","false")],
                [("ts","gt",t1), ("ts","lt",t2)], [("dec","gt",huge1), ("dec","lt",huge2)],
                [("day","gt","2024-02-28"), ("day","lt","2024-02-29")],
                [("word","ge","東京"), ("word","lt","東京")],
                [("f","eq","0"), ("f","ne","-0.0")], [("f","is-null"), ("f","ne","0")],
                [("f","is-nan"), ("f","is-null")], [("f","is-nan"), ("f","le","0")],
            ]
            possible = [
                ([("f","is-nan"), ("f","ne","0"), ("f","not-null")], 1),
                ([("f","is-null"), ("f","is-null")], 1), ([("f","eq","0"), ("f","eq","-0")], 2),
                ([("int","ge","1"), ("int","le","2"), ("int","ne","1")], 1),
                ([("f","is-null"), ("bool","not-null")], 1),
                ([("ts","ge",t1), ("ts","lt",t2)], 1),
                ([("dec","ge",huge1), ("dec","lt",huge2)], 1),
            ]
            for enabled in (False, True):
                pq.write_table(table, path, row_group_size=2, write_statistics=enabled)
                for clauses in impossible:
                    result = explain(path, clauses, True)
                    self.assertTrue(result["constraint_conflicts"], clauses)
                    self.assertEqual(result["summary"]["matching_rows"], 0, clauses)
                    self.assertEqual(result["summary"]["skipped_groups"], 3, clauses)
                for clauses, expected in possible:
                    result = explain(path, clauses, True)
                    self.assertFalse(result["constraint_conflicts"], clauses)
                    self.assertEqual(result["summary"]["matching_rows"], expected, clauses)
                    self.assertEqual(result["summary"]["wrongly_skipped_rows"], 0, clauses)
