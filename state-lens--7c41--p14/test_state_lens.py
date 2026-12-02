import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest

import state_lens as lens


ROOT = Path(__file__).resolve().parent
LOCKER = ROOT / "examples/locker.json"
JAMMED = ROOT / "examples/jammed.json"


def cli(*args, stdin=None):
    return subprocess.run([sys.executable, "-B", str(ROOT / "state_lens.py"), *args], input=stdin,
                          capture_output=True, text=True)


class StateLensTests(unittest.TestCase):
    def test_delayed_disagreement_and_replay(self):
        result = cli("compare", LOCKER, JAMMED)
        self.assertEqual(result.returncode, 1)
        evidence = json.loads(result.stdout)
        self.assertEqual(evidence["word"], ["tap", "tap", "turn"])
        for model, side in [(LOCKER, "left"), (JAMMED, "right")]:
            replayed = cli("run", model, *evidence["word"])
            self.assertEqual(json.loads(replayed.stdout), evidence[side + "_trace"])

    def test_minimal_model_round_trip(self):
        small = cli("minimize", LOCKER, "--table")
        self.assertEqual(json.loads(small.stdout), lens.read_model(ROOT / "examples/locker-minimal.json"))
        checked = cli("compare", LOCKER, "-", stdin=small.stdout)
        self.assertEqual(checked.returncode, 0)
        self.assertEqual(len(json.loads(checked.stdout)["relation"]), 4)
        report = json.loads(cli("minimize", LOCKER).stdout)
        self.assertEqual(report["unreachable"], ["retired"])
        self.assertEqual(report["mapping"]["idle"], report["mapping"]["idle_alt"])
        self.assertIsNone(report["mapping"]["retired"])
        self.assertEqual(len(report["classes"]), 3)
        self.assertEqual(cli("minimize", "-", "--table", stdin=small.stdout).stdout, small.stdout)

    def test_renaming_and_input_order(self):
        model = lens.read_model(LOCKER)
        names = {k: "换" + str(i) for i, k in enumerate(model["states"])}
        renamed = {"initial": names[model["initial"]], "alphabet": model["alphabet"][::-1], "states": {}}
        for k, row in reversed(list(model["states"].items())):
            renamed["states"][names[k]] = {s: {"next": names[e["next"]], "out": e["out"]} for s,e in row.items()}
        self.assertTrue(lens.compare(model, renamed)["equivalent"])
        self.assertEqual(lens.minimize(model)["machine"], lens.minimize(renamed)["machine"])

    def test_order_of_tied_shortest_words(self):
        model = lens.read_model(LOCKER)
        other = copy.deepcopy(model)
        for edge in other["states"]["idle"].values():
            edge["out"] = "changed"
        self.assertEqual(lens.compare(model, other)["word"], ["tap"])

    def test_empty_alphabet(self):
        m = lens.validate({"alphabet": [], "initial": "a", "states": {"a": {}, "b": {}}})
        self.assertEqual(lens.compare(m, m)["relation"], [("a", "a")])
        self.assertEqual(lens.minimize(m)["unreachable"], ["b"])
        self.assertEqual(lens.replay(m, []), [])

    def test_long_chain(self):
        chain = {"alphabet": ["x"], "initial": "0", "states": {}}
        for i in range(120):
            chain["states"][str(i)] = {"x": {"next": str(min(i + 1, 119)), "out": "tick"}}
        altered = copy.deepcopy(chain)
        altered["states"]["119"]["x"]["out"] = "end"
        self.assertEqual(len(lens.compare(chain, altered)["word"]), 120)
        self.assertEqual(len(lens.minimize(altered)["classes"]), 120)

    def test_reject_conflicting_alphabets(self):
        m = lens.read_model(LOCKER)
        other = {"alphabet": [], "initial": "a", "states": {"a": {}}}
        with self.assertRaisesRegex(lens.ModelError, "different input alphabets"):
            lens.compare(m, other)

    def test_invalid_tables(self):
        valid = lens.read_model(LOCKER)
        specimens = [dict(valid, initial="unknown"), dict(valid, alphabet=["tap", "tap"]),
                     dict(valid, states={}), dict(valid, extra=True)]
        for edge in [None, {"out": 3, "next": "idle"}, {"out": "x", "next": "gone"}]:
            m = copy.deepcopy(valid)
            m["states"]["retired"]["tap"] = edge
            specimens.append(m)
        m = copy.deepcopy(valid)
        del m["states"]["retired"]["turn"]
        specimens.append(m)
        for m in specimens:
            with self.assertRaises(lens.ModelError):
                lens.validate(m)
        for invalid in ['{"a":1,"a":2}', '{"bad":', 'null']:
            run = cli("minimize", "-", stdin=invalid)
            self.assertEqual(run.returncode, 2)
            self.assertFalse(run.stdout)
        self.assertEqual(cli("run", LOCKER, "wrong").returncode, 2)
        self.assertEqual(cli("compare", "-", "-").returncode, 2)

    def test_budget_exhaustion(self):
        from unittest.mock import patch
        m = lens.read_model(LOCKER)
        with patch.object(lens, "MAX_PAIRS", 1), self.assertRaisesRegex(lens.ModelError, "limit"):
            lens.compare(m, m)


if __name__ == "__main__":
    unittest.main()
