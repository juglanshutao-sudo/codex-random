import csv
import json
from itertools import combinations
from pathlib import Path
import subprocess
import sys
import unittest

from edit_graph import SearchLimit, shortest_script, neighbors
from witness import dl, osa, rank, ranking_change


class DistanceTests(unittest.TestCase):
    def test_known_pairs_and_symmetry(self):
        for a, b, expected in [
            ("", "", (0, 0)), ("", "abc", (3, 3)), ("abc", "abc", (0, 0)),
            ("ca", "abc", (3, 2)), ("ab", "ba", (1, 1)), ("abba", "baba", (1, 1)),
            ("录音", "音录", (1, 1)), ("a", "A", (1, 1)),
        ]:
            for x, y in [(a, b), (b, a)]:
                with self.subTest(a=x, b=y):
                    self.assertEqual((osa(x, y), dl(x, y)), expected)

    def test_registered_strict_reversal(self):
        report = rank("ca####fe", ["abc####edf", "xxxxx#fe"], verify=True)
        self.assertEqual([(r["osa"], r["dl"]) for r in report["candidates"]], [(6, 4), (5, 5)])
        self.assertEqual(report["pairs"][0]["change"], "strict_reversal")
        for row in report["candidates"]:
            path = row["oracle_path"]
            self.assertEqual(len(path) - 1, row["dl"])
            for source, target in zip(path, path[1:]):
                self.assertIn(target, neighbors(source, sorted(set(source + target))))

    def test_single_edit_controls(self):
        for term in ("", "ab", "aab"):
            for neighbor in neighbors(term, "abc"):
                self.assertEqual((osa(term, neighbor), dl(term, neighbor)), (1, 1))

    def test_oracle_never_turns_exhaustion_into_distance(self):
        with self.assertRaises(SearchLimit):
            shortest_script("ab", "bca", max_states=1)
        self.assertEqual(shortest_script("", ""), [""])

    def test_five_pair_categories_and_order_invariance(self):
        for a, b, expected in [
            ((1, 1), (2, 2), "same_preference"), ((1, 1), (1, 1), "same_tie"),
            ((2, 1), (1, 1), "tie_created"), ((2, 1), (2, 2), "tie_broken"),
            ((3, 1), (2, 2), "strict_reversal"),
        ]:
            self.assertEqual(ranking_change(a, b), expected)
            self.assertEqual(ranking_change(b, a), expected)

    def test_cli_and_invalid_input(self):
        base = Path(__file__).parent
        cmd = [sys.executable, "-B", str(base / "witness.py")]
        sample = subprocess.run(cmd + ["--input", str(base / "examples" / "register.json")],
                                check=True, capture_output=True, text=True)
        self.assertEqual(json.loads(sample.stdout)["candidates"][0]["dl"], 2)
        for invalid in ('{"query":"","candidates":["a","a"]}', '{"query":1}', 'not JSON'):
            bad = subprocess.run(cmd + ["--input", "-"], input=invalid, capture_output=True, text=True)
            self.assertEqual(bad.returncode, 2)
            self.assertNotIn("Traceback", bad.stderr)


class StudyTests(unittest.TestCase):
    def test_raw_panels_and_census_reconcile(self):
        results = Path(__file__).parent / "results"
        summary = json.loads((results / "summary.json").read_text(encoding="utf-8"))
        with (results / "panel_scores.csv").open(encoding="utf-8") as stream:
            scores = {}
            for row in csv.DictReader(stream):
                scores.setdefault(row["panel"], {})[row["candidate"]] = int(row["osa"]), int(row["dl"])
        with (results / "panel_pairs.csv").open(encoding="utf-8") as stream:
            pairs = {}
            for row in csv.DictReader(stream):
                group = scores[row["panel"]]
                pair = (row["left"], row["right"])
                self.assertEqual(row["change"], ranking_change(group[pair[0]], group[pair[1]]))
                pairs.setdefault(row["panel"], []).append(pair)
        self.assertEqual(len(scores), 200)
        for panel, group in scores.items():
            self.assertCountEqual(combinations(group, 2), pairs[panel])
        with (results / "exhaustive.csv").open(encoding="utf-8") as stream:
            all_pairs = list(csv.DictReader(stream))
        self.assertEqual(len(all_pairs), summary["ordered_pairs"])
        self.assertTrue(all(row["dl"] == row["oracle"] for row in all_pairs))
        self.assertEqual(summary["finite_rank_pairs"], 40 * 39 * 38 // 2)
        with (results / "finite_rank_census.csv").open(encoding="utf-8") as stream:
            census = list(csv.DictReader(stream))
        for category, total in summary["finite_rank_counts"].items():
            self.assertEqual(sum(int(row[category]) for row in census), total)

    def test_removed_separator_counterexample(self):
        scores = rank("cafe", ["abcedf", "xxxxx"], verify=True)
        self.assertEqual(scores["pairs"][0]["change"], "tie_broken")
        self.assertTrue(all(r["oracle_agrees"] for r in scores["candidates"]))


if __name__ == "__main__":
    unittest.main()
