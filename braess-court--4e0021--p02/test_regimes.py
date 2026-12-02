from fractions import Fraction as F
import unittest

from court import compare, read_network
from regimes import partition


class DemandRegimes(unittest.TestCase):
    def test_known_zero_and_entire_harm_interval(self):
        doc = read_network("fixtures/diamond.json")
        rows = partition(doc, F(1, 8), F(3))
        self.assertEqual(rows[0]["low"], F(1, 8))
        self.assertEqual(rows[-1]["high"], F(3))
        harm = [r for r in rows if r["interior"] == "harm"]
        self.assertEqual((harm[0]["low"], harm[-1]["high"]), (F(2, 3), F(2)))
        self.assertEqual(harm[0]["delta_low"], 0)
        self.assertEqual(harm[-1]["delta_high"], 0)

    def test_asymmetric_certificates_between_breaks(self):
        doc = read_network("fixtures/diamond.json")
        doc["edges"][1]["base"] = "5/4"
        doc["edges"][3]["slope"] = "2/3"
        rows = partition(doc, F(1, 8), F(3))
        for i, row in enumerate(rows):
            if i:
                self.assertEqual(rows[i-1]["high"], row["low"])
                self.assertEqual(rows[i-1]["delta_high"], row["delta_low"])
            for t in [F(1, 7), F(1, 2), F(6, 7)]:
                d = (1-t)*row["low"] + t*row["high"]
                observed = compare(dict(doc, demand=d))["mean_equilibrium_change"]
                self.assertEqual(observed, (1-t)*row["delta_low"] + t*row["delta_high"])
