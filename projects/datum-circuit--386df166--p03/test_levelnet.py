import copy
import json
from pathlib import Path
import unittest
from levelnet import Network, adjust

EXAMPLES = Path(__file__).parent / "examples"


def fixture(name):
    return json.loads((EXAMPLES / f"{name}.json").read_text())


class SurveyChecks(unittest.TestCase):
    def test_hand_solution(self):
        out = adjust(Network(fixture("triangle")))
        self.assertAlmostEqual(out["heights_m"]["B"], 100.999)
        self.assertAlmostEqual(out["heights_m"]["C"], 102.995)
        for d, want in zip(out["diagnostics"], (1., 4., 9.)):
            self.assertAlmostEqual(d["residual_mm"], want)
        self.assertAlmostEqual(sum(d["redundancy"] for d in out["diagnostics"]), 1.)

    def test_bridge_and_injected_gross_error(self):
        survey = fixture("field")
        before = adjust(Network(survey))
        survey["edges"][3]["dh_m"] += .012
        after = adjust(Network(survey))
        self.assertAlmostEqual(after["heights_m"]["E"] - before["heights_m"]["E"], .012)
        self.assertIsNone(after["diagnostics"][3]["z"])
        for a, b in zip(before["diagnostics"], after["diagnostics"]):
            self.assertAlmostEqual(a["residual_mm"], b["residual_mm"])

    def test_precise_parallel_edge_remains_testable(self):
        diagnostics = adjust(Network(fixture("parallel")))["diagnostics"]
        self.assertTrue(0. < diagnostics[0]["redundancy"] < 1e-12)
        for d in diagnostics:
            self.assertAlmostEqual(abs(d["z"]), 5., places=9)

    def test_tree_only_has_no_testable_observations(self):
        survey = fixture("triangle")
        survey["edges"].pop()
        out = adjust(Network(survey))
        self.assertEqual(out["degrees_of_freedom"], 0)
        for d in out["diagnostics"]:
            self.assertEqual((d["redundancy"], d["z"]), (0., None))

    def test_second_connection_ties_in_blunder_ranking(self):
        survey = fixture("field")
        survey["edges"].append({"id": "BE", "from": "B", "to": "E",
                                "dh_m": -.890, "sigma_mm": .9})
        out = adjust(Network(survey))
        d = {obs["edge"]: obs for obs in out["diagnostics"]}
        self.assertGreater(abs(d["DE"]["z"]), 3)
        self.assertAlmostEqual(abs(d["DE"]["z"]), abs(d["BE"]["z"]))
        self.assertAlmostEqual(sum(a["redundancy"] for a in d.values()), out["degrees_of_freedom"])
        for e in survey["edges"]:
            dh = out["heights_m"][e["to"]] - out["heights_m"][e["from"]]
            self.assertAlmostEqual((e["dh_m"] - dh) * 1000, d[e["id"]]["residual_mm"])

    def test_translation_and_reversal(self):
        survey = fixture("field")
        original = adjust(Network(survey))
        survey["height_m"] += 25.
        for edge in survey["edges"]:
            edge["from"], edge["to"] = edge["to"], edge["from"]
            edge["dh_m"] *= -1
        other = adjust(Network(survey))
        for n, h in original["heights_m"].items():
            self.assertAlmostEqual(other["heights_m"][n], h + 25)
        for a, b in zip(original["diagnostics"], other["diagnostics"]):
            self.assertAlmostEqual(a["residual_mm"], -b["residual_mm"])

    def test_invalid_survey(self):
        original = fixture("field")
        for field, value in (("sigma_mm", 0), ("from", "unknown"), ("dh_m", float("nan"))):
            bad = copy.deepcopy(original)
            bad["edges"][1][field] = value
            with self.assertRaises(ValueError):
                Network(bad)
        original["nodes"].append("unreachable")
        with self.assertRaisesRegex(ValueError, "Disconnected"):
            Network(original)


if __name__ == "__main__":
    unittest.main()
