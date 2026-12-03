import csv
import itertools
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import skating

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"


def run_example(name):
    return skating.score(*skating.read_cards(EXAMPLES / f"{name}-roster.csv",
                                             EXAMPLES / f"{name}-marks.csv"))


def marks_by_bib(report):
    return {bib: row["mark"] for row in report["placements"] for bib in row["bibs"]}


class PublishedWorksheets(unittest.TestCase):
    def test_dme_item117(self):
        actual = run_example("dme117")
        self.assertEqual(marks_by_bib(actual), dict(zip(("228", "366", "237", "161", "222", "211"), range(1, 7))))
        self.assertEqual(actual["majority"], 6)
        first, second = (s for s in actual["ledger"] if s["action"] == "column" and s["threshold"] <= 2)
        self.assertEqual(first["qualified"], [])
        self.assertEqual(second["qualified"], ["228", "366"])
        # A smaller sum cannot compensate for a smaller majority.
        self.assertEqual(second["tallies"]["228"], {"count": 7, "sum": 11})
        self.assertEqual(second["tallies"]["366"], {"count": 6, "sum": 9})

    def test_no_comparison_when_no_majority(self):
        report = run_example("dme117")
        for step in report["ledger"]:
            if step["action"] == "compare":
                self.assertGreaterEqual(len(step["tallies"]), 2)

    def test_dsa_multi_tie(self):
        result = run_example("dsa34")
        self.assertEqual(marks_by_bib(result), dict(zip(("20", "50", "40", "10", "60", "30"), range(1, 7))))
        compares = [step for step in result["ledger"] if step["action"] == "compare"]
        self.assertEqual(compares[-2]["ordered_groups"], [["10", "60"], ["30"]])
        self.assertEqual(compares[-1]["tallies"], {"10": {"count": 5, "sum": 19}, "60": {"count": 3, "sum": 9}})

    def test_dsa_final_tie(self):
        result = run_example("dsa36")
        self.assertEqual(marks_by_bib(result), {"10": 1, "20": 2, "30": 3.5, "40": 3.5, "50": 5, "60": 6})
        self.assertEqual(result["placements"][2], {"bibs": ["30", "40"], "first": 3, "last": 4, "mark": 3.5})
        # The main worksheet resumes at the next global column after resolving the tie.
        self.assertIn((4, 5), [(s["threshold"], s["next_position"]) for s in result["ledger"] if s["action"] == "column"])

    def test_dsa_separate_answer_07_01(self):
        self.assertEqual(marks_by_bib(run_example("dsa07-01")),
                         dict(zip(("20", "10", "60", "50", "40", "30"), range(1, 7))))

    def test_kansas_city_published_sum_checkpoint(self):
        # Only the published in-range ranks are available in the guide text.
        figures = skating.count_votes(["A", "C"], {"A": [2, 3, 3, 4, 4], "C": [2, 2, 3, 3, 4]}, 4)
        self.assertEqual(figures, {"A": {"count": 5, "sum": 16}, "C": {"count": 5, "sum": 14}})


class EdgeCases(unittest.TestCase):
    def test_three_way_tie_occupies_three_positions(self):
        result = skating.score("练习", ["A", "B", "C"], {"09": [1, 2, 3], "07": [2, 3, 1], "01": [3, 1, 2]})
        self.assertEqual(result["placements"], [{"bibs": ["09", "07", "01"], "first": 1, "last": 3, "mark": 2}])

    def test_single_entry(self):
        self.assertEqual(marks_by_bib(skating.score("练习", ["A"], {"001": [1]})), {"001": 1})

    def test_every_three_by_two_panel(self):
        # An even panel of two requires both votes; all 36 ballots have a simple
        # independent ordering by worst mark, then sum.
        perms = list(itertools.permutations((1, 2, 3)))
        for first, second in itertools.product(perms, repeat=2):
            cards = {str(i): [first[i], second[i]] for i in range(3)}
            result = skating.score("练习", ["A", "B"], cards)
            self.assertEqual(result["majority"], 2)
            keys = {bib: (max(pair), sum(pair)) for bib, pair in cards.items()}
            for bib in cards:
                low = 1 + sum(key < keys[bib] for key in keys.values())
                high = sum(key <= keys[bib] for key in keys.values())
                self.assertEqual(marks_by_bib(result)[bib], (low + high) / 2)


class CommandLine(unittest.TestCase):
    def cli(self, roster, marks, *args):
        return subprocess.run([sys.executable, "-B", str(ROOT / "skating.py"), str(roster), str(marks), *args],
                              capture_output=True, text=True)

    def test_json_and_text(self):
        cards = [EXAMPLES / "dme117-roster.csv", EXAMPLES / "dme117-marks.csv"]
        data = self.cli(*cards, "--format", "json")
        self.assertEqual(data.returncode, 0, data.stderr)
        self.assertEqual(json.loads(data.stdout), run_example("dme117"))
        text = self.cli(*cards)
        self.assertEqual(text.returncode, 0, text.stderr)
        self.assertIn("席位 1  记分 1  选手 228", text.stdout)
        self.assertIn("228=7/11", text.stdout)

    def test_file_and_cell_errors(self):
        roster = EXAMPLES / "dsa34-roster.csv"
        original = (EXAMPLES / "dsa34-marks.csv").read_text()
        cases = [
            (original.replace("couple,A,B,C,D,E", "couple,A,A,C,D,E"), "重复标识 A"),
            (original.replace("couple,A,B,C,D,E", "couple,A,B,C,D"), "缺少 E"),
            (original.replace("couple,A,B,C,D,E", "couple,A,B,C,D,X"), "多出 X"),
            (original.replace("10,2,3,5,4,5", "10,2,3,5,4"), "应有 5 票"),
            (original.replace("10,2,3,5,4,5", "10,2,3,,4,5"), "裁判 C"),
            (original.replace("10,2,3,5,4,5", "10,2,3,7,4,5"), "1 至 6"),
            (original.replace("10,2,3,5,4,5\n", ""), "缺少 10"),
            (original.replace("20,1,6,3,1,1", "10,1,6,3,1,1"), "未登记或重复"),
            (original.replace("20,1,6,3,1,1", "20,2,6,3,1,1"), "裁判 A 重复"),
            (original.replace("30,3,4", "99,3,4"), "未登记或重复"),
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "marks.csv"
            for content, target in cases:
                with self.subTest(target=target):
                    path.write_text(content)
                    result = self.cli(roster, path)
                    self.assertEqual(result.returncode, 2)
                    self.assertEqual(result.stdout, "")
                    self.assertIn(target, result.stderr)
            path.unlink()
            self.assertEqual(self.cli(roster, path).returncode, 2)

    def test_row_and_judge_order(self):
        roster = EXAMPLES / "dsa34-roster.csv"
        with (EXAMPLES / "dsa34-marks.csv").open() as stream:
            rows = list(csv.reader(stream))
        with tempfile.TemporaryDirectory() as directory:
            reordered = Path(directory) / "marks.csv"
            with reordered.open("w", encoding="utf-8-sig", newline="") as stream:
                writer = csv.writer(stream)
                for row in [rows[0], *reversed(rows[1:])]:
                    writer.writerow([row[0], *reversed(row[1:])])
            self.assertEqual(skating.score(*skating.read_cards(roster, reordered)), run_example("dsa34"))


if __name__ == "__main__":
    unittest.main()
