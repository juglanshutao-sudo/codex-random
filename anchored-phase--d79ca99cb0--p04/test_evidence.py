import unittest
from unittest.mock import patch

import experiment
from phase import solve


class EvidenceTests(unittest.TestCase):
    def test_generator_rejects_missing_truth_even_in_optimized_python(self):
        def lose_every_label(record):
            result = solve(record)
            result["labels"] = [[] for _ in record["wrapped"]]
            return result

        with patch.object(experiment, "solve", lose_every_label):
            with self.assertRaisesRegex(ValueError, "coverage"):
                next(experiment.paired_trials())

    def test_empty_tail_is_not_silently_truncated(self):
        with self.assertRaisesRegex(ValueError, "length"):
            experiment.count_coverage([1, 2], [[1]])

    def test_mixed_coverage(self):
        self.assertEqual(experiment.count_coverage([1, 2, -1], [[1, 2], [0], [-1]]), 2)

    def test_relaxing_impossible_record_can_increase_unique_count(self):
        r = dict(period=10, speed=0, error=0, times=[0, 1], wrapped=[0, 1], anchors=[[0, 0]])
        self.assertEqual(solve(r)["labels"], [[], []])
        for update in [dict(speed=1), dict(error=1)]:
            self.assertEqual(solve(dict(r, **update))["labels"], [[0], [0]])


class CalibrationTests(unittest.TestCase):
    def test_wrong_singleton_is_not_counted_as_rejection(self):
        from sensitivity import measure
        record = dict(period=10, speed=4, error=0, times=[0, 1], wrapped=[0, 6], anchors=[[0, 0]])
        measured = measure(record, [0, 0])
        self.assertEqual(measured["status"], "unique")
        self.assertEqual(measured["outcome"], "wrong_singleton_records")
        self.assertEqual(measured["wrong_singleton_indices"], [1])
        self.assertEqual(measured["true_tuple_conflict"]["excess"], 2)

    def test_marginal_coverage_can_hide_a_joint_conflict(self):
        from sensitivity import measure
        # Both directions through the half-turn fit. The putative true vector
        # chooses the positive middle and the negative second-middle samples.
        record = dict(period=10, speed=5, error=0, times=[0, 1, 2, 3], wrapped=[0, 5, 5, 0],
                      anchors=[[0, 0], [3, 0]])
        measured = measure(record, [0, 0, -1, 0])
        self.assertEqual(measured["outcome"], "excluded_without_wrong_singleton")
        self.assertEqual(measured["covered_samples"], 4)
        self.assertEqual(measured["true_tuple_conflict"]["excess"], 5)


class PublishedCounts(unittest.TestCase):
    def test_csv_matches_membership_recount_from_all_raw_records(self):
        import csv
        import json
        from collections import defaultdict
        from pathlib import Path

        evidence = Path(__file__).parent / "evidence"
        observed = defaultdict(int)
        with (evidence / "trials.jsonl").open(encoding="utf-8") as f:
            for row in map(json.loads, f):
                actual = sum(k in s for k, s in zip(row["true_labels"], row["feasible_labels"]))
                self.assertEqual(len(row["true_labels"]), len(row["feasible_labels"]))
                self.assertEqual(row["true_in_set"], actual)
                observed[row["cadence"], row["error"], row["anchors"]] += actual
        with (evidence / "summary.csv").open(encoding="utf-8") as f:
            reported = {(r["cadence"], int(r["error"]), r["anchors"]): int(r["true_in_set"])
                        for r in csv.DictReader(f)}
        self.assertEqual(dict(observed), reported)
