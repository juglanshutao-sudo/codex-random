import csv
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def invoke(*args):
    return subprocess.run([sys.executable, str(ROOT / "side_index.py"), *map(str, args)], capture_output=True)


class HandoffTests(unittest.TestCase):
    def test_witness_identifies_itself_and_fixed_condition(self):
        for side in ("2A", "2B"):
            result = invoke("witness", ROOT / "examples/river.json", ROOT / "examples/river.csv", "R05", side)
            rows = list(csv.DictReader(io.StringIO(result.stdout.decode(), newline="")))
            self.assertEqual(len(rows), 7)
            self.assertTrue(all(r["record_type"] == "hypothetical_witness" for r in rows))
            self.assertTrue(all((r["fixed_entry"], r["fixed_side"]) == ("R05", side) for r in rows))
            self.assertEqual([r["candidate_status"] for r in rows].count("ambiguous"), 2)
            self.assertEqual(rows[4]["candidate_count"], "2")
            self.assertEqual(rows[0]["candidate_count"], "1")
            self.assertEqual(rows[0]["candidate_status"], "resolved")

    def test_endpoint_reports_physical_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            index = Path(directory) / "one.csv"
            index.write_text("id,local,side,title,synopsis,source\nx,10:00,,end,,card seven\n")
            result = invoke("check", ROOT / "examples/river.json", index)
            summary = result.stdout.decode()
            self.assertEqual(result.returncode, 1)
            self.assertNotIn("None", summary)
            self.assertIn("00:10:00", summary)
            self.assertIn("转录日志", summary)
            self.assertIn("卡", summary)

    def test_embedded_cr_and_lf_roundtrip_as_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            tmp = Path(directory)
            index = tmp / "entries.csv"
            with index.open("w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(("id", "local", "side", "title", "synopsis", "source"))
                writer.writerow(("q", "1:00", "1A", "有\r回车", "a\rb\nc\r\nd", "卡片"))
            m = ROOT / "examples/river.json"
            witness = invoke("witness", m, index, "q", "1A")
            self.assertEqual(witness.returncode, 0)
            checked = invoke("check", m, index, "--out", tmp / "out")
            self.assertEqual(checked.returncode, 0)
            for raw in (witness.stdout, (tmp / "out/resolved.csv").read_bytes()):
                rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8"), newline="")))
                self.assertEqual(len(rows), 1)
                self.assertEqual(rows[0]["title"], "有\r回车")
                self.assertEqual(rows[0]["synopsis"], "a\rb\nc\r\nd")
