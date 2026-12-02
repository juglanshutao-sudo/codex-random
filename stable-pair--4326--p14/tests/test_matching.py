import copy
import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from oracle import allocations, blockers, enumerate_stable
from stable_pair import audit, compare, read_json, replay, solve, validate_profile

PROFILE = read_json(ROOT / "fixtures/studio.json")


def score(prefs, partner):
    return prefs.index(partner) if partner is not None else len(prefs)


class MatchingTests(unittest.TestCase):
    def test_two_extremes_and_all_witnesses(self):
        comparison = compare(PROFILE)
        self.assertFalse(comparison["unique"])
        self.assertEqual(len(comparison["left_proposes"]), 5)
        for key in ("left_proposes", "right_proposes"):
            report = audit(PROFILE, comparison[key])
            self.assertTrue(report["stable"])
            self.assertEqual(report["unmatched_left"], ["荷"])
            self.assertEqual(report["unmatched_right"], ["织物"])
        result = audit(PROFILE, read_json(ROOT / "fixtures/candidate.json"))
        proofs = {tuple(w["pair"]): w for w in result["blocking_pairs"]}
        self.assertEqual(set(proofs), {("柏", "装帧"), ("柏", "版画"), ("竹", "摄影")})
        self.assertEqual(proofs["柏", "版画"]["right"], {"current": "安", "current_rank": 2, "witness_rank": 1})
        self.assertIsNone(proofs["竹", "摄影"]["left"]["current_rank"])

    def test_unequal_empty_and_same_name_across_sides(self):
        for profile in ({"left": {}, "right": {}}, {"left": {}, "right": {"x": []}},
                        {"left": {"x": ["x"], "y": []}, "right": {"x": ["x"]}}):
            validate_profile(profile)
            self.assertTrue(compare(profile)["unique"])
            for side in profile:
                run = solve(profile, side)
                self.assertEqual(replay(profile, run)["held_pairs"], run["pairs"])
                self.assertTrue(audit(profile, run["pairs"])["stable"])

    def test_all_decisions_and_replay(self):
        profile = {"left": {"A": ["X", "Y"], "B": ["X"], "C": ["X"]},
                   "right": {"X": ["B", "A", "C"], "Y": []}}
        run = solve(profile, "left")
        self.assertEqual([e["decision"] for e in run["events"]], ["hold", "replace", "reject", "unlisted"])
        for step, pairs in enumerate(([], [["A", "X"]], [["B", "X"]], [["B", "X"]], [["B", "X"]])):
            self.assertEqual(replay(profile, run, step)["held_pairs"], pairs)
        for change in ("from", "to", "previous", "decision"):
            changed = copy.deepcopy(run)
            changed["events"][-1][change] = 1
            with self.assertRaises(ValueError):
                replay(profile, changed, 0)
        for patch in ({"events": run["events"][:-1]}, {"pairs": []}, {"profile_sha256": "wrong"}):
            with self.assertRaises(ValueError):
                replay(profile, {**run, **patch})
        with self.assertRaises(ValueError):
            replay(profile, run, 100)

    def test_invalid_profiles_and_allocations(self):
        for prefs in (["未知"], ["版画", "版画"], [["版画"]], "版画", [None]):
            invalid = copy.deepcopy(PROFILE)
            invalid["left"]["安"] = prefs
            with self.assertRaises(ValueError):
                validate_profile(invalid)
        for pairs in ({"安": "版画"}, [["荷", "织物"]], [["安", "版画"], ["柏", "版画"]],
                      [["安", "版画"], ["安", "装帧"]], [["未知", "木作"]], [[[], None]], [["安"]]):
            with self.assertRaises(ValueError):
                audit(PROFILE, pairs)
        with self.assertRaises(ValueError):
            enumerate_stable({"left": {str(i): [] for i in range(8)}, "right": {}})

    def test_every_incomplete_two_by_two_market(self):
        rankings = {}
        for names in (("a", "b"), ("x", "y")):
            rankings[names] = [list(p) for size in range(3) for p in itertools.permutations(names, size)]
        for a, b, x, y in itertools.product(rankings["x", "y"], rankings["x", "y"],
                                             rankings["a", "b"], rankings["a", "b"]):
            profile = {"left": {"a": a, "b": b}, "right": {"x": x, "y": y}}
            stable = []
            for pairs in allocations(profile):
                expected = blockers(profile, pairs)
                output = audit(profile, [list(p) for p in pairs])
                self.assertEqual(expected, {tuple(w["pair"]) for w in output["blocking_pairs"]})
                if not expected:
                    stable.append(pairs)
            comp = compare(profile)
            self.assertEqual(comp["unique"], len(stable) == 1)
            for side in profile:
                run = solve(profile, side)
                self.assertEqual(replay(profile, run)["held_pairs"], run["pairs"])
                self.assertIn([tuple(pair) for pair in run["pairs"]], stable)
                for person, prefs in profile[side].items():
                    def rank_in(solution):
                        partners = dict(solution if side == "left" else ((r, l) for l, r in solution))
                        return score(prefs, partners.get(person))
                    self.assertEqual(rank_in(run["pairs"]), min(rank_in(s) for s in stable))

    def test_cli_and_input_errors(self):
        def invoke(*args):
            return subprocess.run([sys.executable, "-B", str(ROOT / "stable_pair.py"), *map(str, args)],
                                  capture_output=True, text=True)
        with tempfile.TemporaryDirectory() as directory:
            filename = Path(directory) / "saved.json"
            fixture = ROOT / "fixtures/studio.json"
            export = invoke("solve", fixture, "--side", "right")
            self.assertEqual(export.returncode, 0)
            filename.write_text(export.stdout)
            replayed = invoke("replay", fixture, filename, "--step", "2")
            self.assertEqual(json.loads(replayed.stdout)["step"], 2)
            filename.write_text(json.dumps(json.loads(export.stdout)["pairs"]))
            self.assertEqual(invoke("audit", fixture, filename).returncode, 0)
            self.assertEqual(invoke("audit", fixture, ROOT / "fixtures/candidate.json").returncode, 1)
            for text in ('{"left":{}, "left":{}, "right":{}}', "NaN", "[", "null"):
                filename.write_text(text)
                error = invoke("compare", filename)
                self.assertEqual(error.returncode, 2)
                self.assertIn("输入错误", error.stderr)
                self.assertEqual(error.stdout, "")
            self.assertEqual(invoke("compare", Path(directory) / "missing").returncode, 2)


if __name__ == "__main__":
    unittest.main()
