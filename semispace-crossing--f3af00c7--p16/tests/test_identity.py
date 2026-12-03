"""Fault-injection regressions for the independently reported SC-01 observation."""
from pathlib import Path
import unittest
from unittest.mock import patch

from crossing import replay
from semispace import Heap

PROGRAM = (Path(__file__).resolve().parents[1] / "examples/identity.heap").read_text()


class IdentityTest(unittest.TestCase):
    def test_original_five_line_program(self):
        r = replay(PROGRAM, 20, verify=True)
        self.assertEqual([s["result"] for s in r["steps"] if s["instruction"] == "read $b"],
                         ["@2", "@22"])

    def test_original_review_mutation(self):
        actual_run = Heap.run

        def force_zero(heap, tokens):
            value = actual_run(heap, tokens)
            return "@0" if tokens[0] == "read" and isinstance(value, str) else value

        with patch.object(Heap, "run", force_zero):
            with self.assertRaisesRegex(AssertionError, "line 3"):
                replay(PROGRAM, 20, verify=True)

    def test_stale_wrong_active_interior_and_scalar_addresses(self):
        actual_run = Heap.run
        for wrong in ["@2", "@20", "@23", "@22tail", 22]:
            with self.subTest(wrong=wrong):
                def corrupt(heap, tokens):
                    value = actual_run(heap, tokens)
                    return wrong if heap.base and tokens == ["read", "$b"] else value
                with patch.object(Heap, "run", corrupt):
                    with self.assertRaisesRegex(AssertionError, "line 5"):
                        replay(PROGRAM, 20, verify=True)
