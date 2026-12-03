import unittest
import crossing
from test_crossing import cli
from test_witness import sample, verify_in_test


class TeachingTraces(unittest.TestCase):
    def test_cycle_rotates_back_to_initial_pair(self):
        raw = sample("round-robin")
        answer = crossing.solve(crossing.parse(raw))
        witness = answer["witness"]
        self.assertEqual(witness["prefix"]["symbols"], [])
        self.assertEqual(witness["loop"]["left"], ["start","turn-L","turn-R","start"])
        self.assertTrue(verify_in_test(raw, witness))

    def test_different_entry_symbol_does_not_trim_prefix(self):
        raw = sample("round-robin")
        raw["alphabet"].append("once")
        for side in ("left","right"):
            raw[side]["states"].append("outside")
            raw[side]["initial"] = ["outside"]
            raw[side]["transitions"].append(["outside","once","turn-L"])
        witness = crossing.solve(crossing.parse(raw))["witness"]
        self.assertEqual(witness["prefix"]["symbols"], ["once"])
        self.assertTrue(verify_in_test(raw, witness))

    def test_empty_explanation_points_back_to_input(self):
        result = cli("solve", "examples/empty.json", "--text")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('entry: ["A", "start"] --"a"--> ["A", "A"]', result.stdout)
        self.assertIn('internal: ["A", "A"] --"a"--> ["A", "A"]', result.stdout)
        self.assertIn('exit: ["B", "B"] --"a"--> ["dead", "dead"]', result.stdout)
        self.assertIn('left accepting states ["A", "dead"]', result.stdout)
        self.assertIn('blocked at ["dead", "dead"] on "a": left and right', result.stdout)
