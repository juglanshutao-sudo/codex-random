import csv
import io
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from scipy.stats import poisson

from meteor import FIELDS, analyze, render

BASE = dict(zip(FIELDS, "L PER peak 2020-01-01T23:00Z 2020-01-02T00:00Z 0 20 6.5 2 90 0".split()))


def dataset(*changes):
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=FIELDS)
    writer.writeheader()
    writer.writerows(BASE | change for change in changes)
    return output.getvalue().encode()


class Audit(unittest.TestCase):
    def test_baseline_empty_and_split(self):
        one = analyze(dataset({}))["groups"][0]
        self.assertEqual(one["zhr"], 20)
        second = dict(start_utc=BASE["end_utc"], end_utc="2020-01-02T01:00Z", count=0)
        combined = analyze(dataset(second, {}))
        self.assertEqual(combined["groups"][0]["zhr"], 10)
        self.assertEqual(combined["segments"][0]["exposure_share"], .5)
        t = "2020-01-01T23:30Z"
        split = analyze(dataset(dict(end_utc=t, count=3), dict(start_utc=t, count=17)))["groups"][0]
        for k in ("zhr", "exposure_h", "ci_low", "ci_high"):
            self.assertEqual(split[k], one[k])

    def test_real(self):
        report = analyze(Path("examples/leonids-1999.csv").read_bytes())
        self.assertEqual([round(g["zhr"]) for g in report["groups"]], [2146, 204, 1304, 200])

    def test_factors(self):
        report = analyze(dataset(dict(break_min=30, blocked=.25, lm=5.5, altitude_deg=30, count=3)))
        self.assertAlmostEqual(report["groups"][0]["exposure_h"], .5 * .75 * .5 * .5)
        self.assertAlmostEqual(report["groups"][0]["zhr"], 32)
        zero = analyze(dataset(dict(count=0, altitude_deg=15)))["groups"][0]
        self.assertIn("altitude_below_20_deg", zero["flags"])
        self.assertAlmostEqual(zero["ci_high"] * zero["exposure_h"], -math.log(.025))

    def test_count_tails(self):
        for n in (0, 1, 2, 70, 50000):
            for level in (.68, .95, .999):
                with self.subTest(n=n, level=level):
                    g = analyze(dataset(dict(count=n)), level)["groups"][0]
                    self.assertAlmostEqual(poisson.cdf(n, g["ci_high"]), (1-level)/2)
                    if n:
                        self.assertAlmostEqual(poisson.sf(n-1, g["ci_low"]), (1-level)/2)
                    else:
                        self.assertEqual(g["ci_low"], 0)

    def test_distinct_groups(self):
        self.assertEqual(len(analyze(dataset({}, dict(observer="other"), dict(shower="GEM")))["groups"]), 3)
        with self.assertRaisesRegex(ValueError, "overlap"):
            analyze(dataset({}, dict(period="next")))

    def test_invalid(self):
        for change in [dict(count="-1"), dict(count="1.5"), dict(end_utc=BASE["start_utc"]),
                       dict(start_utc="2020-01-01T23:00"), dict(start_utc="2020-02-31T23:00Z"),
                       dict(break_min=60), dict(break_min=-2), dict(blocked=1), dict(blocked=-1),
                       dict(altitude_deg=0), dict(altitude_deg=91), dict(lm="nan"),
                       dict(r="inf"), dict(r=.5), dict(count=""), dict(lm=10000)]:
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "line 2"):
                analyze(dataset(change))
        for level in (-1, 0, 1, float("nan")):
            with self.assertRaisesRegex(ValueError, "confidence"):
                analyze(dataset({}), level)
        for raw in (dataset(), b"count,count\n0,0", b"x\n2", dataset({}).rstrip()+b",extra"):
            with self.assertRaises(ValueError):
                analyze(raw)

    def test_machine_exports(self):
        report = analyze(Path("examples/midnight.csv").read_bytes())
        self.assertAlmostEqual(sum(s["exposure_share"] for s in report["segments"]), 1)
        self.assertEqual(json.loads(render(report, "json")), report)
        for kind in ("segments", "groups"):
            rows = list(csv.DictReader(io.StringIO(render(report, kind))))
            self.assertEqual(len(rows), len(report[kind]))
            self.assertEqual(rows[0]["input_sha256"], report["input_sha256"])

    def test_atomic_cli(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            input_file, result = root / "in.csv", root / "report.json"
            input_file.write_bytes(dataset({}))
            cmd = [sys.executable, "-B", "meteor.py", str(input_file), "--format", "json", "--out"]
            subprocess.run(cmd+[str(result)], check=True)
            saved = result.read_bytes()
            self.assertEqual(json.loads(saved)["groups"][0]["zhr"], 20)
            input_file.write_bytes(dataset(dict(count="bad")))
            failed = subprocess.run(cmd+[str(result)], capture_output=True)
            self.assertEqual(failed.returncode, 2)
            self.assertIn(b"line 2", failed.stderr)
            self.assertEqual(result.read_bytes(), saved)
            alias = root / "alias.csv"
            os.symlink(input_file, alias)
            self.assertEqual(subprocess.run(cmd+[str(alias)], capture_output=True).returncode, 2)
            self.assertEqual(input_file.read_bytes(), dataset(dict(count="bad")))


if __name__ == "__main__":
    unittest.main()
