import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from demo import generate
from witness import HEADER, frames, summarize

HERE = Path(__file__).resolve().parent


class FieldTests(unittest.TestCase):
    def test_timestamps_and_counter(self):
        with self.assertRaisesRegex(ValueError, "timestamp"):
            list(frames(["frame:3 pts:N/A pts_time:N/A\n"]))
        with self.assertRaisesRegex(ValueError, "Non-sequential"):
            summarize([dict(index=1, pts_us=7, motion=12, order="tff")], 1000000, "tff")
        self.assertEqual((HEADER["tb"], HEADER["bt"]), ("bff", "tff"))

    def test_evidence_workflow(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp) / "rushes"
            generate(work)
            output = work / "report.json"
            snapshot = output.read_bytes()
            source = {s["source_name"]: s for s in json.loads(snapshot)["sources"]}
            self.assertEqual(source["splice.mkv"]["observed_orders"], ["bff", "tff"])
            self.assertEqual([w["observed"] for w in source["splice.mkv"]["windows"]], ["tff", "tff", "bff", "bff"])
            for name, label in [("top", "tff"), ("bottom", "bff"), ("smooth", "progressive"), ("still", "insufficient")]:
                self.assertEqual([w["observed"] for w in source[name+".y4m"]["windows"]], [label, label])
            self.assertEqual({w["assessment"] for w in source["splice.mkv"]["windows"]}, {"review-conflict"})
            cmd = [sys.executable, HERE / "witness.py"]
            report = subprocess.run([*cmd, "report", output, "--review-only"], capture_output=True, text=True, check=True)
            self.assertEqual(len(report.stdout.splitlines()), 7)
            self.assertNotIn("smooth.y4m", report.stdout)
            refused = subprocess.run([*cmd, "scan", work/"still.y4m", "-o", output], capture_output=True)
            self.assertEqual(refused.returncode, 2)
            self.assertEqual(output.read_bytes(), snapshot)
            bad = work / "bad.mkv"
            bad.write_text("broken")
            result = subprocess.run([*cmd, "scan", work/"top.y4m", bad, "-o", work/"bad.json"], capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertFalse((work/"bad.json").exists())


if __name__ == "__main__":
    unittest.main()
