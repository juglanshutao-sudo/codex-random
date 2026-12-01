"""Mutate one field of a published witness at a time."""
import copy
import json
from pathlib import Path
import unittest

from verify import oracle, verify_certificate


class CertificateTests(unittest.TestCase):
    def test_corruption_detection(self):
        source = Path(__file__).parent / "evidence" / "v1" / "first.json"
        original = json.loads(source.read_text())["strict"]
        weights = tuple(original["weights"])
        h = original["stages"][0]["h"]
        states = list(oracle(weights))
        args = (weights, h, states[h-3], states[h-2])
        verify_certificate("strict", original, *args)
        for defect in ("empty", "short", "long", "residues", "winners", "priorities"):
            with self.subTest(defect=defect):
                data = copy.deepcopy(original)
                if defect == "empty":
                    data["stages"] = []
                elif defect == "short":
                    data["stages"].pop()
                elif defect == "long":
                    data["stages"].append(data["stages"][0])
                elif defect == "residues":
                    data["stages"][0]["residues"][0] += 1
                elif defect == "winners":
                    data["Webster_round_winners"][0] = "A"
                else:
                    data["Webster_priorities_at_h"][0] = "0/0"
                with self.assertRaises(ValueError):
                    verify_certificate("strict", data, *args)
