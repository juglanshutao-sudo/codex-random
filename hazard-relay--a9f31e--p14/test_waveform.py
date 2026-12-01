import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from waveform import differences, measure, read_vcd, select

BASE = Path(__file__).resolve().parent


def run_cli(*args):
    return subprocess.run([sys.executable, "-B", *map(str, args)],
                          capture_output=True, text=True)


class DiagnosticTests(unittest.TestCase):
    def test_default_and_retimed_vcd(self):
        a = read_vcd(BASE / "evidence/reconvergent.vcd")
        self.assertEqual((a.end, differences(a, "out_t", "out_i")), (26, [(14, 16)]))
        b = read_vcd(BASE / "evidence/retimed.vcd")
        self.assertEqual(select(b, None), ["out_t", "out_i"])
        self.assertEqual(b.end, 28)
        self.assertEqual(differences(b, "out_t", "out_i"), [])
        self.assertEqual(b.signals["out_i"], [(0, 1), (14, 0), (18, 1)])
        with self.assertRaisesRegex(ValueError, "unknown VCD wire"):
            select(b, ["fast"])

    def test_late_stimulus_custom_names_and_trailing_difference(self):
        raw = dict(inputs={"source": 1}, gates=[{"out": "after", "op": "BUF",
                   "in": ["source"], "mode": "transport", "delay": 13}],
                   stimulus=[{"at": 210, "set": {"source": 0}}])
        with tempfile.TemporaryDirectory() as d:
            src, path = Path(d)/"net", Path(d)/"result.vcd"
            src.write_text(json.dumps(raw))
            run = run_cli(BASE / "hazard.py", src, "--vcd", path)
            self.assertEqual(run.returncode, 0, run.stderr)
            wave = read_vcd(path)
            self.assertEqual(wave.end, 224)
            self.assertEqual(differences(wave, "source", "after"), [(210, 223)])
            raw["gates"][0]["op"] = "NOT"
            src.write_text(json.dumps(raw))
            self.assertEqual(run_cli(BASE / "hazard.py", src, "--vcd", path).returncode, 0)
            wave = read_vcd(path)
            self.assertEqual(differences(wave, "source", "after"), [(0, 210), (223, 224)])



class CursorTests(unittest.TestCase):
    def test_all_integral_cursor_pairs_against_direct_samples(self):
        wave = read_vcd(BASE / "evidence/reconvergent.vcd")
        samples = [int(not 14 <= t < 16) for t in range(27)]
        for left in range(27):
            for right in range(left, 27):
                records = measure(wave, ["out_t"], [left, right])["signals"]["out_t"]
                self.assertEqual(records["closed_pulses"], [dict(level=0, start_ns=14, end_ns=16, width_ns=2)])
                window = samples[left:right]
                transitions = sum(samples[t] != samples[t-1] for t in range(left+1, right+1))
                self.assertEqual(records["cursors"], dict(start_value=samples[left], end_value=samples[right],
                                 transitions=transitions, high_ns=window.count(1), low_ns=window.count(0)))
        self.assertEqual(measure(wave, ["out_i"])["signals"]["out_i"]["closed_pulses"], [])

    def test_closed_pulses_have_two_observed_edges(self):
        with tempfile.TemporaryDirectory() as d:
            raw = dict(inputs={"a": 1}, gates=[],
                       stimulus=[{"at": t, "set": {"a": v}} for t, v in [(3, 0), (5, 1), (9, 0), (15, 1)]])
            src, path = Path(d)/"src", Path(d)/"trace.vcd"
            src.write_text(json.dumps(raw))
            self.assertEqual(run_cli(BASE/"hazard.py", src, "--vcd", path).returncode, 0)
            cp = run_cli(BASE/"waveform.py", path, "--signals", "a", "--between", 0, 16)
            self.assertEqual(cp.returncode, 0, cp.stderr)
            row = json.loads(cp.stdout)["signals"]["a"]
            self.assertEqual([(p["width_ns"], p["level"]) for p in row["closed_pulses"]], [(2,0),(4,1),(6,0)])
            self.assertEqual(row["cursors"]["high_ns"], 8)
            for opts in [("--between", -1, 0), ("--between", 0, 17), ("--between", 5, 3),
                         ("--signals", "unknown")]:
                res = run_cli(BASE/"waveform.py", path, *opts)
                self.assertEqual(res.returncode, 2, opts)
                self.assertNotIn("Traceback", res.stderr)

    def test_invalid_waveform(self):
        original = (BASE / "evidence/retimed.vcd").read_text()
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"invalid.vcd"
            for bad in [original.replace("1 ns", "10 ns"), original.replace("#18", "#10"),
                        original.replace("0v1", "xv1"), original.replace("1v0\n", "", 1)]:
                path.write_text(bad)
                with self.assertRaises(ValueError):
                    read_vcd(path)


if __name__ == "__main__":
    unittest.main()
