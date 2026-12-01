import itertools
import json
import math
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

from graph import solve


class SolverTests(unittest.TestCase):
    def test_seven_letter_cube(self):
        words = ["".join(w) for w in itertools.product("ab", repeat=7)]
        result = solve(words, "aaaaaaa", "bbbbbbb")
        self.assertEqual((result["steps"], result["count"]), (7, math.factorial(7)))
        self.assertEqual(len(set(map(tuple, result["witnesses"]))), 2)
        for route in result["witnesses"]:
            self.assertEqual((route[0], route[-1]), ("aaaaaaa", "bbbbbbb"))
            self.assertTrue(all(sum(a != b for a,b in zip(x, y)) == 1
                                for x, y in zip(route, route[1:])))

    def test_direct_disconnected_and_invalid(self):
        self.assertEqual(solve(["AB", "AA"], "AA", "AB")["steps"], 1)
        self.assertEqual(solve(["AA", "BB"], "AA", "BB")["count"], 0)
        for start, end, blocked in [("AA","ZZ",[]), ("AA","AA",[]), ("AA","BB",["AA"])]:
            with self.assertRaises(ValueError):
                solve(["AA", "BB"], start, end, blocked)

    def test_independent_small_graph_oracle(self):
        words = ["".join(w) for w in itertools.product("ab", repeat=3)]
        rng = random.Random(481)
        for _ in range(90):
            allowed = [w for w in words if rng.random() > .22]
            start, end = rng.sample(allowed, 2)
            # Exhaustively enumerate simple routes by pairwise Hamming distance.
            pending, wins = [[start]], []
            while pending:
                path = pending.pop()
                if path[-1] == end:
                    wins.append(tuple(path))
                    continue
                for w in allowed:
                    if w not in path and sum(a != b for a,b in zip(path[-1], w)) == 1:
                        pending.append(path + [w])
            length = min(map(len, wins), default=0)
            optimal = {route for route in wins if len(route) == length}
            actual = solve(allowed, start, end)
            self.assertEqual(actual["count"], len(optimal))
            self.assertEqual(actual["steps"], length - 1 if length else None)
            observed = set(map(tuple, actual["witnesses"]))
            self.assertEqual(len(observed), min(2, len(optimal)))
            self.assertTrue(observed <= optimal)


class CliTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.project = self.root / "project.json"
        self.dictionary = self.root / "words.txt"
        self.dictionary.write_text(Path(__file__).with_name("examples").joinpath("lakeside.txt").read_text())
        self.cli("new",self.project,"--dict",self.dictionary,"--start","lake","--end","MIST",
                 "--title","Tide < East & West")

    def cli(self,*args, status=0):
        proc = subprocess.run([sys.executable,"-B",Path(__file__).with_name("ladder.py"),*args],
                              text=True, capture_output=True)
        self.assertEqual(proc.returncode,status, proc.stderr)
        return proc.stdout if status == 0 else proc.stderr

    def result(self):
        return json.loads(self.cli("check",self.project))

    def test_reopen_edit_and_export(self):
        self.dictionary.unlink()
        self.assertEqual(self.result()["count"], 3)
        folder = self.root / "handout"
        self.cli("export",self.project,folder,"--unique-only",status=2)
        self.assertFalse(folder.exists())
        self.cli("edit",self.project,"--block","mike")
        self.assertEqual(self.result()["status"],"unique")
        self.cli("export",self.project,folder,"--unique-only")
        puzzle, answer = [(folder / name).read_text() for name in ("puzzle.html","answer.html")]
        self.assertEqual(puzzle.count('class="rung"'), 6)
        self.assertEqual(puzzle.count('class="rung"></span>'), 4)
        self.assertIn("Tide &lt; East &amp; West", puzzle)
        self.assertNotIn("MIKE", puzzle)
        self.assertNotIn("WATER", puzzle)
        self.assertNotIn("→",puzzle)
        self.assertIn("LINE → MINE",answer)
        self.cli("export",self.project,folder,status=2)
        self.cli("edit",self.project,"--allow","MIKE","--start","like")
        self.assertEqual(self.result()["steps"],4)

    def test_ambiguous_answers_and_unreachable(self):
        folder = self.root / "multiple"
        self.cli("export",self.project,folder)
        self.assertIn("Two shortest routes", (folder / "answer.html").read_text())
        self.cli("edit",self.project,"--block","MINT")
        self.assertEqual(self.result()["status"], "unreachable")
        self.cli("export",self.project,self.root / "absent",status=2)
        self.assertFalse((self.root / "absent").exists())

    def test_invalid_inputs_leave_project_intact(self):
        before = self.project.read_bytes()
        for args in [("--block","MIST"),("--block","TYPO"),("--end","M1ST"),("--end","LAKE"),
                     ("--start","WATER"),("--allow","MINT")]:
            self.cli("edit",self.project,*args,status=2)
        self.dictionary.write_text("Lake\nO'Neil\n",encoding="utf8")
        self.assertIn(":2:",self.cli("edit",self.project,"--dict",self.dictionary,status=2))
        self.assertEqual(self.project.read_bytes(),before)
        marker = self.root / "project.json.editing"
        marker.touch()
        self.assertIn("in use", self.cli("edit",self.project,"--title","new",status=2))
        self.assertTrue(marker.exists())
        self.assertEqual(self.project.read_bytes(), before)

    def test_reject_invalid_project_schema(self):
        data = json.loads(self.project.read_text())
        data["blocked"] = "MIKE"
        self.project.write_text(json.dumps(data))
        self.assertIn("must be a list", self.cli("check",self.project,status=2))


if __name__ == "__main__":
    unittest.main()
