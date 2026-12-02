from pathlib import Path
import json
import subprocess
import sys
import unittest
import xml.etree.ElementTree as ET
from invoice import audit, InputError, CAC, CBC

HERE = Path(__file__).resolve().parent
MIX = (HERE / "fixtures/mixed.xml").read_bytes()
RETURNS = (HERE / "fixtures/returns.xml").read_bytes()


def fail_rules(data):
    return [c["rule"] for c in audit(data)["checks"] if not c["pass"]]


class InvoiceTests(unittest.TestCase):
    def test_returns(self):
        r = audit(RETURNS)
        self.assertEqual(r["status"], "pass")
        self.assertEqual([c["expected"] for c in r["checks"][:2]], ["204.75", "-35"])
        self.assertEqual(r["checks"][-1]["expected"], "206.4")

    def test_mixed(self):
        r = audit(MIX)
        self.assertEqual(r["status"], "pass")
        self.assertIn("BR-Z-08", [c["rule"] for c in r["checks"]])
        self.assertEqual(r["checks"][-1]["expected"], "17.5")

    def test_payable_error(self):
        self.assertEqual(fail_rules((HERE / "fixtures/payable-error.xml").read_bytes()), ["BR-CO-16"])

    def test_mutated_price(self):
        self.assertEqual(fail_rules(RETURNS.replace(b">22.75</", b">22.74</")), ["PEPPOL-EN16931-R120"])

    def test_precision(self):
        for val in [b"NaN", b"1e2", b"10.001"]:
            with self.subTest(val=val), self.assertRaises(InputError):
                audit(MIX.replace(b">17.50</", b">" + val + b"</"))

    def test_duplicate_category(self):
        doc = ET.fromstring(MIX)
        tt = doc.find(CAC+"TaxTotal")
        tt.append(tt.find(CAC+"TaxSubtotal"))
        with self.assertRaisesRegex(InputError, "repeated"):
            audit(ET.tostring(doc))

    def test_outside_profile(self):
        for doc in [b"<Invoice/>", MIX.replace(b">20</cbc:Percent>", b">0</cbc:Percent>"),
                    MIX.replace(b'currencyID="EUR"', b'currencyID="USD"', 1),
                    b'<!DOCTYPE Invoice []>' + MIX,
                    MIX.replace(b'>4</cbc:BaseQuantity>', b'>0</cbc:BaseQuantity>')]:
            with self.assertRaises(InputError):
                audit(doc)

    def test_cli(self):
        for data, code in [(MIX, 0), (RETURNS.replace(b">22.75</", b">22.74</"), 1), (b"<bad", 2)]:
            proc = subprocess.run([sys.executable, str(HERE / "invoice.py"), "--json", "-"], input=data, capture_output=True)
            self.assertEqual(proc.returncode, code)
            self.assertIn("status", json.loads(proc.stdout))

    def test_out_of_scope_paths(self):
        for parent, tag in [("InvoiceLine", CAC + "TaxTotal"), ("InvoiceLine", CAC + "WithholdingTaxTotal"),
                            ("TaxTotal", CBC + "RoundingAmount"),
                            ("LegalMonetaryTotal", CBC + "WithholdingTaxTotalAmount")]:
            with self.subTest(parent=parent, tag=tag):
                root = ET.fromstring(MIX)
                ET.SubElement(root.find(CAC + parent), tag)
                with self.assertRaisesRegex(InputError, parent + ".*" + tag.split("}")[-1]):
                    audit(ET.tostring(root))

    def test_signed_inputs_replay(self):
        from decimal import Decimal
        from copy import deepcopy
        doc = ET.fromstring(MIX)
        allowance = doc.find(CAC + "AllowanceCharge")
        charge = deepcopy(allowance)
        charge.find(CBC + "ChargeIndicator").text = "1"
        charge.find(CBC + "Amount").text = "3.20"
        doc.append(charge)
        mt = doc.find(CAC + "LegalMonetaryTotal")
        ET.SubElement(mt, CBC + "ChargeTotalAmount", {"currencyID": "EUR"}).text = "3.20"
        checks = audit(ET.tostring(doc))["checks"]
        row, = (r for r in checks if r["rule"] == "BR-S-08")
        self.assertEqual(sum(Decimal(t["value"]) * t["sign"] for t in row["inputs"]), Decimal("19.48"))
        self.assertEqual([t["role"] for t in row["inputs"]], ["line-net", "allowance", "charge"])
        self.assertEqual([t["charge_indicator"]["value"] for t in row["inputs"][1:]], ["false", "1"])

    def test_reference_tolerance_uses_unrounded_target(self):
        for stated, within in [(b"18.28", True), (b"18.29", True), (b"18.30", False)]:
            doc = MIX.replace(b">18.28<", b">" + stated + b"<")
            check = next(c for c in audit(doc)["checks"] if c["rule"].endswith("R120"))
            self.assertEqual(check["pass"], stated == b"18.28")
            self.assertEqual(check["reference_comparison"]["unrounded_target"], "18.275")
            self.assertEqual(check["reference_comparison"]["within_tolerance"], within)
        for stated, within in [(b"1.97", False), (b"1.98", True), (b"2.02", True), (b"2.03", False)]:
            doc = MIX.replace(b">2</cbc:Amount>", b">" + stated + b"</cbc:Amount>")
            check = next(c for c in audit(doc)["checks"] if c["rule"].endswith("R040"))
            self.assertEqual(check["reference_comparison"]["within_tolerance"], within)

    def test_discount_price_precision_and_missing_gross(self):
        root = ET.fromstring(MIX)
        price = root.find(CAC + "InvoiceLine").find(CAC + "Price")
        ac = ET.SubElement(price, CAC + "AllowanceCharge")
        ET.SubElement(ac, CBC + "ChargeIndicator").text = "false"
        ET.SubElement(ac, CBC + "Amount", {"currencyID": "EUR"}).text = "0.12345"
        gross = ET.SubElement(ac, CBC + "BaseAmount", {"currencyID": "EUR"})
        gross.text = "23.82345"
        self.assertEqual(fail_rules(ET.tostring(root)), [])
        gross.text = "24.82345"
        report = audit(ET.tostring(root))
        bad, = [c for c in report["checks"] if not c["pass"]]
        self.assertEqual((bad["rule"], bad["expected"], bad["delta"]), ("PEPPOL-EN16931-R046", "24.7", "-1"))
        price.find(CAC + "AllowanceCharge").remove(gross)
        report = audit(ET.tostring(root))
        self.assertEqual(report["status"], "pass")
        self.assertEqual(len(report["notes"]), 1)
