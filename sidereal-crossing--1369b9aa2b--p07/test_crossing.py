import math
from pathlib import Path
import unittest

import crossing as sc

HEADER = ",".join(sc.COLUMNS) + "\n"


def row(star="星", dec=0, sec=120, decision="keep", note="", ident="x"):
    return f"{ident},镜筒,目镜,无,{star},{dec},{sec},{decision},{note}\n"


def report(*rows):
    return sc.read_ledger((HEADER + "".join(rows)).encode())


class LedgerTests(unittest.TestCase):
    def test_reference_equator_and_hemispheres(self):
        fields = [report(row(dec=dec))["cards"][0]["mean_arcmin"] for dec in (0, 60, -60)]
        self.assertAlmostEqual(fields[0], 30.08214, places=4)
        self.assertAlmostEqual(fields[0] / 2, fields[1])
        self.assertEqual(fields[1], fields[2])

    def test_exclusion_stays_auditable(self):
        card = report(row(sec=100, ident="a"), row(sec=120, ident="b"),
                      row(sec=20, ident="c", decision="exclude", note="偏心"))["cards"][0]
        self.assertEqual(card["used"], 2)
        self.assertAlmostEqual(card["mean_arcmin"], 110 * 21600 / sc.DAY_S)
        self.assertAlmostEqual(card["sample_sd_arcmin"], (20/math.sqrt(2))*21600/sc.DAY_S)
        self.assertEqual(card["rows"][-1]["raw"]["seconds"], "20")
        self.assertEqual(card["rows"][-1]["reason"], "偏心")

    def test_no_fabricated_uncertainties(self):
        self.assertIsNone(report(row())["cards"][0]["sample_sd_arcmin"])
        for bad in (row(sec="NaN"), row(sec=0), row(sec=-2), row(dec=90),
                    row(dec=-80), row(sec=4000), row(dec=92), row(decision="exclude")):
            card = report(bad)["cards"][0]
            self.assertEqual(card["state"], "empty")
            self.assertIsNone(card["mean_arcmin"])
        self.assertEqual(report()["cards"], [])

    def test_short_duration(self):
        self.assertTrue(report(row(sec=3))["cards"][0]["rows"][0]["cautions"])

    def test_public_observer_rounding(self):
        cards = sc.read_ledger((Path(__file__).parent/"examples/published.csv").read_bytes())["cards"]
        self.assertEqual(len(cards), 2)
        self.assertEqual([round(c["mean_arcmin"]/60, 2) for c in cards], [1.75, 1.58])

    def test_malformed_structure(self):
        for bad in (HEADER + "x,y\n", HEADER + row() + row(), "bad\n"):
            with self.assertRaises(ValueError):
                sc.read_ledger(bad.encode())


if __name__ == "__main__":
    unittest.main()
