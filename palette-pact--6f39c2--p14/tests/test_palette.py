import copy
import json
import random
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from palette import contrast, parse, solve
from evidence.exhaustive import exhaustive


def fixture(name):
    return json.loads((ROOT / "examples" / name).read_text())


def run(theme):
    return solve(*parse(theme))


def cli(text):
    return subprocess.run([sys.executable, "-B", str(ROOT / "palette.py"), "-"],
                          input=text, text=True, capture_output=True)


class PaletteTests(unittest.TestCase):
    def test_optimal_fixture(self):
        data = fixture("counter.json")
        result = run(data)
        expected = exhaustive(data)
        self.assertEqual((result["colors"], result["cost"]), (expected["colors"], expected["cost"]))
        self.assertTrue(all(e["pass"] for e in result["edges"]))
        # Applying the theme and rerunning requires no further edit.
        for n, c in result["colors"].items():
            data["tokens"][n]["original"] = c
        self.assertEqual(run(data)["cost"], 0)

    def test_irreducibility(self):
        theme = fixture("odd-cycle.json")
        theme["edges"].insert(0, dict(theme["edges"][0], id="redundant"))
        result = run(theme)
        self.assertEqual(result["status"], "infeasible")
        core = [e for e in theme["edges"] if e["id"] in result["conflict"]]
        self.assertEqual(len(core), 3)
        self.assertIsNone(exhaustive(dict(theme, edges=core))["colors"])
        for removed, mapping in result["deletion_witnesses"].items():
            fixed = {n: {"original": c} for n, c in mapping.items()}
            rest = [e for e in core if e["id"] != removed]
            self.assertIsNotNone(exhaustive({"tokens": fixed, "edges": rest})["colors"])

    def test_boundary(self):
        self.assertEqual(contrast("#000000", "#ffffff"), 21)
        self.assertLess(contrast("#777777", "#ffffff"), 4.5)
        self.assertGreater(contrast("#767676", "#ffffff"), 4.5)
        self.assertEqual(contrast("#111111", "#111111"), 1)

    def test_self_loops_empty_and_locks(self):
        theme = {"tokens": {"t": {"original": "#Ff00FF", "locked": True,
                                   "candidates": ["#000000"]}}, "edges": []}
        self.assertEqual(run(theme)["colors"], {"t": "#ff00ff"})
        theme["edges"] = [{"id":"x", "a":"t","b":"t","min":1}]
        self.assertEqual(run(theme)["cost"], 0)
        theme["edges"][0]["min"] = 3
        self.assertEqual(run(theme)["conflict"], ["x"])

    def test_invalid(self):
        original = fixture("odd-cycle.json")
        for path, value in [
            (("tokens", "a", "weight"), True), (("tokens","a","original"), "#fff"),
            (("tokens","a","locked"), 1), (("edges",0,"min"), 0),
            (("edges",0,"min"), 21.1), (("edges",0,"min"), 1.000000001),
            (("edges",0,"min"), float('nan')), (("edges",0,"b"), "missing"),
            (("edges",0,"id"), "ca"), (("edges",0,"ratio"), 3),
        ]:
            data = copy.deepcopy(original)
            obj = data
            for key in path[:-1]:
                obj = obj[key]
            obj[path[-1]] = value
            with self.subTest(path=path, value=value), self.assertRaises(ValueError):
                parse(data)

    def test_cli_json_and_exit(self):
        for file, code in [("counter.json", 0), ("odd-cycle.json", 1)]:
            p = cli(json.dumps(fixture(file)))
            self.assertEqual(p.returncode, code, p.stderr)
            self.assertEqual(json.loads(p.stdout), fixture(file.replace(".json",".result.json")))
        p = cli('{"tokens":{},"tokens":{},"edges":[]}')
        self.assertEqual((p.returncode, p.stdout), (2, ""))
        self.assertIn("duplicate", p.stderr)

    def test_decimal_exponent_error(self):
        text = json.dumps(fixture("counter.json")).replace("4.5", "1e999999999999999999999", 1)
        result = cli(text)
        self.assertEqual((result.returncode, result.stdout), (2, ""))
        self.assertIn("decimal range", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_exhaustive_random(self):
        palette = ["#000000", "#212123", "#778899", "#ff4433", "#f9fafb"]
        for seed in range(100):
            rng = random.Random(seed)
            names = "abcde"[:rng.randint(1, 5)]
            tokens = {n: {"original": rng.choice(palette),
                          "candidates": rng.sample(palette, rng.randint(0, 3)),
                          "weight": rng.randint(1,3), "locked": rng.random()<.15} for n in names}
            edges = [{"id": str(i), "a": rng.choice(names), "b": rng.choice(names),
                      "min": rng.choice([1, 3, 4.5, 7, 21])} for i in range(rng.randint(0,7))]
            data = {"tokens": tokens, "edges": edges}
            result = run(data)
            oracle = exhaustive(data)
            with self.subTest(seed=seed):
                self.assertEqual((result.get("cost"), result.get("colors")),
                                 (oracle["cost"], oracle["colors"]))


if __name__ == "__main__":
    unittest.main()
