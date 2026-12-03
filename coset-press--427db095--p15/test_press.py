import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from certificate import replay, verify
from model import Enumerator, read_pres
from oracle import check_action, TRIANGLE, SQUARE, SYMPY_S4
from press import walk

ROOT = Path(__file__).resolve().parent


def build(name, subgroup=None, limit=256):
    pres = read_pres(ROOT / "examples" / (name + ".pres"))
    if subgroup is not None:
        pres["subgroup"] = subgroup
    result = Enumerator(pres, limit).run()
    verify(result)
    return result


class Cosets(unittest.TestCase):
    def test_explicit_permutations(self):
        for name, perms, subgroups in [
                ("triangle", TRIANGLE, [["s"], [], ["t"], ["st"], ["s", "t"]]),
                ("square", SQUARE, [["f"], [], ["rr"], ["r"], ["rf"]]),
                ("sympy-s4", SYMPY_S4, [[], ["a"], ["b"]])]:
            for subgroup in subgroups:
                with self.subTest(name=name, subgroup=subgroup):
                    check_action(build(name, subgroup), perms)

    def test_generator_order(self):
        pres = read_pres(ROOT / "examples/triangle.pres")
        pres["generators"] = "ts"
        a = Enumerator(pres, 64).run()
        verify(a)
        self.assertEqual(check_action(a, TRIANGLE)["index"], 3)

    def test_cascade_replay(self):
        a = build("triangle")
        cascade = next(i for i, event in enumerate(a["trace"]) if event.get("reason", {}).get("kind") == "column")
        before, after = replay(a, cascade).display(), replay(a, cascade+1).display()
        self.assertEqual(before[1]["T"], [4, 6])
        self.assertEqual(after[1]["T"], [4])

    def test_all_allocation_boundaries(self):
        for limit in range(1, 16):
            with self.subTest(limit=limit):
                a = build("triangle", limit=limit)
                self.assertEqual(a["index"], 3 if limit >= 8 else None)
                if limit < 8:
                    self.assertIsNotNone(a["first_unknown"])

    def test_partial_word(self):
        a = build("free", limit=4)
        self.assertIsNone(walk(a, "x", 1)["membership_in_H"])
        self.assertIs(walk(a, "xX", 1)["membership_in_H"], True)
        result = walk(a, "XXXX", 1)
        self.assertIsNone(result["end"])
        self.assertEqual(result["steps"][-1]["position"], 2)

    def test_partial_index_unknown(self):
        a = build("triangle", limit=2)
        self.assertEqual(a["status"], "partial")
        self.assertIsNone(a["index"])
        self.assertIs(walk(a, "s", 1)["membership_in_H"], True)

    def test_archive_tampering(self):
        a = build("triangle")
        bad = copy.deepcopy(a)
        bad["trace"][1]["reason"]["kind"] = "relators"
        with self.assertRaisesRegex(ValueError, "step 2"):
            verify(bad)
        bad = copy.deepcopy(a)
        bad["trace"][9]["reason"]["letter"] = "t"
        with self.assertRaisesRegex(ValueError, "step 10"):
            verify(bad)
        bad = copy.deepcopy(a)
        bad["table"][0][2] = 1
        with self.assertRaisesRegex(ValueError, "table"):
            verify(bad)
        bad = copy.deepcopy(a)
        bad.update(table=[[1]*4], live_ids=[1], index=1, trace=[])
        with self.assertRaisesRegex(ValueError, "table"):
            verify(bad)

    def test_closed_walk(self):
        a = build("square")
        self.assertIs(walk(a, "frfr", 1)["membership_in_H"], True)
        self.assertIs(walk(a, "r", 1)["membership_in_H"], False)
        self.assertIsNone(walk(a, "r", 2)["membership_in_H"])
        with self.assertRaisesRegex(ValueError, "invalid word"):
            walk(a, "q", 1)

    def test_cli_round_trip_errors(self):
        def run(*args):
            return subprocess.run([sys.executable, "-B", str(ROOT/"press.py"), *args],
                                  text=True, capture_output=True)
        with tempfile.TemporaryDirectory() as tmp:
            a, dot = Path(tmp)/"archive.json", Path(tmp)/"graph.dot"
            self.assertEqual(run("build", ROOT/"examples/triangle.pres", "--subgroup", "--out", a,
                                 "--dot", dot).returncode, 0)
            self.assertIn("digraph Schreier", dot.read_text())
            self.assertEqual(json.loads(a.read_text())["index"], 6)
            self.assertEqual(run("verify", a).returncode, 0)
            self.assertIn("define", run("trace", a, "--count", "1").stdout)
            self.assertIs(json.loads(run("walk", a, "s").stdout)["membership_in_H"], False)
            self.assertEqual(run("walk", a, "no@").returncode, 2)
            self.assertEqual(run("replay", a, "--step", "-1").returncode, 2)
            self.assertEqual(run("build", ROOT/"examples/triangle.pres", "--out", a,
                                 "--dot", a).returncode, 2)
            bad = Path(tmp)/"typo.pres"
            bad.write_text("generators s\nrelator st\n")
            self.assertEqual(run("build", bad, "--out", a).returncode, 2)


if __name__ == "__main__":
    unittest.main()
