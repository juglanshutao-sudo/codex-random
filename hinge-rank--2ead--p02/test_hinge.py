import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from hinge import analyze, coordinate, parse_model, unique_keys
from study import check_velocity, read_example, run

ROOT = Path(__file__).resolve().parent


class ResearchChecks(unittest.TestCase):
    def test_reproducible_study(self):
        result = run()
        self.assertEqual(result["oracle_trials"], 96)
        self.assertEqual(result["oracle_disagreements"], 0)

    def test_brace_proofs_and_tampering(self):
        from copy import deepcopy
        from verify_braces import check_state
        state = analyze(read_example("two-plates"))["original"]
        self.assertEqual(check_state(state), 4)
        self.assertEqual([o["realized_gain"] for o in state["brace_options"]], [0, 0, 1, 1])
        for index in (0, 2):
            changed = deepcopy(state)
            proof = changed["brace_options"][index]["realized_proof"]
            if index == 0:
                proof["terms"][0]["weight"] = "88"
            else:
                proof["velocities"]["A"] = ["8", "8"]
            with self.assertRaises(ValueError):
                check_state(changed)
        for vertices in ({"A": [0, 0], "B": [0, 0]}, {"A": [0, 0], "B": [1, 2]}):
            fresh = analyze({"vertices": vertices, "bars": [], "candidates": [["A", "B"]]})["original"]
            self.assertEqual(check_state(fresh), 1)

    def test_collapsed_and_single_joint(self):
        model = {"vertices": {"a": [1, 2], "b": [1, 2]}, "bars": [["a", "b"]]}
        state = analyze(model)["original"]
        self.assertEqual((state["trivial_dimension"], state["internal_motion_dimension"]), (2, 2))
        check_velocity(state)
        state = analyze({"vertices": {"x": [5, 4]}, "bars": []})["original"]
        self.assertTrue(state["first_order_rigid"])

    def test_nine_points(self):
        from itertools import combinations
        vertices = {str(i): [i, i*i] for i in range(9)}
        state = analyze({"vertices": vertices, "bars": [list(e) for e in combinations(vertices, 2)]})["original"]
        self.assertEqual((state["generic_rank"], state["realized_rank"]), (15, 15))

    def test_invalid_input(self):
        for bad in (True, "1/0", "Infinity", "1e1000000"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                coordinate(bad)
        for bad in ([["A", "B"], ["B", "A"]], [["A", "A"]], [["A", "Z"]]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                parse_model({"vertices": {"A": [0, 0], "B": [1, 0]}, "bars": bad})
        with self.assertRaises(ValueError):
            json.loads('{"A":0,"A":1}', object_pairs_hook=unique_keys)
        with self.assertRaises(ValueError):
            analyze(read_example("leaf"), brace=["A", "B"])

    def test_extreme_coordinates_round_trip(self):
        from fractions import Fraction
        with tempfile.TemporaryDirectory(dir=ROOT) as directory:
            saved = Path(directory) / "model.json"
            cmd = [sys.executable, str(ROOT / "hinge.py")]
            for coordinate_text in ("1e-160", "-1e160", "1e160", "-1e-160", "1" * 320 + "/" + "2" * 319):
                with self.subTest(coordinate_text=coordinate_text):
                    output = subprocess.check_output(cmd + [str(ROOT / "examples/triangle.json"), "--move", "C", "1",
                                                            coordinate_text, "--save", str(saved), "--json"])
                    last = json.loads(output)["moved"]
                    self.assertEqual(Fraction(last["model"]["vertices"]["C"][1]), Fraction(coordinate_text))
                    reloaded = json.loads(subprocess.check_output(cmd + [str(saved), "--json"]))["original"]
                    self.assertEqual(last, reloaded)

    def test_cli_move_save_reopen(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as directory:
            saved = Path(directory) / "model.json"
            cmd = [sys.executable, str(ROOT / "hinge.py")]
            out = subprocess.check_output(cmd + [str(ROOT / "examples/leaf.json"), "--move", "E", "4", "1/11",
                                                 "--brace", "A", "E", "--save", str(saved), "--json"])
            states = json.loads(out)
            self.assertEqual(states["original"]["brace_options"][0]["realized_gain"], 0)
            self.assertEqual(states["moved"]["brace_options"][0]["realized_gain"], 1)
            final = states["braced"]
            self.assertEqual(final["realized_rank"], 7)
            self.assertEqual(json.loads(subprocess.check_output(cmd + [str(saved), "--json"]))["original"], final)


if __name__ == "__main__":
    unittest.main()
