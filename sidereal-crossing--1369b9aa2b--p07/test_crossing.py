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

    def test_unassigned_optics_never_pool(self):
        sample = Path(__file__).parent / "examples/setup-audit.csv"
        audit = sc.read_ledger(sample.read_bytes())
        self.assertEqual([e["raw"]["seconds"] for e in audit["unassigned"]], ["424", "212", "606"])
        self.assertTrue(all(e["state"] == "invalid" for e in audit["unassigned"]))
        self.assertEqual(len(audit["cards"]), 1)
        card = audit["cards"][0]
        self.assertEqual(card["setup"]["accessories"], "无")
        self.assertEqual((card["used"], card["total"]), (2, 2))
        self.assertAlmostEqual(card["mean_arcmin"],
                               300 * 21600 / sc.DAY_S * math.cos(math.radians(9)))
        unassigned = report(row().replace(",目镜,", ",  ,"))
        self.assertEqual(unassigned["cards"], [])
        self.assertIn("光路待补", sc.text_cards(unassigned))

    def test_spherical_geometry_against_cartesian_vectors(self):
        # Independent oracle: atan2 of cross-product magnitude and dot product.
        for dec, elapsed, bound in ((0, 120, 5), (70, 3400, 30), (-70, 3400, 30), (9, 424, 5)):
            star = math.radians(dec)
            h = math.pi * elapsed / sc.DAY_S
            x, y, z = math.cos(star)*math.cos(h), math.cos(star)*math.sin(h), math.sin(star)
            def oracle(axis_deg):
                a, b = math.cos(math.radians(axis_deg)), math.sin(math.radians(axis_deg))
                cross = math.sqrt((b*y)**2 + (b*x-a*z)**2 + (a*y)**2)
                return 120 * math.degrees(math.atan2(cross, a*x+b*z))
            nominal = elapsed * 21600/sc.DAY_S * math.cos(star)
            g = sc.geometry(dec, elapsed, nominal, bound)
            lo, hi = g["offset_interval_arcmin"]
            self.assertAlmostEqual(g["centered_diameter_arcmin"], oracle(dec), places=9)
            samples = [oracle(dec + (2*i/2000-1)*bound/60) for i in range(2001)]
            self.assertLessEqual(lo, min(samples)+1e-10)
            self.assertLessEqual(max(samples), hi+1e-10)
            self.assertAlmostEqual(hi, max(samples), places=8)
            self.assertAlmostEqual(lo, min(samples), places=4)

    def test_common_bounds_and_missing_assumption(self):
        data = (HEADER + row(ident="a") + row(ident="b", sec=119.5)
                + row(ident="cloud", sec=80, decision="exclude", note="云")).encode()
        self.assertEqual(sc.read_ledger(data)["cards"][0]["common_diameter"]["status"], "unavailable")
        for bound, status in [(0, "inconsistent"), (2, "compatible")]:
            card = sc.read_ledger(data, bound)["cards"][0]
            self.assertEqual(card["common_diameter"]["status"], status)
            self.assertNotIn("geometry", card["rows"][-1])
            if bound == 0:
                self.assertGreater(card["common_diameter"]["gap_arcmin"], 0.12)
            else:
                ranges = [e["geometry"]["offset_interval_arcmin"] for e in card["rows"][:2]]
                self.assertEqual(card["common_diameter"]["interval_arcmin"],
                                 [max(x[0] for x in ranges), min(x[1] for x in ranges)])

    def test_unsupported_geometry_and_invalid_options(self):
        data = (HEADER + row(dec=30)).encode()
        for bound in [-1, float("nan"), float("inf"), 5401]:
            with self.assertRaises(ValueError):
                sc.read_ledger(data, bound)
        card = sc.read_ledger(data, 5400)["cards"][0]
        self.assertEqual(card["rows"][0]["geometry"]["status"], "field_reaches_hemisphere")
        self.assertEqual(card["common_diameter"]["status"], "unavailable")
        self.assertEqual(card["used"], 1)

    def test_malformed_structure(self):
        for bad in (HEADER + "x,y\n", HEADER + row() + row(), "bad\n"):
            with self.assertRaises(ValueError):
                sc.read_ledger(bad.encode())


if __name__ == "__main__":
    unittest.main()
