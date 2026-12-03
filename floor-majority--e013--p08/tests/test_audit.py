import copy
import itertools
import json
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import audit
from skating import read_cards, score

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples"
ARCHIVE = ROOT / "evidence/dsa34-report.json"


def cards(name):
    return read_cards(EX / f"{name}-roster.csv", EX / f"{name}-marks.csv")


def run_cli(name, report, *args):
    return subprocess.run([sys.executable, "-B", str(ROOT / "audit.py"), str(EX / f"{name}-roster.csv"),
                           str(EX / f"{name}-marks.csv"), str(report), *args], capture_output=True, text=True)


class Audit(unittest.TestCase):
    def test_public_archive_and_judge_witness(self):
        out = run_cli("dsa34", ARCHIVE, "--bib", "10", "--format", "json")
        self.assertEqual(out.returncode, 0, out.stderr)
        report = json.loads(out.stdout)
        self.assertTrue(report["valid"])
        self.assertEqual(report["steps"], 12)
        self.assertEqual(report["witness"][-1]["votes"], [{"judge": j, "mark": m}
                                                          for j, m in zip("ABCDE", [2, 3, 5, 4, 5])])

    def test_corrupt_ledger_keeps_final_results_but_fails(self):
        out = run_cli("dsa34", EX / "dsa34-training-ledger.json", "--format", "json")
        self.assertEqual(out.returncode, 1)
        self.assertEqual(json.loads(out.stdout)["difference"],
                         {"path": "report.ledger[8].tallies.10.sum", "expected": 19, "actual": 18})

    def test_ledger_structure_awards_and_source_cards(self):
        raw = json.loads(ARCHIVE.read_text())
        original = cards("dsa34")
        edits = [
            (lambda r: r["ledger"][8]["ordered_groups"].reverse(), "report.ledger[8].ordered_groups"),
            (lambda r: r["ledger"].pop(), "report.ledger.length"),
            (lambda r: r["ledger"][0].update(qualified=[]), "report.ledger[0].qualified"),
            (lambda r: r["placements"][-1].update(mark=1), "report.placements[5].mark"),
            (lambda r: r["marks"]["10"].reverse(), "report.marks.10"),
            (lambda r: r["ledger"][0].update(next_position=True), "report.ledger[0].next_position"),
            (lambda r: r.update(event="改名"), "report.event"),
        ]
        for mutate, path in edits:
            with self.subTest(path=path):
                altered = copy.deepcopy(raw)
                mutate(altered)
                self.assertTrue(audit.audit(original, altered)["difference"]["path"].startswith(path))

    def test_malformed_input_and_unknown_bib(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.json"
            for bad in ("{", '{"ledger":[],"ledger":[]}'):
                path.write_text(bad)
                result = run_cli("dsa34", path)
                self.assertEqual((result.returncode, result.stdout), (2, ""))
            result = run_cli("dsa34", ARCHIVE, "--bib", "404")
            self.assertEqual(result.returncode, 2)
            self.assertIn("404", result.stderr)

    def test_published_single_dance_and_mean_places(self):
        for name, order in [("dme117", ["228", "366", "237", "161", "222", "211"]),
                            ("dsa07-01", ["20", "10", "60", "50", "40", "30"])]:
            data = cards(name)
            answer = audit.audit(data, score(*data))
            self.assertTrue(answer["valid"])
            self.assertEqual([r["bibs"][0] for r in answer["placements"]], order)
        data = cards("dsa36")
        answer = audit.audit(data, score(*data))
        self.assertTrue(answer["valid"])
        self.assertEqual(answer["placements"][2]["mark"], 3.5)

    def test_distinct_algorithms_across_panels(self):
        # Every 3x3 voting profile, followed by 100 larger/even panels.
        perms = itertools.permutations((1, 2, 3))
        panels = list(itertools.product(perms, repeat=3))
        rng = random.Random(117)
        for _ in range(100):
            n, j = rng.randint(2, 8), rng.randint(2, 10)
            panels.append([rng.sample(range(1, n + 1), n) for _ in range(j)])
        for panel in panels:
            judges = list(map(str, range(len(panel))))
            marks = {str(i): list(row) for i, row in enumerate(zip(*panel))}
            data = ("exercise", judges, marks)
            self.assertTrue(audit.audit(data, score(*data))["valid"], panel)
