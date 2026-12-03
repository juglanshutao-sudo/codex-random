from itertools import product
from pathlib import Path
import unittest

from chamber import ModelError
from contrast import compare
from run import read_json, record


EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
LEFT = (EXAMPLES / "revision-shallow.scxml").read_bytes()
RIGHT = (EXAMPLES / "revision-deep.scxml").read_bytes()
ALPHABET = read_json(EXAMPLES / "alphabet.json")


class ContrastTests(unittest.TestCase):
    def test_search_witness_minimal_by_exhaustion(self):
        report = compare(LEFT, RIGHT, ALPHABET, True)
        witness = report["events"]
        self.assertEqual(witness, ["resume", "proofread", "pause", "resume"])
        for length in range(len(witness)):
            for short in product(ALPHABET, repeat=length):
                left, right = [record(m, list(short))["rows"] for m in (LEFT, RIGHT)]
                self.assertEqual([r["active"] for r in left], [r["active"] for r in right])
        for side, model in (("left", LEFT), ("right", RIGHT)):
            self.assertEqual(report[side], record(model, witness)["rows"][-1])

    def test_trace_skips_noise_and_stops_at_first_divergence(self):
        sequence = ["pause", "resume", "proofread", "pause", "resume", "pause"]
        result = compare(LEFT, RIGHT, sequence, False)
        self.assertEqual(result["events"], sequence[:-1])

    def test_alphabet_closure_budget_and_invalid_input(self):
        self.assertEqual(compare(LEFT, RIGHT, ["pause"], True)["status"], "same-on-alphabet")
        self.assertEqual(compare(RIGHT, RIGHT, ALPHABET, True)["visited_pairs"], 8)
        with self.assertRaisesRegex(ModelError, "inconclusive"):
            compare(LEFT, RIGHT, ALPHABET, True, limit=1)
        with self.assertRaisesRegex(ModelError, "nonempty"):
            compare(LEFT, RIGHT, [], True)

    def test_starting_states_and_observable_actions(self):
        altered_id = RIGHT.replace(b'id="away"', b'id="off"').replace(b'target="away"', b'target="off"')
        self.assertEqual(compare(LEFT, altered_id, [], False)["events"], [])
        log = RIGHT.replace(b'<state id="proof"/>', b'<state id="proof"><onentry><log label="ink"/></onentry></state>')
        self.assertEqual(compare(RIGHT, log, ALPHABET, True, "actions")["events"], ["resume", "proofread"])
        self.assertEqual(compare(RIGHT, log, ALPHABET, True, "active")["status"], "same-on-alphabet")
