import json
import unittest

import state_lens as lens
from oracle import verify_certificate
from test_state_lens import cli, LOCKER, JAMMED


def cycle(n, mark=False):
    return {"alphabet": ["x"], "initial": "0",
            "states": {str(i): {"x": {"next": str((i+1) % n),
                                      "out": "end" if mark and i == n-1 else ""}} for i in range(n)}}


class CompactComparison(unittest.TestCase):
    def test_coprime_cycles_exceed_product_budget(self):
        left, right = cycle(509), cycle(503)
        with self.assertRaisesRegex(lens.ModelError, "250000"):
            lens.compare(left, right)
        answer = lens.compare(left, right, compact=True)
        self.assertTrue(answer["equivalent"])
        verify_certificate(left, right, answer["certificate"])
        self.assertEqual(set(answer["certificate"]["left"].values()), {0})

    def test_long_word_and_minimality(self):
        left, right = cycle(1024), cycle(1024, mark=True)
        result = lens.compare(left, right, compact=True)
        # Every other shorter word on this unary alphabet is a strict prefix.
        self.assertEqual(result["word"], ["x"] * 1024)
        self.assertEqual(result["right_trace"][-1]["out"], "end")
        self.assertEqual(len(lens.minimize(right)["classes"]), 1024)
        # Individual positions are distinguished by their first marked output.
        self.assertEqual(len({1024 - int(i) for i in right["states"]}), 1024)
        self.assertEqual(len(lens.minimize(left)["classes"]), 1)

    def test_cli_witness_and_certificate(self):
        for right in [LOCKER, JAMMED]:
            actual = cli("compare", "--compact", LOCKER, right)
            default = cli("compare", LOCKER, right)
            self.assertEqual(actual.returncode, default.returncode)
            answer = json.loads(actual.stdout)
            if right == JAMMED:
                self.assertEqual(answer, json.loads(default.stdout))
            else:
                m = lens.read_model(LOCKER)
                verify_certificate(m, m, answer["certificate"])
