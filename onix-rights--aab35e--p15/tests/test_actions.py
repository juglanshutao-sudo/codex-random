import csv
import io
import json
import unittest
from pathlib import Path

from model import audit_xml
from rights import csv_text, html_text, DATA_BEGIN, DATA_END

ROOT = Path(__file__).resolve().parents[1]


class EditorialAction(unittest.TestCase):
    def test_missing_identifier_preserves_market_rights(self):
        file = "examples/mixed/pacific.xml"
        row = audit_xml((ROOT / file).read_bytes(), ["NZ"], file)[0]
        self.assertTrue(row["needs_action"])
        self.assertEqual(row["action_reasons"], ["missing_reference"])
        self.assertEqual(row["status"], "non_exclusive")
        self.assertEqual((row["file"], row["product"]), (file, 1))
        sheet = next(csv.DictReader(io.StringIO(csv_text([row]))))
        self.assertEqual((sheet["status"], sheet["needs_action"], sheet["action_reasons"]),
                         ("non_exclusive", "true", "missing_reference"))
        self.assertEqual(json.loads(html_text([row]).split(DATA_BEGIN)[1].split(DATA_END)[0]), [row])

    def test_conflict_names_both_claims_in_chinese(self):
        file = "examples/03-conflict.xml"
        matched, clean = audit_xml((ROOT / file).read_bytes(), ["CA", "US"], file)
        self.assertEqual(matched["action_reasons"], ["rights_conflict"])
        self.assertFalse(clean["needs_action"])
        for meaning in ("01 排他授权", "02 非排他授权"):
            self.assertIn(meaning, matched["explanation"])
            self.assertIn(meaning, csv_text([matched]))
