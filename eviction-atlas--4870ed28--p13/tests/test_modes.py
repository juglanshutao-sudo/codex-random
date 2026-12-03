import json
from pathlib import Path
import subprocess
import sys
import unittest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
from check import verify
from place import place
from run import show


class Modes(unittest.TestCase):
    def load(self, name):
        return json.loads((BASE / "examples" / name).read_text())

    def test_v1_compatibility(self):
        for input_name in ("yard", "tie"):
            sample = self.load(input_name + ".json")
            trace = self.load(input_name + ".trace.json")
            self.assertEqual(place(sample), trace)
            for mode in ("optimal", "canonical"):
                self.assertTrue(verify(sample, trace, mode)["verified"])

    def test_tie(self):
        obj, trace = self.load("tie.json"), self.load("tie.alternate.json")
        self.assertTrue(verify(obj, trace)["verified"])
        with self.assertRaisesRegex(ValueError, "入槽 1"):
            verify(obj, trace, "canonical")

    def test_tie_with_moves(self):
        obj = {"slots": 4, "keys": [{"id": "a", "at": [0, 2]},
                                    {"id": "b", "at": [1, 3]}, {"id": "c", "at": [1, 0]}]}
        trace = place(obj)
        self.assertEqual(trace["steps"][-1]["to"], 1)
        trace["steps"][-1] = {"key": "c", "to": 0, "moves": [{"key": "a", "from": 0, "to": 2}]}
        trace["table"] = [{"slot": 0, "key": "c"}, {"slot": 1, "key": "b"}, {"slot": 2, "key": "a"}]
        self.assertTrue(verify(obj, trace, "optimal")["verified"])
        with self.assertRaisesRegex(ValueError, "候选顺序"):
            verify(obj, trace, "canonical")

    def test_safe_unicode(self):
        original = '键🌱\n\t"\x1b\x85\u2028\u202e\udcff'
        wire = show(original)
        self.assertIn("键🌱", wire)
        self.assertTrue(all(c.isprintable() for c in wire))
        self.assertEqual(json.loads(wire), original)

    def test_replay_cli(self):
        def run(mode):
            return subprocess.run([sys.executable, "-B", "run.py", "replay", "examples/tie.json",
                                   "examples/tie.alternate.json", "--mode", mode],
                                  cwd=BASE, text=True, capture_output=True)
        valid = run("optimal")
        self.assertEqual(valid.returncode, 0)
        self.assertIn(r'键3\n\"', valid.stdout)
        invalid = run("canonical")
        self.assertEqual(invalid.returncode, 2)
        self.assertEqual(invalid.stdout, "")


if __name__ == "__main__":
    unittest.main()
