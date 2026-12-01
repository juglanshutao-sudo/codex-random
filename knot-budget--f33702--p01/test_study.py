import csv
import io
import json
import unittest

import study


class Protocol(unittest.TestCase):
    def test_paired_conditions_are_complete(self):
        raw = study.artifacts()
        rows = list(csv.DictReader(io.StringIO(raw["conditions.csv"])))
        self.assertEqual(len(rows),96)
        keys = {(r["family"],int(r["seed"]),int(r["epsilon"])) for r in rows}
        self.assertEqual(keys, {(family,seed,eps) for family in study.FAMILIES
                               for seed in range(8) for eps in (1,2,4)})
        traces = list(csv.DictReader(io.StringIO(raw["samples.csv"])))
        self.assertEqual(len(traces),4*8*36)
        summary = json.loads(raw["summary.json"])
        self.assertEqual(sum(int(r['greedy_segments'])*10 > 11*int(r['optimal_segments'])
                             for r in rows), summary["h2_violations"])
