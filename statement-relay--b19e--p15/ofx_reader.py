"""Read the UTF-8, bank-only subset identified in README; keep original bytes in the archive."""
from collections import namedtuple
from datetime import date
from decimal import Decimal
import re
import xml.etree.ElementTree as ET

Account = namedtuple("Account", "bankid branchid acctid accttype")
ACCOUNT_TYPES = {"CHECKING", "SAVINGS", "MONEYMRKT", "CREDITLINE", "CD"}
TYPES = set("CREDIT DEBIT INT DIV FEE SRVCHG DEP ATM POS XFER CHECK PAYMENT CASH DIRECTDEP DIRECTDEBIT REPEATPMT OTHER".split())
OPTIONAL = set("DTUSER DTAVAIL CORRECTFITID CORRECTACTION SPNAME SRVRTID CHECKNUM REFNUM SIC PAYEEID NAME MEMO".split())
REQUIRED = {"DTPOSTED", "FITID", "TRNTYPE", "TRNAMT"}


def single(parent, tag, required=True):
    children = parent.findall(tag)
    if len(children) == 1:
        return children[0]
    if not children and not required:
        return None
    raise ValueError(f"{parent.tag} requires {'one' if required else 'at most one'} {tag} (found {len(children)})")


def leaf(parent, tag, required=True):
    element = single(parent, tag, required)
    if element is None:
        return ""
    value = (element.text or "").strip()
    if not value or len(element) or element.attrib:
        raise ValueError(f"expected nonempty text in {parent.tag}/{tag}")
    return value


def fixed(number):
    value = format(number, "f")
    if "." in value:
        value = value.rstrip("0").rstrip(".")
    return "0" if value == "-0" else value


def amount(text, tag):
    if len(text) > 32 or not re.fullmatch(r"[+-]?[0-9]+(?:\.[0-9]+)?", text):
        raise ValueError(f"{tag} needs a signed/plain decimal of at most 32 characters")
    return fixed(Decimal(text))


def checked_date(text, tag):
    match = re.fullmatch(r"([0-9]{4})([0-9]{2})([0-9]{2})(?:([0-9]{2})([0-9]{2})([0-9]{2})(?:\.[0-9]{1,3})?(?:\[([+-]?[0-9]{1,2}(?:\.[0-9]+)?)(?::[^\[\]\s]+)?\])?)?", text)
    if not match:
        raise ValueError(f"unsupported {tag} date/time: {text}")
    year, month, day, hour, minute, second, offset = match.groups()
    try:
        date(int(year), int(month), int(day))
        if hour and (int(hour) > 23 or int(minute) > 59 or int(second) > 60):
            raise ValueError("invalid time")
        if offset and abs(Decimal(offset)) > 14:
            raise ValueError("invalid offset")
    except ValueError as exc:
        raise ValueError(f"invalid {tag} date/time: {text}") from exc
    return text


def transaction(node):
    unexpected = set(c.tag for c in node) - REQUIRED - OPTIONAL
    if unexpected:
        raise ValueError(f"unsupported STMTTRN element(s): {', '.join(sorted(unexpected))}")
    fields = {k: leaf(node, k) for k in sorted(REQUIRED | {c.tag for c in node})}
    if fields["TRNTYPE"] not in TYPES:
        raise ValueError("unknown TRNTYPE")
    for field in ("FITID", "CORRECTFITID"):
        if len(fields.get(field, "")) > 255:
            raise ValueError(f"{field} exceeds 255 characters")
    for tag in {"DTPOSTED", "DTUSER", "DTAVAIL"} & fields.keys():
        checked_date(fields[tag], tag)
    fields["TRNAMT"] = amount(fields["TRNAMT"], "TRNAMT")
    if ("CORRECTFITID" in fields) != ("CORRECTACTION" in fields):
        raise ValueError("CORRECTFITID and CORRECTACTION must appear together")
    if fields.get("CORRECTACTION", "REPLACE") not in {"DELETE", "REPLACE"}:
        raise ValueError("unknown CORRECTACTION")
    return fields


