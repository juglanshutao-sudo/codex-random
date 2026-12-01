import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]

def puzzle(board, shapes, flip=True):
    return {"version": 1, "title": "Studio test", "board": board, "reflections": flip,
            "pieces": [{"name": name, "shape": rows, "count": n} for name, rows, n in shapes]}

class Compiler(unittest.TestCase):
    def compile(self, data, *args):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name)
        src = base / "input.json"
        src.write_text(json.dumps(data))
        out = base / "print"
        result = subprocess.run([sys.executable, str(ROOT / "orbitcover.py"), "compile", str(src),
                                 "--out", str(out), *args], capture_output=True, text=True)
        return result, out

    def report(self, data, *args):
        result, out = self.compile(data, *args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads((out / "certificate.json").read_text()), out

    def test_identical_rotated_aliases_counted_once(self):
        data = puzzle(["###", "###"], [("a", ["##"], 1), ("b", ["#", "#"], 2)])
        report, out = self.report(data)
        self.assertEqual((report["solution_count"], report["verdict"]), (3, "multiple"))
        self.assertEqual(len((out / "solutions.jsonl").read_text().splitlines()), 3)
        self.assertEqual(json.loads((out / "source.json").read_text()), data)
        self.assertEqual({x.name for x in out.iterdir()},
                         {"certificate.json", "solutions.jsonl", "puzzle.svg","solution.svg","source.json"})

    def test_zero_one_cutoff(self):
        data = puzzle(["####"], [("stone", ["##"], 2)])
        report, _ = self.report(data)
        self.assertEqual(report["verdict"], "unique")
        for args in [("--max-nodes", "1"), ("--timeout", "0"), ("--max-solutions", "1")]:
            report, _ = self.report(data, *args)
            self.assertFalse(report["exhaustive"])
            self.assertEqual(report["verdict"], "inconclusive")
        report, out = self.report(puzzle(["#.#"], [("stone", ["##"], 1)]))
        self.assertEqual((report["solution_count"],report["verdict"]), (0, "impossible"))
        self.assertFalse((out / "solution.svg").exists())

    def test_chiral_reflection(self):
        shapes = [("ell", ["#.", "#.", "##"], 1)]
        self.assertEqual(self.report(puzzle([".#", ".#", "##"], shapes, False))[0]["solution_count"], 0)
        self.assertEqual(self.report(puzzle([".#", ".#", "##"], shapes, True))[0]["solution_count"], 1)

    def test_bad_input_does_not_publish(self):
        for data in [puzzle(["#x"], [("bad", ["#"], 1)]),
                     puzzle(["###"], [("bad", ["#.#"], 1)]),
                     puzzle(["##"], [("bad", ["##"], True)])]:
            result, out = self.compile(data)
            self.assertEqual(result.returncode, 2)
            self.assertFalse(out.exists())

if __name__ == "__main__":
    unittest.main()
