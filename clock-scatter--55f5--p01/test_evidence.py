"""Recompute aggregate checks directly from the archived replicate observations."""
import csv
import gzip
import json
import math
from collections import defaultdict
from pathlib import Path
import statistics
import unittest

EVIDENCE = Path(__file__).parent / "evidence" / "frozen"


class FrozenStudyTests(unittest.TestCase):
    def test_grid_support_and_aggregates(self):
        groups = defaultdict(list)
        keys = set()
        with gzip.open(EVIDENCE / "replicates.csv.gz", "rt") as stream:
            for row in csv.DictReader(stream):
                replicate, m = int(row["replicate"]), int(row["m"])
                key = row["model"], m, row["method"]
                self.assertNotIn((replicate, key), keys)
                keys.add((replicate, key))
                self.assertIn(replicate, range(512))
                usable = int(row["valid"])
                candidate = int(row["candidates"])
                stride = 1 if key[2] == "overlap" else m
                starts = range(0, 257-2*m, stride)
                self.assertEqual(candidate, len(starts))
                if row["model"] == "gaps":
                    expected = sum(all(i not in range(s, s+2*m)
                                       for i in range(23, 256, 48)) for s in starts)
                    self.assertEqual(usable, expected)
                else:
                    self.assertEqual(usable, candidate)
                self.assertEqual(bool(row["avar"]), usable > 0)
                if usable:
                    groups[key].append(float(row["avar"]))
        self.assertEqual(len(keys), 512*4*7*2)
        with (EVIDENCE / "summary.csv").open() as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 56)
        for row in rows:
            key = row["model"], int(row["m"]), row["method"]
            values = groups[key]
            self.assertEqual(int(row["usable_traces"]), len(values))
            if values:
                mean = math.fsum(values)/len(values)
                var = math.fsum((x-mean)**2 for x in values)/(len(values)-1)
                self.assertAlmostEqual(float(row["mean_avar"]), mean)
                self.assertAlmostEqual(float(row["estimator_variance"]), var)
        decisions = json.loads((EVIDENCE / "decisions.json").read_text())
        report_ratio = decisions["H1"]["white_m8_variance_ratio"]
        ratio = statistics.variance(groups["white", 8, "overlap"]) / statistics.variance(groups["white", 8, "aligned"])
        self.assertEqual(ratio, report_ratio)
