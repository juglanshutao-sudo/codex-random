import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]


class CLITests(unittest.TestCase):
    def cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "wedge.py"), *map(str, args)],
                              capture_output=True, text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})

    def launch(self, source, dest):
        return self.cli("analyze", source, "--name", "D & H", "--base", ".1",
                        "--base-source", "lowest sample", "--scale", "relative", "--target",
                        "0", ".1", "1.3", "--gradient", ".1", ".8", "--out", dest)

    def test_measurements_reopen_without_source_and_export_again(self):
        with tempfile.TemporaryDirectory() as scratch:
            scratch = Path(scratch)
            src, out, copy = (scratch / name for name in ("strip.csv", "out", "copy"))
            src.write_bytes((ROOT / "samples/delta100-6min.csv").read_bytes())
            first = self.launch(src, out)
            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertNotEqual(self.launch(src, out).returncode, 0)
            src.unlink()
            resumed = self.cli("reopen", out / "session.json", "--out", copy)
            self.assertEqual(resumed.returncode, 0, resumed.stderr)
            self.assertEqual(first.stdout, resumed.stdout)
            for name in ("session.json", "curve.svg", "report.md"):
                self.assertEqual((out / name).read_bytes(), (copy / name).read_bytes())
            book = json.loads((copy / "session.json").read_text())
            res = book["result"]
            self.assertEqual(res["targets"][0]["logH_ranges"], [["0", "0.3"]])
            # Independent hand interpolation on the source column.
            self.assertAlmostEqual(float(res["targets"][1]["logH_ranges"][0][0]), .9 + .15 / 7)
            self.assertAlmostEqual(float(res["gradient"]["value"]), .7 / (2.26875 - (.9 + .15 / 7)))
            self.assertEqual(res["targets"][2]["status"], "out_of_range")
            tree = ET.parse(copy / "curve.svg")
            ns = {"s": "http://www.w3.org/2000/svg"}
            self.assertEqual(len(tree.findall(".//s:polyline", ns)[0].get("points").split()), 21)
            self.assertIn("raw", res["curve"][0])

    def test_corrupt_session_and_malformed_csv_fail_cleanly(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            dest = tmp / "out"
            bad = tmp / "bad.csv"
            for raw in ("step,logH,density\na,0,.2\nb,1,1e99999999\n",
                        'step,logH,density\na,0,".2', "step,density\na,.2"):
                bad.write_text(raw)
                proc = self.launch(bad, dest)
                self.assertEqual(proc.returncode, 2)
                self.assertNotIn("Traceback", proc.stderr)
                self.assertFalse(dest.exists())
            self.assertEqual(self.launch(ROOT / "samples/delta100-6min.csv", dest).returncode, 0)
            original = (dest / "session.json").read_text()
            for key, value in (("sha256", "wrong"), ("result", {}), ("schema", 2)):
                book = json.loads(original)
                book[key] = value
                bad.write_text(json.dumps(book))
                self.assertEqual(self.cli("reopen", bad).returncode, 2)
