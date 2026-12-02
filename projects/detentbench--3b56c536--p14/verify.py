"""Offline acceptance tests. The independent oracle models A/B as a truth table."""
import csv
import io
import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import detentbench as db

ROOT = Path(__file__).resolve().parent
FORWARD = {(0b00, 0b01), (0b01, 0b11), (0b11, 0b10), (0b10, 0b00)}


def hand_decode(levels):
    position = diagonals = 0
    for left, right in zip(levels, levels[1:]):
        position += ((left, right) in FORWARD) - ((right, left) in FORWARD)
        diagonals += left ^ right == 3
    return position, diagonals


def cli(*args, ok=True):
    result = subprocess.run([sys.executable, "-B", str(ROOT / "detentbench.py"), *map(str, args)],
                            cwd=ROOT, capture_output=True, text=True, timeout=8)
    if (result.returncode == 0) != ok:
        raise AssertionError(f"{result.returncode}: {result.stdout} {result.stderr}")
    return result.stdout if ok else result.stderr


class Verify(unittest.TestCase):
    def test_gray_cycle_reversal_invalid_and_partial(self):
        for levels, expected in [([0, 1, 3, 2, 0], (4, 0)), ([0, 2, 3, 1, 0], (-4, 0)),
                                 ([0, 1, 0], (0, 0)), ([0, 3, 2], (1, 1)), ([2, 2], (0, 0))]:
            events = [db.Event(t, value, None) for t, value in enumerate(levels)]
            run = db.analyze(events, 1, 0, 4)
            self.assertEqual((run["observed_edges"], run["sample_diagonals"]), expected)
        cap = json.loads(cli("capture", "examples/partial_reversal.csv", "--periods", "10", "--json"))
        self.assertEqual(cap["runs"][0]["observed_detents"], {"whole": 0, "residual_edges": 3})
        for resolution in (2, 4):
            for sign in (1, -1):
                result = json.loads(cli("synth", f"--moves={sign * 3}", "--units", "edges",
                                        "--resolution", resolution, "--periods", "100", "--json"))
                parts = result["runs"][0]["observed_detents"]
                self.assertEqual(parts["whole"], sign * (3 // resolution))
                self.assertEqual(parts["residual_edges"], sign * (3 % resolution))
            run = json.loads(cli("synth", "--resolution", resolution, "--periods", "100", "--json"))["runs"][0]
            self.assertEqual(run["truth_edges"], 2 * resolution)

    def test_all_256_traces_seven_schedules(self):
        # Every 4-state string includes all starting levels, stutters, and diagonals.
        times = (0, 2, 5, 9)
        for levels in itertools.product(range(4), repeat=4):
            events = [db.Event(t, level, None) for t, level in zip(times, levels)]
            for period, phase in ((1, 0), (2, 0), (3, 1), (5, 0), (5, 4), (10, 0), (10, 3)):
                rows = []
                run = db.analyze(events, period, phase, 4, rows.append)
                # Derive tick times independently as a filtered integer timeline.
                ticks = [0] + [us for us in range(1, times[-1] + period + 1)
                               if us % period == phase]
                ticks = ticks[:next(i for i, t in enumerate(ticks) if t >= times[-1]) + 1]
                self.assertEqual([row.time_us for row in rows], ticks)
                read = []
                expected_first = {}
                for i, us in enumerate(ticks):
                    prefix = [v for t, v in zip(times, levels) if t <= us]
                    read.append(prefix[-1])
                    direct, _ = hand_decode(prefix)
                    observed, bad = hand_decode(read)
                    self.assertEqual((rows[i].reference_edges, rows[i].observed_edges), (direct, observed))
                    self.assertEqual(rows[i].truth_edges, None)
                    if direct != observed:
                        expected_first.setdefault("reference_gap", us)
                    if i and read[i-1] ^ read[i] == 3:
                        expected_first.setdefault("diagonal", us)
                    changes = sum(a != b and rows[i].previous_us < t <= us
                                  for a, b, t in zip(levels, levels[1:], times[1:]))
                    self.assertEqual(rows[i].source_changes, changes)
                    if changes > 1:
                        expected_first.setdefault("collapsed", us)
                self.assertEqual(run["reference_diagonals"], hand_decode(levels)[1])
                self.assertEqual(run["sample_diagonals"], bad)
                self.assertEqual({k: v["time_us"] for k, v in run["first"].items()}, expected_first)

    def test_interrupt_blackouts(self):
        report = json.loads(cli("synth", "--moves", "2", "--edge-us", "100",
                                "--blackout", "100:500", "--json"))
        irq = report["interrupt"]
        self.assertEqual((irq["observed_edges"], irq["reference_edges"]), (4, 8))
        self.assertEqual(irq["coalesced_changes"], 4)
        self.assertEqual(irq["windows"][0]["changes"], 5)
        clear = json.loads(cli("synth", "--moves", "2", "--blackout", "20:30", "--json"))
        self.assertEqual(clear["interrupt"]["observed_edges"], 8)
        for levels in itertools.product(range(4), repeat=4):
            events = [db.Event(t, v, None) for t, v in zip((0, 2, 5, 9), levels)]
            for lo, hi in [(0, 2), (1, 5), (2, 9), (4, 11), (10, 15)]:
                observed = [levels[0]]
                pending = []
                for prev, event in zip(events, events[1:]):
                    if prev.level == event.level:
                        continue
                    if lo <= event.us <= hi:
                        pending.append(event.level)
                    else:
                        if pending and event.us > hi:
                            observed.append(pending[-1])
                            pending.clear()
                        observed.append(event.level)
                if pending:
                    observed.append(pending[-1])
                irq = db.interrupt_run(events, [(lo, hi)])
                self.assertEqual(irq["observed_edges"], hand_decode(observed)[0])
                self.assertEqual(irq["reference_edges"], hand_decode(levels)[0])
        for bad in [["--blackout","50:50"], ["--blackout","50:100","--blackout","70:90"]]:
            self.assertTrue(cli("synth", *bad, ok=False))

    def test_probe_and_complete_source_roundtrip(self):
        v0 = subprocess.check_output([sys.executable, "-B", str(ROOT / "evidence/v0_probe.py")])
        self.assertEqual(v0, (ROOT / "evidence/v0.csv").read_bytes())
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "generated.csv"
            samples = Path(temp) / "sample.csv"
            report = json.loads(cli("synth", "--trace-out", source, "--samples-out", samples, "--json"))
            self.assertEqual(source.read_bytes(), (ROOT / "examples/three_forward_one_back.csv").read_bytes())
            self.assertEqual(samples.read_bytes(), (ROOT / "evidence/reversal_samples.csv").read_bytes())
            measured = json.loads(cli("capture", source, "--json"))
            alias = report["runs"][-1]
            self.assertEqual([alias[k] for k in ("observed_edges", "truth_minus_observed_edges",
                                                  "sample_diagonals", "collapsed_intervals")], [0, 8, 0, 4])
            for syn, cap in zip(report["runs"], measured["runs"]):
                self.assertIsNone(cap["truth_minus_observed_edges"])
                for key in ("observed_edges", "reference_minus_observed_edges", "sample_diagonals"):
                    self.assertEqual(syn[key], cap[key])
            with samples.open() as f:
                app_rows = list(csv.DictReader(f))
            raw = list(csv.DictReader(io.StringIO(v0.decode())))
            self.assertEqual(len(raw), len(app_rows))
            for expected, actual in zip(raw, app_rows):
                self.assertEqual([expected[k] for k in ("poll_us", "time_us", "AB", "truth_edges", "read_edges")],
                                 [actual[k] for k in ("period_us", "time_us", "ab", "truth_edges", "observed_edges")])
            self.assertEqual(cli("synth"), (ROOT / "evidence/reversal.txt").read_text())

    def test_chatter_and_ambiguous_capture(self):
        with tempfile.TemporaryDirectory() as temp:
            samples = Path(temp) / "chatter.csv"
            source = Path(temp) / "capture.csv"
            result = cli("synth", "--moves=+1,-2", "--edge-us", 100, "--bounce-us", 15,
                         "--phase-us", 10, "--periods", "25,70,115", "--trace-out", source,
                         "--samples-out", samples)
            self.assertEqual(result, (ROOT / "evidence/bounce.txt").read_text())
            self.assertEqual(source.read_bytes(), (ROOT / "examples/chattering_return.csv").read_bytes())
            self.assertEqual(samples.read_bytes(), (ROOT / "evidence/bounce_samples.csv").read_bytes())
        report = cli("capture", "examples/capture_diagonal.csv", "--periods", "5,50", "--json")
        self.assertEqual(report, (ROOT / "evidence/capture_report.json").read_text())
        run = json.loads(report)["runs"][0]
        self.assertEqual(run["reference_diagonals"], 1)
        self.assertEqual(run["sample_diagonals"], 1)
        self.assertIsNone(run["truth_edges"])
        self.assertNotIn("truth_gap", run["first"])

    def test_file_and_argument_errors(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "capture.csv"
            for content, message in [
                ("time_us,A,B\n", "initial"), ("time_us,A,B\n1,0,0\n", "initial"),
                ("time_us,A,B\n0,0,2\n", "0 or 1"), ("us,A,B\n0,0,0\n", "header"),
                ("time_us,A,B\n0,0,0\n0,1,0\n", "increase"),
                ("time_us,A,B\n0,0,0\n3,1,0\n2,1,1\n", "increase"),
                ("time_us,A,B\n0.1,0,1\n", "integer"), ("time_us,A,B\n0,0\n", "integer"),
            ]:
                path.write_text(content)
                self.assertIn(message, cli("capture", path, ok=False))
            path.write_text("time_us,A,B\n0,1,0\n")
            run = json.loads(cli("capture", path, "--json"))["runs"][0]
            self.assertEqual((run["samples"], run["last_sample_us"]), (1, 0))
            self.assertIn("distinct paths", cli("capture", path, "--samples-out", path, ok=False))
            other = Path(temp) / "new.csv"
            cli("synth", "--samples-out", other, "--trace-out", path, ok=False)
            self.assertFalse(other.exists())
            self.assertEqual(path.read_text(), "time_us,A,B\n0,1,0\n")
        for args in (["--periods", "0"], ["--periods", "3", "--phase-us", "3"], ["--edge-us", "0"],
                     ["--resolution", "3"], ["--moves", "1,"], ["--edge-us", "10", "--bounce-us", "5"]):
            self.assertTrue(cli("synth", *args, ok=False))


if __name__ == "__main__":
    unittest.main(verbosity=2)
