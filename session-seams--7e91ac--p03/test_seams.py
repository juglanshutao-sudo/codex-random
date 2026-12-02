import csv
from itertools import combinations, product
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import seams
from spike import witness


class SeamTests(unittest.TestCase):
    def test_oracle_enumerates_short_binary_partitions(self):
        for truth, proposed in product(product(range(2), repeat=4), repeat=2):
            counts = seams.score(truth, proposed)
            outcomes = [(truth[i] == truth[j], proposed[i] == proposed[j])
                        for i, j in combinations(range(4), 2)]
            for expected, key in [((True, True), "same_pair_tp"), ((True, False), "split_pairs"),
                                  ((False, True), "merge_pairs")]:
                self.assertEqual(outcomes.count(expected), counts[key])
            joins = sum(a == b for a, b in zip(truth, truth[1:]))
            splits = sum(truth[i] == truth[i+1] and proposed[i] != proposed[i+1]
                         for i in range(3))
            merges = sum(truth[i] != truth[i+1] and proposed[i] == proposed[i+1]
                         for i in range(3))
            self.assertEqual((joins, 3-joins, splits, merges), (
                counts["true_joins"], counts["true_cuts"], counts["false_cuts"], counts["false_joins"]))

    def test_witness_matches_independent_spike(self):
        times, rows = witness()
        events = [seams.Event("u", str(i), t) for i, t in enumerate(times)]
        for world, method, truth, prediction, splits, merges in rows:
            self.assertEqual(prediction, seams.partition(events, method, 1800))
            metrics = seams.score(truth, prediction)
            self.assertEqual((splits, merges), (metrics["split_pairs"], metrics["merge_pairs"]))

    def test_equal_timeout_and_same_second(self):
        stream = [seams.Event("u", str(i), t) for i, t in enumerate([0,0,1799,3599])]
        self.assertEqual(seams.partition(stream, "gap",1800), [0,0,0,1])
        boundary = [seams.Event("u", "0",1799), seams.Event("u", "1",1800)]
        self.assertEqual(seams.partition(boundary, "clock",1800), [0,1])

    def test_paired_conditions_share_labels_and_ids(self):
        streams = [seams.generate(21, *options) for options in seams.CONDITIONS.values()]
        self.assertEqual(streams[0], seams.generate(21, False, False))
        for candidate in streams:
            self.assertEqual([labels for _, labels in candidate], [labels for _, labels in streams[0]])

    def test_cli_sorts_and_separates_users(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"test.csv"
            path.write_text("user,event_id,time\na,1,2000\nb,1,2500\na,2,1\n")
            args = [sys.executable, "seams.py", "infer", str(path), "--method","gap"]
            proc = subprocess.run(args, capture_output=True, text=True, check=True)
            parsed = list(csv.DictReader(proc.stdout.splitlines()))
            self.assertEqual([(r["user"],r["group"]) for r in parsed], [('a','0'),('a','1'),('b','0')])
            path.write_text("user,event_id,time\na,1,10\na,1,1\n")
            bad = subprocess.run(args, capture_output=True, text=True)
            self.assertEqual(bad.returncode, 2)
            self.assertEqual(bad.stdout, "")
            self.assertIn("row 3",bad.stderr)

    def test_separated_hand_bound(self):
        for seed in range(24):
            for events, labels in seams.generate(seed,False,False):
                self.assertEqual(seams.partition(events, 'gap',1800), labels)


if __name__ == '__main__':
    unittest.main()
