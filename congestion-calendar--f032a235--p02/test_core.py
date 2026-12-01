import copy
import itertools
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from cli import load_json
from exact import solve
from generate import instance
from model import Project
from schedule import RULES, audit, schedule

ROOT = Path(__file__).resolve().parent


def bench():
    return load_json(ROOT / "examples/bench.json")


class Checks(unittest.TestCase):
    def test_all_rules_and_half_open_handoff(self):
        p = Project.read(bench())
        for rule in RULES:
            result = schedule(p, rule)
            self.assertGreaterEqual(audit(p, result), 8)
        r = schedule(p, "tail", trace=True)
        self.assertEqual(r["load"]["bench"], [2] * 6 + [0] * 2)
        self.assertEqual([j["start"] for j in r["decisions"]], [0, 3, 0, 6])

    def test_successor_diamond(self):
        data = bench()
        data["tasks"][2]["after"] = ["prepare"]
        data["tasks"][3]["after"].append("calibrate")
        p = Project.read(data)
        self.assertEqual(p.followers[p.ids.index("prepare")], 3)

    def test_unconstrained_zero_demand(self):
        data = bench()
        for job in data["tasks"]:
            job["demand"] = dict.fromkeys(data["capacity"], 0)
        p = Project.read(data)
        for rule in RULES:
            self.assertEqual(audit(p, schedule(p, rule)), 8)

    def test_input_validation(self):
        bad = [("duration", True), ("duration", 0), ("after", ["nowhere"]),
               ("after", ["signoff"]), ("demand", {}), ("after", "measure"),
               ("demand", {"bench": 3, "technician": 0})]
        for key, value in bad:
            with self.subTest(key=key, value=value):
                data = bench()
                data["tasks"][0][key] = value
                with self.assertRaises(ValueError):
                    Project.read(data)
        for data in [None, {}, {"capacity": {}, "tasks": []}]:
            with self.assertRaises(ValueError):
                Project.read(data)
        data = bench()
        data["tasks"].append(data["tasks"][0])
        with self.assertRaisesRegex(ValueError, "duplicate task"):
            Project.read(data)

    def test_tampered_schedule(self):
        p = Project.read(bench())
        base = schedule(p, "tail")
        for key, value in [("start", {}), ("makespan", 7), ("load", {}),
                           ("start", dict(base["start"], measure=1)),
                           ("start", dict(base["start"], calibrate=3)),
                           ("lower_bound", 7)]:
            with self.assertRaises(ValueError):
                audit(p, dict(base, **{key: value}))
        bad = copy.deepcopy(base)
        bad["load"]["bench"][0] = 0
        with self.assertRaisesRegex(ValueError, "load mismatch"):
            audit(p, bad)

    def test_exact_vs_independent_start_time_product(self):
        for seed in range(7):
            data = instance(4, 2, "sparse", "heavy", seed + 531)
            for i, task in enumerate(data["tasks"]):
                task["duration"] = 1 + (i % 2)
            p = Project.read(data)
            optimum = p.horizon
            for s in itertools.product(*(range(p.horizon - d + 1) for d in p.dur)):
                end = max(t + d for t, d in zip(s, p.dur))
                if end >= optimum or any(s[j] + p.dur[j] > s[i]
                                          for i, ps in enumerate(p.pred) for j in ps):
                    continue
                if all(sum(p.demand[i][r] for i, d in enumerate(p.dur) if s[i] <= t < s[i]+d)
                       <= c for t in range(end) for r, c in enumerate(p.cap)):
                    optimum = end
            ex = solve(p)
            self.assertTrue(ex["proven"])
            self.assertEqual(ex["lower"], optimum)

    def test_integer_pressure_at_rounding_boundary(self):
        n = 2**54
        jobs = [{"id": name, "duration": 2 if name == "A" else 1,
                 "demand": {"x": n - (name == "A")}} for name in "ABCD"]
        p = Project.read({"capacity": {"x": n}, "tasks": jobs})
        first = schedule(p, "switch", 4, trace=True)["decisions"][0]
        self.assertEqual((first["branch"], first["job"]), ("tail", "A"))
        jobs = [
            {"id": "A", "duration": 1, "demand": {"x": n - 1, "y": 0}},
            {"id": "B", "duration": 1, "demand": {"x": 0, "y": n}},
        ]
        p = Project.read({"capacity": {"x": n, "y": n}, "tasks": jobs})
        first = schedule(p, "scarce", trace=True)["decisions"][0]
        self.assertEqual((first["resource"], first["job"]), ("y", "B"))

    def test_budget_and_threshold(self):
        p = Project.read(bench())
        limited = solve(p, 1)
        self.assertFalse(limited["proven"])
        self.assertLessEqual(limited["lower"], 8)
        self.assertGreaterEqual(limited["upper"], 8)
        with self.assertRaises(ValueError):
            schedule(p, "switch", float("nan"))
        with self.assertRaises(ValueError):
            solve(p, 0)

    def test_cli_round_trip_and_failure(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "out.json"
            args = [sys.executable, "-B", str(ROOT / "cli.py")]
            project_path = str(ROOT / "examples/bench.json")
            first = subprocess.run(args + ["plan", project_path, "--rule", "tail", "--out", str(target)],
                                   capture_output=True, check=True)
            second = subprocess.run(args + ["check", project_path, str(target)], capture_output=True, check=True)
            self.assertEqual(first.stdout, second.stdout)
            original = target.read_bytes()
            bad = Path(temp) / "bad.json"
            bad.write_text('{"capacity": {}, "capacity": {}}')
            failed = subprocess.run(args + ["plan", str(bad), "--out", str(target)], capture_output=True)
            self.assertEqual(failed.returncode, 2)
            self.assertIn(b"duplicate JSON key", failed.stderr)
            self.assertEqual(original, target.read_bytes())


if __name__ == "__main__":
    unittest.main()
