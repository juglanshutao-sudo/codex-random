import csv
import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from fractions import Fraction as F
from itertools import product
from math import prod
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from alarm import Rule, frontier, metrics, prepare, propagate, read_design, trace

CONFIG = ROOT / "examples" / "shift.json"


def exhaustive(rule, ps):
    """Read symbols directly. A CUSUM crosses iff a suffix sum reaches h."""
    output = [F(0)] * (len(ps) + 1)
    for bits in product((0, 1), repeat=len(ps)):
        stop = 0
        for end in range(1, len(bits) + 1):
            if rule.family == "run":
                hit = end >= rule.threshold and all(bits[end-rule.threshold:end])
            else:
                hit = any(sum(rule.up if bit else -rule.down for bit in bits[k:end])
                          >= rule.threshold for k in range(end))
            if hit:
                stop = end
                break
        output[stop] += prod(p if value else 1-p for p, value in zip(ps, bits))
    return output


class AlarmTests(unittest.TestCase):
    def test_exact_enumeration(self):
        schedules = [[F(1, 3)] * 6, [F(1, 4), F(1, 4), F(3, 4), F(1, 4)],
                     [F(0), F(1), F(1), F(0), F(1), F(1), F(0)]]
        for ps in schedules:
            for up, down in ((2, 1), (3, 2), (1, 3)):
                for family, h in product(("run", "cusum"), range(1, 7)):
                    rule = Rule(family, h, up, down)
                    with self.subTest(rule=rule, ps=ps):
                        obs = propagate(rule, ps)
                        ref = exhaustive(rule, ps)
                        self.assertEqual([obs.survival[-1], *obs.events], ref)
                        for t, event in enumerate(obs.events):
                            self.assertEqual(obs.survival[t] - obs.survival[t + 1], event)

    def test_no_survivor_and_certain_and_never_alarm(self):
        for rule in (Rule("run", 1, 2, 1), Rule("cusum", 1, 2, 1)):
            profile = propagate(rule, [F(1)] * 5)
            m = metrics(profile, 2, 1)
            self.assertEqual(m["early"], 1)
            self.assertIsNone(m["conditional"])
            self.assertIsNone(m["miss_conditional"])
            self.assertEqual(metrics(profile, 1, 1)["conditional"], 1)
        off = propagate(Rule("cusum", None, 2, 1), [F(1)] * 5)
        self.assertEqual(metrics(off, 1, 5)["miss_conditional"], 1)

    def test_null_geometric_and_first_last_window(self):
        p = F(1, 10)
        obs = propagate(Rule("run", 1, 1, 1), [p] * 8)
        self.assertEqual(obs.events, [p*(1-p)**i for i in range(8)])
        for start, length in ((1, 1), (8, 1), (1, 8), (3, 2)):
            m = metrics(obs, start, length)
            self.assertEqual(m["conditional"], 1 - (1-p)**length)
            self.assertEqual(sum(m[k] for k in ("early", "window", "late", "no_alarm")), 1)

    def test_exact_budget_boundary_and_off(self):
        d = read_design(CONFIG)
        _, risk, chosen, _ = prepare(d)
        d.budget = risk[chosen["cusum"]]
        self.assertEqual(prepare(d)[2]["cusum"].threshold, chosen["cusum"].threshold)
        d.budget -= F(1, 10**90)
        self.assertGreater(prepare(d)[2]["cusum"].threshold, chosen["cusum"].threshold)
        d.budget = F(0)
        self.assertTrue(all(r.threshold is None for r in prepare(d)[2].values()))

    def test_exported_interval_endpoints_roundtrip(self):
        with tempfile.TemporaryDirectory() as td:
            dest = Path(td)/"out"
            cmd = [sys.executable, "-B", str(ROOT/"alarm.py"), "study", str(CONFIG),
                   "--out", str(dest), "--fractions"]
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            interval = json.loads((dest/"budget-interval.json").read_text())
            self.assertIn(interval["lower"], result.stdout)
            self.assertIn(interval["upper"], result.stdout)
            d = read_design(CONFIG)
            chosen = prepare(d)[2]
            d.budget = F(interval["lower"])
            self.assertEqual(chosen, prepare(d)[2])
            d.budget = F(interval["upper"])
            self.assertNotEqual(chosen, prepare(d)[2])
            self.assertTrue(interval["lower_inclusive"])
            self.assertFalse(interval["upper_inclusive"])
            d.budget = F(1)
            from alarm import stable_interval
            _, risk, selected, above = prepare(d)
            self.assertEqual(stable_interval(risk, selected, above)[1:], (F(1), True))

    def test_long_finite_horizon_exact_boundary_roundtrip(self):
        from alarm import probability
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            config = json.loads((ROOT / "examples" / "long-shift.json").read_text())
            path = root / "case.json"
            path.write_text(json.dumps(config))
            cmd = [sys.executable, "-B", str(ROOT/"alarm.py"), "study", str(path)]
            for directory, extra_args in (("decimal", []), ("copied", ["--fractions"])):
                dest = root / directory
                res = subprocess.run([*cmd, "--out", str(dest), *extra_args],
                                     capture_output=True, text=True)
                self.assertEqual(res.returncode, 0, res.stderr)
                interval = json.loads((dest / "budget-interval.json").read_text())
                lo = interval["lower"]
                self.assertEqual(len(lo.split("/")[1]), 4501)
                self.assertIn(lo, res.stdout)
                expected = 1 - F(99999, 100000)**900
                self.assertTrue(probability(lo, "budget") == expected)
                with (dest / "calibration.csv").open() as f:
                    selected = list(csv.DictReader(f))
                self.assertEqual([r["threshold"] for r in selected], ["1", "1"])
                if extra_args:
                    self.assertTrue(all(r["null_fa"] == lo for r in selected))
                    with (dest / "timeline.csv").open() as f:
                        last = next(r for r in csv.DictReader(f) if r["t"] == "900")
                    self.assertTrue(probability(last["alive_after"], "survival") == 1-expected)
                config["budget"] = lo
                path.write_text(json.dumps(config))

    def test_pareto_same_cost_ties_and_undefined(self):
        rows = [dict(null_fa=f, conditional=c)
                for f, c in ((0, 0), (1, 0), (1, 2), (1, 2), (2, 1), (3, None))]
        self.assertEqual(frontier(rows), {0, 2, 3})

    def test_trace_stops_independently(self):
        out = io.StringIO()
        with redirect_stdout(out):
            trace(read_design(CONFIG), "11010111", 4, 3)
        rows = list(csv.DictReader(io.StringIO(out.getvalue())))
        self.assertEqual(rows[1]["cusum"], "4*")
        self.assertEqual(rows[2]["cusum"], "stopped")
        self.assertEqual(rows[-1]["run"], "3*")

    def test_file_roundtrip_reject_overwrite_and_bad_config(self):
        with tempfile.TemporaryDirectory() as td:
            directory = Path(td)
            p = directory / "case.json"
            base = json.loads(CONFIG.read_text())
            base.update(horizon=4, start=2, probabilities=["1/2"], lengths=[1],
                        focus={"p": "1/2", "length": 1})
            p.write_text(json.dumps(base))
            original = p.read_bytes()
            dest = directory / "study"
            args = [sys.executable, "-B", str(ROOT/"alarm.py"), "study", str(p),
                    "--fractions", "--out", str(dest)]
            first = subprocess.run(args, capture_output=True, text=True)
            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertEqual((dest/"input.json").read_bytes(), original)
            with (dest/"timeline.csv").open() as f:
                self.assertEqual(len(list(csv.DictReader(f))), 16)
            copies = {file: file.read_bytes() for file in dest.iterdir()}
            self.assertEqual(subprocess.run(args, capture_output=True).returncode, 2)
            self.assertEqual(copies, {file: file.read_bytes() for file in dest.iterdir()})
            for field, value in (("p0", "NaN"), ("start", 7), ("up", True), ("lengths", [])):
                p.write_text(json.dumps({**base, field: value}))
                with self.assertRaises(ValueError):
                    read_design(p)
            self.assertEqual((dest/"input.json").read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
