import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "samples/cmr10.tfm"


def cli(*args):
    return subprocess.run([sys.executable, str(ROOT / "tfmpairs.py"), *map(str, args)],
                          capture_output=True, text=True)


class Audit(unittest.TestCase):
    def trace(self, left, right):
        proc = cli("trace", SAMPLE, left, right, "--json")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout)

    def test_first_match_and_exact_widths(self):
        report = self.trace("k", "a")
        self.assertEqual(report["rule"]["kern_raw"], -58254)
        self.assertEqual(report["steps"][-1]["pc"], 25)
        report = self.trace("A", "V")
        self.assertEqual(report["left_width_raw"], 786434)
        self.assertEqual(report["rule"]["kern_raw"], -116509)
        self.assertEqual(report["steps"][-1]["offset"], 1212)

    def test_ligature_byte_slot_and_no_rule(self):
        report = self.trace("0x66", "105")
        self.assertEqual(report["rule"]["operation"], "LIG")
        self.assertEqual(report["rule"]["replacement"], 12)
        self.assertIsNone(self.trace("A", "A")["rule"])
        self.assertIsNone(self.trace("boundary", "A")["rule"])

    def test_csv_is_effective_inventory(self):
        proc = cli("pairs", SAMPLE)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        rows = list(csv.DictReader(io.StringIO(proc.stdout)))
        self.assertEqual(len(rows), 192)
        self.assertEqual(len({(r['left'], r['right']) for r in rows}), len(rows))
        self.assertEqual(next(r['kern_raw'] for r in rows if (r['left'],r['right'])==('107','97')), '-58254')

    def test_error_offset(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "broken.tfm"
            data = bytearray(SAMPLE.read_bytes())
            data[1215] = 253
            path.write_bytes(data)
            result = cli("pairs", path)
            self.assertEqual(result.returncode, 2)
            self.assertIn("lig_kern[84]", result.stderr)
            self.assertIn("1212", result.stderr)
            self.assertFalse(result.stdout)
        self.assertEqual(cli("trace", SAMPLE, 999, 65).returncode, 2)
        self.assertEqual(cli("trace", SAMPLE, 255, 65).returncode, 2)
