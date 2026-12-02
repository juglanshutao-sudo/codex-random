import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "examples/event.json"
CSV = ROOT / "examples/punches.csv"


def cli(*args, plan=PLAN, csv=CSV):
    return subprocess.run([sys.executable, str(ROOT / "verdict.py"), str(plan), str(csv), *args],
                          capture_output=True, text=True)


class CliTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        command = cli("--json")
        assert command.returncode == 0, command.stderr
        cls.runs = {r["run"]: r for r in json.loads(command.stdout)["runs"]}

    def test_public_examples(self):
        extra, wrong = self.runs["EXTRA"], self.runs["ORDER"]
        self.assertEqual(extra["decision"], "assigned_sequence_complete")
        self.assertEqual(extra["routes"]["教学线"]["witness"]["extras"][0]["code"], "65")
        self.assertEqual(wrong["decision"], "assigned_sequence_incomplete")
        route = wrong["routes"]["教学线"]
        self.assertEqual(route["explanation_count"], "2")
        missed = [v for v in route["witness"]["visits"] if v["punch"] is None]
        self.assertIsNone(missed[0]["same_code_rows"][0]["used_at"])

    def test_revisit_and_midnight(self):
        run = self.runs["RETURN"]
        route = run["routes"]["环线"]
        self.assertEqual(route["missing"], 1)
        self.assertEqual(route["witness"]["visits"][2]["same_code_rows"][0]["used_at"], 1)
        repaired = self.runs["REPAIR"]
        self.assertEqual(repaired["decision"], "assigned_sequence_complete")
        self.assertNotEqual(repaired["punches"][0]["time"][:10], repaired["punches"][-1]["time"][:10])

    def test_witness_navigation(self):
        first = self.runs["DOUBLE"]["routes"]["环线"]
        command = cli("--run", "DOUBLE", "--route", "环线", "--witness", "2", "--json")
        self.assertEqual(command.returncode, 0, command.stderr)
        second = json.loads(command.stdout)["runs"][0]["routes"]["环线"]
        self.assertEqual(first["explanation_count"], "2")
        self.assertNotEqual(first["witness"]["extras"], second["witness"]["extras"])
        for candidate in (first, second):
            matched = [p["punch"]["line"] for p in candidate["witness"]["visits"]]
            self.assertEqual(sorted(set(matched)), matched)

    def test_forks_and_assignment(self):
        self.assertEqual(self.runs["FORK"]["complete_routes"], ["A", "B"])
        self.assertEqual(self.runs["GAP"]["fewest_missing_routes"], ["A", "B"])
        self.assertEqual(self.runs["GAP"]["complete_routes"], [])
        self.assertEqual(self.runs["FORK"]["decision"], "allocation_review")
        known = self.runs["WRONGLINE"]
        self.assertEqual(known["decision"], "assigned_sequence_incomplete")
        self.assertEqual(known["complete_routes"], ["B"])
        self.assertEqual(known["assigned"], "A")

    def test_spare_and_coverage(self):
        spare = self.runs["SPARE"]["routes"]["替代线"]["witness"]["visits"][1]
        self.assertEqual(spare["punch"]["code"], "145")
        self.assertIn("R17", spare["reason"])
        self.assertEqual(self.runs["FILTERED"]["decision"], "source_incomplete")

    def test_bad_input(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input.csv"
            source = CSV.read_text()
            for original, changed, message in [
                ("EXTRA,5001", "EXTRA,5000", "卡号与"),
                ("2026-04-18T17:33", "2026-04-18T17:00", "时间倒退"),
                ("run,card,code,time", "card,code,time", "表头"),
                ("EXTRA,5001", "UNKNOWN,5001", "找不到卡次"),
            ]:
                path.write_text(source.replace(original, changed, 1))
                proc = cli(csv=path)
                self.assertEqual(proc.returncode, 2, proc.stderr)
                self.assertIn(message, proc.stderr)
                self.assertEqual(proc.stdout, "")

    def test_empty_run_requests_source(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "empty.csv"
            path.write_text("run,card,code,time\n")
            proc = cli("--run", "ORDER", "--json", csv=path)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            run = json.loads(proc.stdout)["runs"][0]
            self.assertEqual(run["decision"], "no_punch_evidence")
            self.assertEqual(run["routes"]["教学线"]["explanation_count"], "1")
            self.assertEqual(run["routes"]["教学线"]["missing"], 3)

    def test_rank_out_of_bounds(self):
        proc = cli("--run", "ORDER", "--route", "教学线", "--witness", "3")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("1..2", proc.stderr)
