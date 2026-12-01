"""Generate the fictional bank export corpus. Re-running is deterministic."""
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
PI = b'<?OFX OFXHEADER="200" VERSION="201" SECURITY="NONE" OLDFILEUID="NONE" NEWFILEUID="NONE"?>\n'


def leaf(parent, tag, value):
    ET.SubElement(parent, tag).text = value


def row(fitid, amount, name, target=None, action=None, **extra):
    fields = dict(TRNTYPE="CREDIT" if not amount.startswith("-") else "DEBIT",
                  DTPOSTED="20260201120000.000[-5:EST]", TRNAMT=amount, FITID=fitid)
    if target is not None:
        fields.update(CORRECTFITID=target, CORRECTACTION=action)
    fields.update(NAME=name, **extra)
    return fields


def statement(accounts, start="20260201", end="20260228"):
    root = ET.Element("OFX")
    son = ET.SubElement(ET.SubElement(root, "SIGNONMSGSRSV1"), "SONRS")
    status = ET.SubElement(son, "STATUS")
    leaf(status, "CODE", "0")
    leaf(status, "SEVERITY", "INFO")
    leaf(son, "DTSERVER", end + "160000")
    leaf(son, "LANGUAGE", "ENG")
    bank = ET.SubElement(root, "BANKMSGSRSV1")
    for i, (acctid, currency, rows, balance) in enumerate(accounts, 1):
        wrapper = ET.SubElement(bank, "STMTTRNRS")
        leaf(wrapper, "TRNUID", str(i))
        status = ET.SubElement(wrapper, "STATUS")
        leaf(status, "CODE", "0")
        leaf(status, "SEVERITY", "INFO")
        stmt = ET.SubElement(wrapper, "STMTRS")
        leaf(stmt, "CURDEF", currency)
        acct = ET.SubElement(stmt, "BANKACCTFROM")
        leaf(acct, "BANKID", "000000001")
        leaf(acct, "ACCTID", acctid)
        leaf(acct, "ACCTTYPE", "CHECKING")
        trns = ET.SubElement(stmt, "BANKTRANLIST")
        leaf(trns, "DTSTART", start)
        leaf(trns, "DTEND", end)
        for record in rows:
            trn = ET.SubElement(trns, "STMTTRN")
            for tag, value in record.items():
                leaf(trn, tag, value)
        ledger = ET.SubElement(stmt, "LEDGERBAL")
        leaf(ledger, "BALAMT", balance)
        leaf(ledger, "DTASOF", end)
    ET.indent(root)
    return b'<?xml version="1.0" encoding="UTF-8"?>\n' + PI + ET.tostring(root, encoding="utf-8") + b'\n'


def main():
    coffee = row("C-7", "-4.25", "Coffee & bagel")
    pay = row("P-9", "1000.10", "Wages")
    fee = row("F-2", "-8.00", "Service charge")
    fix = row("C-8", "-3.95", "Coffee & bagel", "C-7", "REPLACE")
    final = row("C-9", "-3.75", "Coffee & bagel", "C-8", "REPLACE")
    void = row("F-3", "0.00", "Fee waived", "F-2", "DELETE")
    sample = {
        "01-open.ofx": ([("0001", "USD", [coffee, pay, fee], "1037.85"),
                         ("0002", "EUR", [row("C-7", "20.20", "Voucher")], "20.20")], "20260201", "20260210"),
        "02-overlap.ofx": ([("0001", "USD", [pay, fix, void], "1046.15")], "20260201", "20260214"),
        "03-final.ofx": ([("0001", "USD", [final, fix], "1046.35")], "20260201", "20260220"),
        "04-review.ofx": ([("0001", "USD", [
            row("P-9", "1100.10", "Wages"), row("X-1", "12.50", "Delayed refund", "MISSING", "REPLACE"),
            row("A", "-7.50", "Parking"), row("B", "-6.50", "Parking", "A", "REPLACE"),
            row("D", "0.00", "Parking void", "A", "DELETE")], "1046.35")], "20260201", "20260228"),
    }
    # Numerical facts from the two-entry FDX OFX 2.2 §11.14.1 example.
    bank_example = statement([("999988", "USD", [
        dict(TRNTYPE="CHECK", DTPOSTED="20051004", TRNAMT="-200.00", FITID="00002", CHECKNUM="1000"),
        dict(TRNTYPE="ATM", DTPOSTED="20051020", DTUSER="20051020", TRNAMT="-300.00", FITID="00003")],
        "200.29")], "20051001", "20051028").replace(b'VERSION="201"', b'VERSION="220"')
    (ROOT / "examples/reference/section-11-14-1.ofx").write_bytes(bank_example.replace(b"000000001", b"121099999"))
    for name, args in sample.items():
        (ROOT / "examples" / name).write_bytes(statement(*args))


if __name__ == "__main__":
    main()
