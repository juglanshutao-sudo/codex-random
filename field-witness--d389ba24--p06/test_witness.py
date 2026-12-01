import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import shutil
import tempfile
import unittest
from demo import generate
from witness import HEADER, frames, summarize, track_transitions

HERE = Path(__file__).resolve().parent


class FieldTests(unittest.TestCase):
    def test_timestamps_and_counter(self):
        with self.assertRaisesRegex(ValueError, "timestamp"):
            list(frames(["frame:3 pts:N/A pts_time:N/A\n"]))
        with self.assertRaisesRegex(ValueError, "Non-sequential"):
            summarize([dict(index=1, pts_us=7, motion=12, order="tff")], 1000000, "tff")
        self.assertEqual((HEADER["tb"], HEADER["bt"]), ("bff", "tff"))

    def test_marker_gap_and_short_bursts(self):
        sequence = ["tff"] * 7 + ["bff"] * 4 + ["undetermined"] * 8 + ["bff"] * 6
        observed = [dict(index=i, pts_us=i*40000, motion=2, order=k) for i,k in enumerate(sequence)]
        markers = []
        self.assertEqual(list(track_transitions(observed, markers)), observed)
        self.assertEqual(len(markers), 1)
        self.assertEqual((markers[0]["last_old_frame"], markers[0]["first_new_frame"],
                          markers[0]["unresolved_frames"]), (6, 19, 12))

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
            duplicate_inputs = []
            for parent, name in (("a", "top"), ("b", "bottom")):
                (work/parent).mkdir()
                dst = work/parent/"reel.y4m"
                shutil.copyfile(work/(name + ".y4m"), dst)
                duplicate_inputs.append(dst)
            two = work/"two.json"
            subprocess.run([*cmd, "scan", *duplicate_inputs, "-o", two], capture_output=True, check=True)
            table = subprocess.check_output([*cmd, "report", two], text=True)
            rows = list(csv.DictReader(table.splitlines()))
            self.assertEqual([r["source_locator"] for r in rows], ["a/reel.y4m","b/reel.y4m"])
            self.assertEqual([r["source_id"] for r in rows], ["S0001", "S0002"])
            for row, path in zip(rows, duplicate_inputs):
                self.assertEqual(row["sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
            old = HERE / "evidence" / "fixture-report.json"
            legacy = subprocess.check_output([*cmd, "report", old], text=True)
            self.assertEqual(list(csv.DictReader(legacy.splitlines()))[0]["source_locator"], "")
            self.assertEqual(subprocess.run([*cmd,"markers",old],capture_output=True).returncode, 2)
            mixed = work/"long.json"
            subprocess.run([*cmd,"scan",work/"splice.mkv","--window","5","-o",mixed], check=True)
            changes = subprocess.check_output([*cmd, "markers", mixed], text=True)
            points = list(csv.DictReader(changes.splitlines()))
            self.assertEqual(len(points),1)
            self.assertEqual((points[0]["first_new_frame"], points[0]["first_new_us"],
                              points[0]["from"], points[0]["to"]), ("50","2000000","tff","bff"))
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
