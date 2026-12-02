"""Verify archived matrices via general determinant expansion and exact enumeration counts."""
import csv
import gzip
import json
import unittest
from collections import Counter, defaultdict
from functools import cache
from itertools import permutations
from math import prod
from pathlib import Path


EVIDENCE = Path(__file__).resolve().parent / "evidence"


@cache
def signed_permutations(n):
    return [(perm, (-1)**sum(x > y for i, x in enumerate(perm) for y in perm[i+1:]))
            for perm in permutations(range(n))]


def determinant(matrix, p):
    return sum(sign * prod(row[col] for row, col in zip(matrix, perm))
               for perm, sign in signed_permutations(len(matrix))) % p


class CycleEnumeration(unittest.TestCase):
    def test_every_archived_assignment(self):
        seen = defaultdict(set)
        ranks = defaultdict(Counter)
        with gzip.open(EVIDENCE / "cycle-assignments.csv.gz", "rt", encoding="utf8") as archive:
            for row in csv.DictReader(archive):
                n, p = int(row["order"]), int(row["prime"])
                model = row["model"]
                key = (p, n, model)
                d = tuple(map(int, row["diagonal"].split()))
                s = tuple(map(int, row["cyclic_shift"].split()))
                self.assertEqual((len(d), len(s)), (n, n))
                self.assertTrue(all(0 < x < p for x in d+s))
                self.assertNotIn((d,s), seen[key])
                seen[key].add((d,s))
                if model == "row_col_factors":
                    self.assertEqual(prod(d) % p, prod(s) % p)
                matrix = [[d[i] if i == j else s[i] if j == (i+1) % n else 0
                           for j in range(n)] for i in range(n)]
                det = determinant(matrix, p)
                leading_minor = determinant([r[:-1] for r in matrix[:-1]], p)
                self.assertNotEqual(leading_minor, 0)
                self.assertEqual(det, int(row["det_mod"]))
                actual = n if det else n-1
                self.assertEqual(actual, int(row["field_rank"]))
                ranks[key][actual] += 1

        conditions = {(p, n) for n in (2,3,4,5) for p in (2,3)} | {(5,2), (5,3)}
        expected_keys = {(p,n,m) for p,n in conditions for m in ("independent","row_col_factors")}
        self.assertEqual(set(ranks), expected_keys)
        summaries = json.loads((EVIDENCE / "cycle-summary.json").read_text())
        self.assertEqual(len(summaries), len(expected_keys))
        self.assertEqual({(r["prime"],r["order"],r["model"]) for r in summaries}, expected_keys)
        for group in summaries:
            p, n, model = group["prime"], group["order"], group["model"]
            key = (p, n, model)
            total = (p-1)**(2*n - int(model == "row_col_factors"))
            factor = seen[(p,n,"row_col_factors")]
            self.assertTrue(factor <= seen[(p,n,"independent")])
            self.assertEqual(len(seen[key]), total)
            self.assertEqual(group["distinct"], total)
            self.assertEqual(group["structural_rank"], n)
            self.assertEqual(group["deficient"], ranks[key][n-1])
            self.assertEqual(group["full"], ranks[key][n])
            self.assertEqual(group["feasible_ranks"], sorted(ranks[key]))
