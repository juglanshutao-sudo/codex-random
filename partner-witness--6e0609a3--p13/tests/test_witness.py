import contextlib
import copy
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from audit import verify
from matching import Invalid, Profile, atlas, certificate, force
from partner_witness import load, main
from v0_probe import discover, stable_permutations

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples"


class SupportTests(unittest.TestCase):
    def setUp(self):
        self.data = load(EX / "holes.json")
        self.profile = Profile(self.data)

    def test_hole_and_intermediate(self):
        result = atlas(self.profile)
        self.assertEqual(result["partners"]["C"], ["w", "x", "z"])
        self.assertEqual([result["extremes"][k]["matching"]["C"] for k in ("left", "right")], ["w", "z"])
        self.assertEqual(verify(self.profile, result), 16)
        self.assertEqual(result, load(EX / "holes-atlas.json"))
        self.assertEqual(self.data, discover()[0])
        self.assertEqual(len(list(stable_permutations(self.data))), 3)

    def test_contested_residual_is_perfect_only_without_stability(self):
        profile = Profile(load(EX / "contested.json"))
        d = certificate(profile, "D", "w")
        self.assertEqual(d["decision"]["unmatched_left"], ["C"])
        self.assertIn(["C", "x", "C"], d["decision"]["proposals"])
        self.assertEqual(verify(profile, d), 1)
        candidate = {"D": "w", "A": "y", "B": "z", "C": "x"}
        blockers = {(v["left"], v["right"]) for v in profile.blockers(candidate)}
        self.assertEqual(blockers, {("B", "x")})
        self.assertTrue(all(m["D"] != "w" for m in stable_permutations({"left":profile.left, "right":profile.right})))

    def test_unique_singleton_and_repeated_side_names(self):
        result = atlas(Profile(load(EX / "unique.json")))
        self.assertEqual(result["partners"], {"A": ["x"], "B": ["y"]})
        data = {"left": {"甲": ["甲"]}, "right": {"甲": ["甲"]}}
        profile = Profile(data)
        self.assertEqual(force(profile, "甲", "甲")["matching"], {"甲": "甲"})
        self.assertEqual(verify(profile, atlas(profile)), 1)

    def test_wrong_witness_and_wrong_forced_pair(self):
        report = certificate(self.profile, "C", "x")
        report["decision"]["pair"] = ["C", "y"]
        with self.assertRaisesRegex(Invalid, "omits"):
            verify(self.profile, report)
        report["decision"]["matching"] = load(EX / "unstable.json")
        with self.assertRaisesRegex(Invalid, "blocking"):
            verify(self.profile, report)

    def test_rejection_tampering(self):
        profile = Profile(load(EX / "contested.json"))
        report = certificate(profile, "D", "w")
        cases = {"must_beat_left": [], "proposals": [["A", "y", None]], "unmatched_left": [],
                 "unmatched_right": [], "partial_matching": {}, "status": "maybe"}
        for field, replacement in cases.items():
            with self.subTest(field=field), self.assertRaises(Invalid):
                altered = copy.deepcopy(report)
                altered["decision"][field] = replacement
                verify(profile, altered)
        for index, step in [(2, ["C", "x", "B"]), (1, ["B", "z", None]), (1, ["A", "y", "A"])]:
            with self.subTest(step=step), self.assertRaises(Invalid):
                altered = copy.deepcopy(report)
                altered["decision"]["proposals"][index] = step
                verify(profile, altered)

    def test_atlas_tampering(self):
        for name in ("missing", "duplicate", "graph", "extreme", "hash"):
            with self.subTest(name=name), self.assertRaises(Invalid):
                report = atlas(self.profile)
                if name == "missing":
                    report["decisions"].pop()
                elif name == "duplicate":
                    report["decisions"][-1] = report["decisions"][0]
                elif name == "graph":
                    report["partners"]["C"].append("y")
                elif name == "extreme":
                    report["extremes"]["right"]["proposals"].pop()
                else:
                    report["profile_sha256"] = "0" * 64
                verify(self.profile, report)

    def test_validation(self):
        for row in (["w","w","y","z"], ["w"], ["w","x","y","?"], "wxyz", ["w","x",["y"],"z"]):
            with self.subTest(row=row), self.assertRaises(Invalid):
                Profile({**self.data, "left": {**self.data["left"], "A": row}})
        for obj in ([], {"left":{}, "right":{}}, {**self.data, "right": {"w":[]}}):
            with self.subTest(obj=obj), self.assertRaises(Invalid):
                Profile(obj)
        with self.assertRaises(Invalid):
            self.profile.blockers({"A": "w", "B": "w", "C": "y", "D": "z"})
        with self.assertRaises(Invalid):
            force(self.profile, "missing", "w")

    def test_cli_roundtrip_and_errors(self):
        def run(*args):
            stdout, stderr = StringIO(), StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                code = main(list(map(str, args)))
            return code, stdout.getvalue(), stderr.getvalue()
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.json"
            source = EX / "holes.json"
            for cmd in (("map", source), ("pair", source, "C", "y"), ("pair", source, "C", "x")):
                self.assertEqual(run(*cmd, "-o", path)[0], 0)
                code, output, _ = run("verify", source, path)
                self.assertEqual(code, 0)
                self.assertTrue(json.loads(output)["verified"])
            code, output, _ = run("check", source, EX / "unstable.json")
            self.assertEqual(code, 1)
            self.assertEqual(json.loads(output)["blocking_pairs"][0]["left"], "B")
            self.assertEqual(run("pair", source, "?", "y")[0], 2)
            path.write_text('{"left":1,"left":2}')
            self.assertIn("duplicate", run("map", path)[2])
            path.write_text("{")
            self.assertEqual(run("map", path)[0], 2)
            self.assertEqual(run("map", path, "-o", path)[0], 2)
            self.assertEqual(path.read_text(), "{")
            path.write_text('{"format":"partner-witness/1"}')
            self.assertEqual(run("verify", source, path)[0], 2)
