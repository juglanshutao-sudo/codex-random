from pathlib import Path
import json
import subprocess
import sys
import unittest
import xml.etree.ElementTree as ET
from invoice import audit, InputError, CAC, CBC

HERE = Path(__file__).resolve().parent
MIX = (HERE / "fixtures/mixed.xml").read_bytes()
PUB = (HERE / "fixtures/openpeppol-base.xml").read_bytes()


def fail_rules(data):
    return [c["rule"] for c in audit(data)["checks"] if not c["pass"]]


class InvoiceTests(unittest.TestCase):
    def test_public(self):
        r = audit(PUB)
        self.assertEqual(r["status"], "pass")
        self.assertEqual([c["expected"] for c in r["checks"][:2]], ["2800", "-1500"])
        self.assertEqual(r["checks"][-1]["expected"], "1656.25")

    def test_mixed(self):
        r = audit(MIX)
        self.assertEqual(r["status"], "pass")
        self.assertIn("BR-Z-08", [c["rule"] for c in r["checks"]])
        self.assertEqual(r["checks"][-1]["expected"], "17.5")

    def test_payable_error(self):
        self.assertEqual(fail_rules((HERE / "fixtures/payable-error.xml").read_bytes()), ["BR-CO-16"])

    def test_mutated_public(self):
        self.assertEqual(fail_rules(PUB.replace(b">400</", b">399.99</")), ["PEPPOL-EN16931-R120"])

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
        for data, code in [(MIX, 0), (PUB.replace(b">400</", b">399.99</"), 1), (b"<bad", 2)]:
            proc = subprocess.run([sys.executable, str(HERE / "invoice.py"), "--json", "-"], input=data, capture_output=True)
            self.assertEqual(proc.returncode, code)
            self.assertIn("status", json.loads(proc.stdout))
