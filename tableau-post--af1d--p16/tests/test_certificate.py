"""A certificate describes a mathematical witness, which need not be unique."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from post import check_saved_certificate
from tableau import InvalidInput, certificate, forward, reverse

SAMPLE = Path(__file__).resolve().parents[1] / "examples/mailroom.pair.json"


class SemanticWitness(unittest.TestCase):
    def setUp(self):
        self.doc = json.loads(SAMPLE.read_text())
        self.word = reverse(self.doc["P"], self.doc["Q"])
        self.expected = certificate(self.word, self.doc["P"], self.doc["Q"])

    def test_equal_optima(self):
        proof = deepcopy(self.expected)
        proof["weakly_increasing_positions"] = [2, 4, 5, 6]
        proof["strictly_decreasing_positions"] = [1, 4, 7]
        check_saved_certificate(self.word, self.expected, proof)

    def test_invalid_semantics(self):
        for field, invalid in (
            ("weakly_increasing_positions", [
                [2, 4, 5], [2, 4, 5, True], [2, 4, 5, 6.0], [0, 4, 5, 6],
                [2, 5, 4, 6], [2, 4, 4, 6], [2, 4, 5, 10], [2, 4, 5, 7],
            ]),
            ("strictly_decreasing_positions", [[1, 4, 5], [4, 5, 7], [1, 4]]),
            ("growth_cells", [list(reversed(self.expected["growth_cells"]))]),
            ("shape", [[4, 3, 1], [4, 3, 2.0]]),
        ):
            for value in invalid:
                with self.subTest(field=field, value=value), self.assertRaises(InvalidInput):
                    check_saved_certificate(self.word, self.expected, dict(self.expected, **{field: value}))

    def test_empty_and_equal(self):
        for word in ([], ["a"] * 8):
            proof = certificate(word, *forward(word))
            if word:
                proof["strictly_decreasing_positions"] = [1]
            check_saved_certificate(word, certificate(word, *forward(word)), proof)
