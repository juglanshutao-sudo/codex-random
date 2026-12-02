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