def checked_status(parent):
    status = single(parent, "STATUS")
    if leaf(status, "CODE") != "0" or leaf(status, "SEVERITY") != "INFO":
        raise ValueError(f"unsuccessful {parent.tag}/STATUS")


class HeaderBuilder(ET.TreeBuilder):
    def __init__(self):
        super().__init__()
        self.headers = []

    def pi(self, target, data):
        if target == "OFX":
            self.headers.append(data)

    def doctype(self, name, pubid, system):
        raise ValueError("document type declarations are outside the profile")


def read_document(raw):
    header = HeaderBuilder()
    try:
        raw.decode("utf-8-sig")
        root = ET.fromstring(raw, parser=ET.XMLParser(target=header, encoding="utf-8"))
    except (ET.ParseError, UnicodeError) as exc:
        raise ValueError(f"expected UTF-8 OFX XML: {exc}") from exc
    if root.tag != "OFX" or len(header.headers) != 1:
        raise ValueError("expected OFX root and one OFX 2.x processing instruction")
    try:
        attrs = ET.fromstring("<header " + header.headers[0] + "/>").attrib
    except ET.ParseError as exc:
        raise ValueError("invalid OFX processing instruction") from exc
    version = attrs.get("VERSION")
    if attrs.get("OFXHEADER") != "200" or version not in {"201", "220"} or attrs.get("SECURITY") != "NONE":
        raise ValueError("supported headers require OFXHEADER=200, VERSION=201 or 220, SECURITY=NONE")
    if {c.tag for c in root} - {"SIGNONMSGSRSV1", "BANKMSGSRSV1"}:
        raise ValueError("only bank statement responses are supported")
    signon = single(root, "SIGNONMSGSRSV1", required=False)
    if signon is not None:
        checked_status(single(signon, "SONRS"))
    bank = single(root, "BANKMSGSRSV1")
    if not len(bank) or any(c.tag != "STMTTRNRS" for c in bank):
        raise ValueError("expected bank STMTTRNRS responses")
    statements = []
    for index, wrapper in enumerate(bank, 1):
        try:
            checked_status(wrapper)
            stmt = single(wrapper, "STMTRS")
            if set(c.tag for c in stmt) - {"CURDEF", "BANKACCTFROM", "BANKTRANLIST", "LEDGERBAL", "AVAILBAL", "BALLIST", "MKTGINFO"}:
                raise ValueError("unsupported STMTRS child (posted bank statements only)")
            account = single(stmt, "BANKACCTFROM")
            key = Account(leaf(account,"BANKID"), leaf(account,"BRANCHID",False),
                          leaf(account,"ACCTID"), leaf(account,"ACCTTYPE"))
            if key.accttype not in ACCOUNT_TYPES:
                raise ValueError("unsupported ACCTTYPE")
            currency = leaf(stmt, "CURDEF")
            if not re.fullmatch("[A-Z]{3}", currency):
                raise ValueError("CURDEF needs a three-letter currency code")
            balance = single(stmt, "LEDGERBAL")
            meta = {"account": key, "currency": currency, "balance": amount(leaf(balance, "BALAMT"), "BALAMT"),
                    "asof": checked_date(leaf(balance, "DTASOF"), "DTASOF"), "start": None, "end": None}
            trns = single(stmt, "BANKTRANLIST", required=False)
            rows = []
            if trns is not None:
                if any(c.tag not in {"DTSTART", "DTEND", "STMTTRN"} for c in trns):
                    raise ValueError("unsupported BANKTRANLIST child")
                meta.update(start=checked_date(leaf(trns, "DTSTART"), "DTSTART"),
                            end=checked_date(leaf(trns, "DTEND"), "DTEND"))
                for position, trn in enumerate(trns.findall("STMTTRN"), 1):
                    try:
                        rows.append(transaction(trn))
                    except ValueError as exc:
                        raise ValueError(f"STMTTRN #{position}: {exc}") from exc
            statements.append((meta, rows))
        except ValueError as exc:
            raise ValueError(f"statement #{index}: {exc}") from exc
    return version, statements
