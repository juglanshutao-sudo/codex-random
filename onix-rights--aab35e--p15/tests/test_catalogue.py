import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from model import audit_xml
from rights import DATA_BEGIN, DATA_END


ROOT = Path(__file__).resolve().parents[1]
MIXED = ["examples/03-conflict.xml", "examples/mixed/atlantic.xml", "examples/mixed/pacific.xml"]


def exports(inputs, out):
    result = subprocess.run([sys.executable, "rights.py", "audit", *map(str, inputs), "--countries",
                             "CA,NZ", "--out", str(out)], cwd=ROOT, check=True, capture_output=True)
    assert b"product/country rows" in result.stdout
    data = json.loads((out / "audit.json").read_text(encoding="utf-8"))
    browser = json.loads((out / "review.html").read_text(encoding="utf-8").split(DATA_BEGIN)[1].split(DATA_END)[0])
    with (out / "markets.csv").open(encoding="utf-8", newline="") as file:
        sheet = list(csv.DictReader(file))
    return data, sheet, browser


class MixedCatalogue(unittest.TestCase):
    def test_three_exports_agree_on_each_row(self):
        with tempfile.TemporaryDirectory() as tmp:
            data, sheet, browser = exports(MIXED, Path(tmp))
        self.assertEqual(data, browser)
        self.assertEqual(len(data), len(sheet))
        self.assertEqual(len(data), 10)
        self.assertEqual(sum(r["needs_action"] for r in data), 7)
        for row, cell in zip(data, sheet):
            self.assertEqual((row["file"], row["product"], row["record_reference"], row["country"], row["status"]),
                             (cell["input"], int(cell["product"]), cell["RecordReference"], cell["country"], cell["status"]))
            self.assertEqual(cell["needs_action"] == "true", row["needs_action"])
            self.assertEqual([r for r in cell["action_reasons"].split(" | ") if r], row["action_reasons"])
            self.assertEqual(json.loads(cell["reference_occurrences"]), row["reference_occurrences"])
            self.assertEqual(cell["explanation"], row["explanation"])
        grouped = {reason: [r for r in data if reason in r["action_reasons"]]
                   for reason in ("missing_reference", "duplicate_reference", "rights_conflict")}
        self.assertEqual([len(group) for group in grouped.values()], [2, 4, 2])
        double = next(r for r in data if len(r["action_reasons"]) == 2)
        self.assertEqual((double["record_reference"], double["country"], double["status"]),
                         ("SHARED-17", "CA", "conflict"))
        self.assertEqual(double["reference_occurrences"], [{"file": MIXED[1], "product": 1},
                                                          {"file": MIXED[2], "product": 2}])
        self.assertEqual([s["raw_type"] for s in double["statements"]], ["01", "02"])
        row = next(r for r in data if r["country"] == "NZ" and r["record_reference"] == "ATLANTIC-ROW")
        self.assertEqual((row["status"], row["statements"][-1]["scope"]), ("not_for_sale", "fallback"))

    def test_same_file_duplicate_is_by_product_not_market(self):
        file = "examples/mixed/atlantic.xml"
        xml = (ROOT / file).read_text().replace("ATLANTIC-ROW", "SHARED-17")
        rows = audit_xml(xml, ["CA", "NZ"], file)
        for row in rows:
            self.assertEqual(row["action_reasons"], ["duplicate_reference"])
            self.assertEqual([x["product"] for x in row["reference_occurrences"]], [1, 2])
        with tempfile.TemporaryDirectory() as tmp:
            data, _, _ = exports([file, ROOT / file], Path(tmp))
            self.assertEqual(len(data), 4)
            self.assertFalse(any(r["needs_action"] for r in data))

    def test_fix_sources_then_reaudit(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            fixed = []
            for original in MIXED:
                xml = (ROOT / original).read_text(encoding="utf-8")
                if original == MIXED[2]:
                    xml = xml.replace("<Product>", "<Product><RecordReference>NZ-NEW</RecordReference>", 1)
                    xml = xml.replace("SHARED-17", "PACIFIC-17")
                if original in (MIXED[0], MIXED[2]):
                    xml = xml.replace("</RegionsIncluded>", "</RegionsIncluded><CountriesExcluded>CA</CountriesExcluded>")
                dest = folder / Path(original).name
                dest.write_text(xml, encoding="utf-8")
                fixed.append(dest)
            data, sheet, browser = exports(fixed, folder / "fixed")
            self.assertEqual(data, browser)
            self.assertEqual(len(data), 10)
            self.assertTrue(all(not row["needs_action"] for row in data))
            self.assertTrue(all(cell["needs_action"] == "false" for cell in sheet))
            fixed_nz = next(r for r in data if r["record_reference"] == "NZ-NEW" and r["country"] == "NZ")
            self.assertEqual(fixed_nz["status"], "non_exclusive")
