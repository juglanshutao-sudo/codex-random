import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parent
BRIDGE = json.loads((ROOT / "examples/bridge.json").read_text())


def cli(raw, *flags):
    return subprocess.run([sys.executable, "-B", str(ROOT / "burning.py"), "-", *flags],
                          input=raw, text=True, capture_output=True)


def analyze(doc, *flags):
    run = cli(json.dumps(doc), *flags)
    if run.returncode:
        raise AssertionError(run.stderr)
    return json.loads(run.stdout)


class BurningTests(unittest.TestCase):
    def test_toppling_and_flux(self):
        r = analyze(BRIDGE, "--count")
        self.assertEqual(r["stable"], {"a": 1, "b": 2})
        self.assertEqual(r["odometer"], {"a": 3, "b": 1})
        self.assertEqual(r["sink_flux"], 5)
        self.assertEqual(r["burn"]["layers"], [["s"], ["b"], ["a"]])
        self.assertTrue(r["burn"]["recurrent"])
        self.assertEqual(r["count"], {"determinant": 8, "stable_space": 12, "enumerated_recurrent": 8})

    def test_stuck_after_partial_burn(self):
        r = analyze(json.loads((ROOT / "examples/blocked.json").read_text()))
        self.assertEqual(r["burn"], {"layers": [["s"], ["a"]], "unburnt": ["b", "c"], "recurrent": False})

    def test_parallel_edges_and_self_loop(self):
        p = dict(vertices=["s","x"], sink="s", edges=[["x","x",2],["x","s",2],["s","x",1]],
                 chips={"x": 10**80 + 4})
        r = analyze(p,"--count")
        self.assertEqual(r["count"], {"determinant":3,"stable_space":7,"enumerated_recurrent":3})
        self.assertEqual(r["stable"]["x"],4 + 10**80 % 3)
        self.assertEqual(r["sink_flux"], r["odometer"]["x"] * 3)
        self.assertTrue(r["burn"]["recurrent"])

    def test_sink_only_and_simultaneous_layers(self):
        r = analyze(dict(vertices=["s"],sink="s",edges=[],chips={}),"--count")
        self.assertEqual(r["count"]["determinant"], 1)
        self.assertEqual(r["burn"]["layers"], [["s"]])
        self.assertTrue(r["burn"]["recurrent"])
        p = dict(vertices=["s","z","k"],sink="s",edges=[["s","z",1],["k","s",1]],chips={"k":0,"z":0})
        self.assertEqual(analyze(p)["burn"]["layers"], [["s"],["z","k"]])

    def test_budget_skips_only_exhaustion(self):
        r = analyze(BRIDGE,"--count","--limit","11")
        self.assertEqual(r["count"], {"determinant":8,"stable_space":12,"enumerated_recurrent":None})

    def test_long_decimal_chip_count_survives_json_round_trip(self):
        digits = "1" + "0" * 5000
        raw = '{"vertices":["v","s"],"sink":"s","edges":[["v","s",1]],"chips":{"v":' + digits + '}}'
        run = cli(raw)
        self.assertEqual(run.returncode, 0, run.stderr)
        output = json.loads(run.stdout, parse_int=str)
        self.assertEqual(output["stable"]["v"], "0")
        self.assertEqual(output["odometer"]["v"], digits)
        self.assertEqual(output["sink_flux"], digits)

    def test_validation(self):
        changes = [dict(edges=[["a","b",1]]), dict(vertices=["a","s","a"]), dict(sink="c"),
                   dict(chips={"a":4}), dict(chips={"a":-1,"b":0}),dict(chips={"a":0,"b":False}),
                   dict(edges=[["s","a",0]]), dict(edges=[["a","c",1]]),
                   dict(edges=[["b","c"]]),dict(chips={"a":0,"b":1,"s":0}),
                   dict(chips={"a":1.5,"b":0}),dict(extra=0)]
        for change in changes:
            with self.subTest(change=change):
                run = cli(json.dumps(BRIDGE | change))
                self.assertEqual(run.returncode,2)
                self.assertTrue(run.stderr.strip())
                self.assertFalse(run.stdout)
                self.assertNotIn("Traceback",run.stderr)
        self.assertEqual(cli('{"sink":"s","sink":"z"}').returncode,2)
