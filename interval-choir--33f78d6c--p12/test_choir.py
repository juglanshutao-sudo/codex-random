import copy
import json
import random
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from choir import InputError, report, windows

ROOT = Path(__file__).resolve().parent
BASE = datetime(2026, 1, 1, tzinfo=timezone.utc)


def example(name):
    return json.loads((ROOT / "examples" / name).read_text())


def at(minute):
    return BASE + timedelta(minutes=minute)


def enumerate_windows(occupancy, q, minimum, fixed):
    """Examine every integer-minute span; discard all properly contained spans."""
    qualified = {}
    for start in range(len(occupancy)):
        for end in range(start + minimum, len(occupancy) + 1):
            cells = occupancy[start:end]
            common = set.intersection(*cells)
            valid = len(common) >= q if fixed else min(map(len, cells)) >= q
            if valid:
                qualified[start, end] = sorted(common)
    answer = []
    for (s, e), names in qualified.items():
        if any(left <= s and right >= e and (s, e) != (left, right) for left, right in qualified):
            continue
        answer.append((at(s), at(e), names) if fixed else (at(s), at(e)))
    return answer


class ChoirTests(unittest.TestCase):
    def test_minute_oracle(self):
        rng = random.Random(12810)
        for case in range(300):
            records = {}
            occ = [set() for _ in range(14)]
            for name in ("A", "B", "C", "D"):
                records[name] = []
                for _ in range(rng.randrange(7)):
                    start, end = sorted(rng.sample(range(15), 2))
                    records[name].append((at(start), at(end)))
                    for cell in occ[start:end]:
                        cell.add(name)
            q = rng.randrange(1, 6)
            minimum = rng.randrange(1, 9)
            with self.subTest(case=case, q=q, minimum=minimum):
                segments, relay, fixed = windows(records, q, minimum * 60)
                actual = [set() for _ in occ]
                for start, end, names in segments:
                    for i in range(len(occ)):
                        if start <= at(i) < end:
                            actual[i] = set(names)
                self.assertEqual(actual, occ)
                self.assertEqual(relay, enumerate_windows(occ, q, minimum, False))
                self.assertEqual(fixed, enumerate_windows(occ, q, minimum, True))

    def test_fold_and_switching_members(self):
        result = report(example("fall.json"))
        self.assertEqual([r["seconds"] for r in result["quorum_windows"]], [9000])
        self.assertEqual([(r["seconds"], r["members"]) for r in result["fixed_windows"]],
                         [(4500, ["Ana", "Bea"]), (4500, ["Ana", "Chen"])])
        self.assertEqual(result, example("fall.report.json"))

    def test_gap_and_actual_spring_hour(self):
        with self.assertRaisesRegex(InputError, r"availability\[0\].start: .*does not exist"):
            report(example("gap.json"))
        self.assertEqual(report(example("spring.json"))["fixed_windows"][0]["seconds"], 3600)

    def test_half_hour_fold(self):
        data = example("gap.json")
        data["availability"][0].update(zone="Australia/Lord_Howe", start="2026-04-05T01:45", start_fold=0,
                                      end="2026-04-05T01:45", end_fold=1)
        self.assertEqual(report(data)["fixed_windows"][0]["seconds"], 1800)

    def test_ambiguous_bad_or_inverted_endpoints(self):
        data = example("fall.json")
        del data["availability"][0]["end_fold"]
        with self.assertRaisesRegex(InputError, "occurs twice"):
            report(data)
        for field, value, error in [("end_fold", True, "valid choices"), ("zone", "../foo", "unknown IANA"),
                                    ("start_fold", 1, "valid choices"), ("end", "2026-11-01T00:29", "follow start"),
                                    ("person", "Ana\n", "printable"), ("start", "Sun 11", "expected local")]:
            bad = copy.deepcopy(data)
            bad["availability"][0][field] = value
            with self.subTest(field=field), self.assertRaisesRegex(InputError, error):
                report(bad)

    def test_empty_impossible_and_bad_quorum(self):
        data = example("spring.json")
        data["quorum"] = 3
        self.assertFalse(report(data)["fixed_windows"])
        data["availability"] = []
        self.assertFalse(report(data)["segments"])
        for q in (True, 0, -1, 1.5):
            with self.assertRaisesRegex(InputError, "quorum"):
                report(dict(data, quorum=q))

    def test_cli_roundtrip_and_atomic_errors(self):
        def run(*args):
            return subprocess.run([sys.executable, ROOT / "choir.py", *args], capture_output=True, text=True)
        with tempfile.TemporaryDirectory(dir=ROOT) as directory:
            out = Path(directory) / "report.json"
            schedule = ROOT / "examples" / "fall.json"
            ok = run(schedule, "--format", "json", "-o", out)
            self.assertEqual(ok.returncode, 0, ok.stderr)
            self.assertEqual(json.loads(out.read_text()), report(example("fall.json")))
            saved = out.read_bytes()
            bad = run(ROOT / "examples" / "gap.json", "-o", out)
            self.assertEqual(bad.returncode, 2)
            self.assertIn("does not exist", bad.stderr)
            self.assertEqual(out.read_bytes(), saved)
            alias = Path(directory) / "alias"
            alias.symlink_to(schedule)
            self.assertIn("different", run(schedule, "-o", alias).stderr)
            duplicate = Path(directory) / "bad.json"
            duplicate.write_text('{"quorum":1,"quorum":2}')
            self.assertIn("duplicate", run(duplicate).stderr)


if __name__ == "__main__":
    unittest.main()
