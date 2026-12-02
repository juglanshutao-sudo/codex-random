from copy import deepcopy
from itertools import product
from pathlib import Path
import json
import random
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from formats import Invalid, network_from, read_json
from replay import verify
from temporal import solve, explain


def row(label, a, b, low, high):
    return {"id": label, "from": a, "to": b, "min": low, "max": high}


def network(rows, events=("a", "b", "c")):
    return {"events": list(events), "origin": events[0], "constraints": rows}


class TimeTests(unittest.TestCase):
    def test_oracle(self):
        rng = random.Random(13021313)
        names = ("a", "b", "c", "d")
        counts = [0, 0]
        for _ in range(160):
            rows = [row("box-" + x, "a", x, -3, 3) for x in names[1:]]
            for index in range(rng.randrange(7)):
                a, b = rng.sample(names, 2)
                lo, hi = sorted(rng.choices(range(-4, 5), k=2))
                sides = rng.randrange(3)
                rows.append(row(str(index), a, b, lo if sides != 1 else None, hi if sides else None))
            data = network(rows, names)
            valid = []
            for others in product(range(-3, 4), repeat=3):
                times = dict(zip(names, (0,) + others))
                if all((r["min"] is None or times[r["to"]] - times[r["from"]] >= r["min"]) and
                       (r["max"] is None or times[r["to"]] - times[r["from"]] <= r["max"]) for r in rows):
                    valid.append(times)
            result = solve(data)
            self.assertEqual(result["status"] == "feasible", bool(valid))
            verify(data, result)
            counts[bool(valid)] += 1
            if valid:
                self.assertIn(result["schedule"], valid)
                for v in names:
                    for side in ("min", "max"):
                        cert = explain(data, v, side)
                        verify(data, cert)
                        self.assertIn(cert["schedule"], valid)
                        self.assertEqual(cert["value"], result["windows"][v][side])
                    self.assertEqual(result["windows"][v], {"min": min(t[v] for t in valid),
                                                          "max": max(t[v] for t in valid)})
        self.assertTrue(all(counts))
        print(f"Exact enumeration: {counts[1]} feasible, {counts[0]} infeasible")

    def test_open_windows(self):
        data = network([row("below", "b", "a", None, 2), row("above", "c", "a", 4, None)],
                       ("a", "b", "c", "alone"))
        report = solve(data)
        self.assertEqual(report["windows"], {"a": {"min": 0, "max": 0},
                                             "b": {"min": -2, "max": None},
                                             "c": {"min": None, "max": -4},
                                             "alone": {"min": None, "max": None}})
        verify(data, report)
        for field, value in (("min", -1000), ("max", True)):
            forged = deepcopy(report)
            forged["windows"]["alone"][field] = value
            with self.assertRaises(Invalid):
                verify(data, forged)
        report["schedule"]["c"] = 5
        with self.assertRaises(Invalid):
            verify(data, report)

    def test_parallel_and_disconnected(self):
        data = network_from(ROOT / "examples/v0-cycle.json")
        report = solve(data)
        self.assertEqual(report["sum"], -1)
        verify(data, report)
        for edge_field, value in (("label", "loose-cutoff"), ("weight", False),
                                  ("start", "other"), ("side", "unknown")):
            forged = deepcopy(report)
            forged["cycle"][0][edge_field] = value
            with self.assertRaises(Invalid):
                verify(data, forged)
        broken = deepcopy(report)
        broken["cycle"].reverse()
        with self.assertRaises(Invalid):
            verify(data, broken)
        data["constraints"].reverse()
        self.assertEqual(solve(data), report)

    def test_reversed_self_and_empty(self):
        for rows in ([row("reversed", "a", "b", 9, 7)], [row("self", "c", "c", 1, None)]):
            data = network(rows)
            report = solve(data)
            verify(data, report)
            self.assertEqual(report["status"], "infeasible")
        empty = network([], ("a",))
        report = solve(empty)
        self.assertEqual(report["schedule"], {"a": 0})
        verify(empty, report)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as work:
            output = Path(work) / "report"
            source = ROOT / "examples/press.json"
            def run(*args):
                return subprocess.run([sys.executable, str(ROOT / "timewitness.py"), *args],
                                      capture_output=True, text=True)
            solved = run("solve", source)
            self.assertEqual(solved.returncode, 0)
            output.write_text(solved.stdout)
            self.assertTrue(json.loads(run("verify", source, output).stdout)["verified"])
            for text in ("{", '{"events":[],"events":[]}', '[]', 'NaN',
                         json.dumps(network([row("bad", "z", "a", 0, 1)])),
                         json.dumps(network([row("bad", "a", "b", True, 4)])),
                         json.dumps(network([row("bad", "a", "b", None, None)]))):
                output.write_text(text)
                bad = run("solve", output)
                self.assertEqual(bad.returncode, 2)
                self.assertNotIn("Traceback", bad.stderr)
            self.assertEqual(run("verify", source, output).returncode, 2)
            self.assertEqual(run("solve", Path(work) / "missing").returncode, 2)

    def test_release(self):
        data = network_from(ROOT / "examples/release.json")
        report = solve(data)
        self.assertEqual(report["windows"]["final"], {"min": 91, "max": 91})
        self.assertEqual(report, read_json(ROOT / "evidence/release-result.json"))
        verify(data, report)


if __name__ == "__main__":
    unittest.main()
