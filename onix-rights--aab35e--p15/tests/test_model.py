from pathlib import Path
import unittest
from xml.etree import ElementTree as ET

from model import audit_xml, markets


EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def fixture(name, *countries):
    file = next(EXAMPLES.glob(name + "-*.xml"))
    return audit_xml(file.read_bytes(), countries, file.name)


class TerritoryExamples(unittest.TestCase):
    def test_world_minus_ca(self):
        us, ca = fixture("01", "US", "CA")
        self.assertEqual([us["status"], ca["status"]], ["exclusive", "missing"])
        self.assertIn("CountriesExcluded", ca["statements"][0]["reason"])

    def test_separate_ca_rights(self):
        ca, gb = fixture("02", "CA", "GB")
        self.assertEqual([ca["status"], gb["status"]], ["non_exclusive", "exclusive"])
        self.assertEqual([t["scope"] for t in ca["statements"]], ["outside", "match"])

    def test_mutual_exclusion_and_order(self):
        file = next(EXAMPLES.glob("03-*.xml"))
        root = ET.fromstring(file.read_bytes())
        detail = root.find(".//{*}PublishingDetail")
        for _ in range(2):
            rows = audit_xml(ET.tostring(root), ["CA", "US"], "swap.xml")
            self.assertEqual([r["status"] for r in rows], ["conflict", "exclusive"])
            hits = rows[0]["statements"]
            self.assertEqual({t["raw_type"] for t in hits}, {"01", "02"})
            self.assertEqual({t["scope"] for t in hits}, {"match"})
            self.assertEqual(len({t["path"] for t in hits}), 2)
            detail[:] = list(reversed(detail))

    def test_published_kobo_example(self):
        ca, br, de = fixture("04", "CA", "BR", "DE")
        self.assertEqual([r["status"] for r in (ca, br, de)],
                         ["exclusive", "exclusive", "not_for_sale"])
        self.assertEqual(ca["statements"][-1]["scope"], "unused")
        self.assertEqual(de["statements"][-1]["scope"], "fallback")

    def test_unresolved_subdivision_is_not_a_countrywide_grant(self):
        us, ca = fixture("05", "US", "CA")
        self.assertEqual(us["status"], "review")
        self.assertEqual(us["statements"][-1]["scope"], "unused")
        self.assertEqual(ca["status"], "not_for_sale")

    def test_market_list(self):
        self.assertEqual(markets("ca, us CA"), ["CA", "US"])
        for invalid in ("", "USA", "ZZ", "CA;US"):
            with self.assertRaises(ValueError):
                markets(invalid)
