import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def call(path, command, value):
    args = [sys.executable, "-B", str(ROOT / "station.py"), str(path), command, "--", value]
    result = subprocess.run(args, capture_output=True, text=True)
    if result.returncode:
        raise AssertionError(result.stderr)
    return json.loads(result.stdout)["results"]


class LargeLabels(unittest.TestCase):
    def test_signed_endpoints_and_bk_roundtrip_through_cli(self):
        # Source accepted as 15 digits. Propagation across the boundary gains a digit.
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "route.json"
            for interval in [100, 1000]:
                for sign, direction in [("", "inc"), ("-", "dec")]:
                    canonical = sign + str(10**15 // interval) + "+" + ("0" * len(str(interval - 1)))
                    route = dict(name="threshold", unit="ft", interval=interval,
                                 start=sign + "999999999999999", direction=direction, length="2",
                                 equations=[dict(raw="1", back=canonical, ahead=canonical, direction=direction)])
                    path.write_text(json.dumps(route))
                    for raw in ["0", "1", "2"]:
                        with self.subTest(interval=interval, direction=direction, raw=raw):
                            output = call(path, "forward", raw)
                            for w in output:
                                again = call(path, "inverse", w["station"])
                                self.assertEqual({r["raw"] for r in again}, {raw})
                            if raw == "1":
                                self.assertEqual([r["side"] for r in output], ["BK", "AH"])
                                self.assertEqual(output[0]["station"], canonical)

    def test_range_cutoff_checked_before_processing(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "overflow.json"
            for sign, direction in [("", "inc"), ("-", "dec")]:
                path.write_text(json.dumps(dict(name="limit", unit="ft", interval=100, length="1",
                    start=sign + "9999999999999999+99.999999", direction=direction, equations=[])))
                result = subprocess.run([sys.executable, "-B", str(ROOT/"station.py"), str(path), "inspect"],
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, 2)
                self.assertIn("16-digit station block", result.stderr)
