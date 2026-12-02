#!/usr/bin/env python3
"""Offline, strict-cent reconciliation of a single-currency UBL Invoice."""
import argparse
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

from amounts import cents, number, show

NS = "urn:oasis:names:specification:ubl:schema:xsd:"
INV = "{" + NS + "Invoice-2}Invoice"
CBC = "{" + NS + "CommonBasicComponents-2}"
CAC = "{" + NS + "CommonAggregateComponents-2}"
LIMIT = 8 * 1024 * 1024
PROFILE = "strict-cent-v1"


class InputError(ValueError):
    pass


class PlainXML(ET.TreeBuilder):
    def doctype(self, name, pubid, system):
        raise InputError("DTD declarations are outside the input profile")


@dataclass
class Field:
    path: str
    raw: str
    value: Fraction

    def evidence(self):
        return {"path": self.path, "value": self.raw}


@dataclass
class Term:
    """A signed contribution with source evidence for its direction."""
    field: Field
    sign: int
    role: str
    indicator: dict | None = None

    @property
    def value(self):
        return self.sign * self.field.value

    def evidence(self):
        data = dict(self.field.evidence(), sign=self.sign, role=self.role)
        if self.indicator is not None:
            data["charge_indicator"] = self.indicator
        return data


@dataclass
class Adjustment:
    node: "Node"
    is_charge: bool
    amount: Field
    raw_indicator: str

    def term(self):
        return Term(self.amount, 1 if self.is_charge else -1,
                    "charge" if self.is_charge else "allowance",
                    {"path": self.node.path + "/cbc:ChargeIndicator", "value": self.raw_indicator})


@dataclass
class Node:
    xml: ET.Element
    path: str
    currency: str

    def many(self, name):
        return [Node(child, f"{self.path}/cac:{name}[{i}]", self.currency)
                for i, child in enumerate(self.xml.findall(CAC + name), 1)]

    def one(self, name):
        nodes = self.many(name)
        if len(nodes) != 1:
            raise InputError(f"{self.path}/cac:{name}: expected one, found {len(nodes)}")
        return nodes[0]

    def basic(self, name, optional=False):
        elements = self.xml.findall(CBC + name)
        if not elements and optional:
            return None
        if len(elements) != 1 or len(elements[0]) or not (elements[0].text or "").strip():
            raise InputError(f"{self.path}/cbc:{name}: expected one nonempty text field")
        return elements[0]

    def exclude(self, *, basic=(), aggregate=()):
        for name in basic:
            if self.xml.find(CBC + name) is not None:
                raise InputError(f"{self.path}/cbc:{name}: outside {PROFILE}")
        for name in aggregate:
            if self.xml.find(CAC + name) is not None:
                raise InputError(f"{self.path}/cac:{name}[1]: outside {PROFILE}")

    def text(self, name):
        return self.basic(name).text.strip()

    def numeric(self, name, *, money=False, optional=False, price=False):
        el = self.basic(name, optional=optional)
        if el is None:
            return None
        path = self.path + "/cbc:" + name
        raw = el.text.strip()
        try:
            value = number(raw)
        except ValueError as exc:
            raise InputError(f"{path}: {exc}") from exc
        if money or price:
            if el.get("currencyID") != self.currency:
                raise InputError(f"{path}: expected currencyID={self.currency}")
            if money and cents(value) != value:
                raise InputError(f"{path}: monetary total exceeds cent precision")
        return Field(path, raw, value)

    def amount(self, name, optional=False):
        return self.numeric(name, money=True, optional=optional)


def total(fields):
    return sum((f.value for f in fields), Fraction(0))


def value(field, default=0):
    return field.value if field is not None else Fraction(default)


def category(node):
    code = node.text("ID")
    rate = node.numeric("Percent")
    if node.one("TaxScheme").text("ID").upper() != "VAT":
        raise InputError(f"{node.path}: only VAT is supported")
    if code not in {"S", "Z", "E", "AE"}:
        raise InputError(f"{node.path}: category {code} is outside S/Z/E/AE")
    if (code == "S" and rate.value <= 0) or (code != "S" and rate.value != 0):
        raise InputError(f"{rate.path}: invalid rate for {code}")
    return (code, rate.value), rate


def source(rule):
    if rule.startswith("PEPPOL-"):
        family = "ubl-peppol"
    elif rule.startswith("BR-"):
        family = "ubl-tc434"
    else:
        return "https://docs.peppol.eu/poacc/billing/3.0/bis/#_calculation"
    return f"https://docs.peppol.eu/poacc/billing/3.0/rules/{family}/{rule}/"


class Audit:
    def __init__(self, root):
        self.root = root
        self.checks = []
        self.notes = []

    def check(self, rule, field, expected, formula, fields, *, slack_target=None):
        row = {
            "rule": rule, "source": source(rule), "path": field.path,
            "declared": field.raw, "expected": show(expected),
            "delta": show(field.value - expected), "pass": field.value == expected,
            "formula": formula, "inputs": [f.evidence() for f in fields if f is not None],
        }
        if slack_target is not None:
            gap = abs(field.value - slack_target)
            row["reference_comparison"] = {
                "rule": rule, "unrounded_target": show(slack_target), "absolute_gap": show(gap),
                "inclusive_tolerance": "0.02", "within_tolerance": gap <= Fraction(2, 100),
            }
        self.checks.append(row)

    def price(self, price):
        net = price.numeric("PriceAmount", price=True)
        discounts = price.many("AllowanceCharge")
        if len(discounts) > 1:
            raise InputError(f"{price.path}/cac:AllowanceCharge: at most one item price discount is supported")
        if discounts:
            discount = discounts[0]
            discount.exclude(basic=("MultiplierFactorNumeric",), aggregate=("TaxTotal", "TaxCategory"))
            flag = discount.text("ChargeIndicator")
            if flag not in {"false", "0"}:
                raise InputError(f"{discount.path}/cbc:ChargeIndicator: only price discounts are supported")
            amount = discount.numeric("Amount", price=True)
            gross = discount.numeric("BaseAmount", optional=True, price=True)
            if gross is not None:
                deduction = Term(amount, -1, "price-discount",
                                 {"path": discount.path + "/cbc:ChargeIndicator", "value": flag})
                self.check("PEPPOL-EN16931-R046", net, gross.value - amount.value,
                           "gross unit price − unit price discount", [gross, deduction])
            else:
                self.notes.append({"path": discount.path + "/cbc:BaseAmount",
                                   "message": "Gross unit price absent. Line arithmetic uses the declared net unit price."})
        return net

    def adjustments(self, node):
        result = []
        for ac in node.many("AllowanceCharge"):
            ac.exclude(aggregate=("TaxTotal", "WithholdingTaxTotal"))
            flag = ac.text("ChargeIndicator")
            if flag not in {"true", "false", "1", "0"}:
                raise InputError(f"{ac.path}/cbc:ChargeIndicator: expected XML boolean")
            amount = ac.amount("Amount")
            base = ac.amount("BaseAmount", optional=True)
            rate = ac.numeric("MultiplierFactorNumeric", optional=True)
            if (base is None) != (rate is None):
                raise InputError(f"{ac.path}: BaseAmount and MultiplierFactorNumeric must occur together")
            if rate is not None:
                raw = base.value * rate.value / 100
                self.check("PEPPOL-EN16931-R040", amount, cents(raw),
                           "round2(base × percentage / 100)", [base, rate], slack_target=raw)
            result.append(Adjustment(ac, flag in {"true", "1"}, amount, flag))
        return result

    def run(self):
        root = self.root
        root.exclude(basic=("TaxCurrencyCode", "PaymentAlternativeCurrencyCode"),
                     aggregate=("WithholdingTaxTotal",))
        lines = root.many("InvoiceLine")
        if not lines:
            raise InputError("Invoice/cac:InvoiceLine: at least one invoice line is required")
        groups = defaultdict(list)
        extensions = []
        for line in lines:
            line.exclude(aggregate=("TaxTotal", "WithholdingTaxTotal", "SubInvoiceLine"))
            quantity = line.numeric("InvoicedQuantity")
            price = line.one("Price")
            unit = self.price(price)
            base = price.numeric("BaseQuantity", optional=True)
            if base is not None:
                if base.value <= 0:
                    raise InputError(f"{base.path}: base quantity must be positive")
                if price.basic("BaseQuantity").get("unitCode") != line.basic("InvoicedQuantity").get("unitCode"):
                    raise InputError(f"{base.path}: quantity units differ")
            net = line.amount("LineExtensionAmount")
            adjustments = self.adjustments(line)
            terms = [a.term() for a in adjustments]
            raw = quantity.value * unit.value / value(base, 1)
            expected = cents(raw) + total(terms)
            self.check("PEPPOL-EN16931-R120", net, expected,
                       "round2(quantity × price / base quantity [default 1]) + charges − allowances",
                       [quantity, unit, base, *terms], slack_target=raw + total(terms))
            key, _ = category(line.one("Item").one("ClassifiedTaxCategory"))
            groups[key].append(Term(net, 1, "line-net"))
            extensions.append(net)

        adjustments = self.adjustments(root)
        for adjustment in adjustments:
            key, _ = category(adjustment.node.one("TaxCategory"))
            groups[key].append(adjustment.term())

        tax_total = root.one("TaxTotal")
        tax_total.exclude(basic=("RoundingAmount", "TaxIncludedIndicator", "CalculationSequenceNumeric"))
        sub_amounts = []
        seen = set()
        for sub in tax_total.many("TaxSubtotal"):
            sub.exclude(basic=("CalculationSequenceNumeric", "TransactionCurrencyTaxAmount", "PerUnitAmount",
                               "BaseUnitMeasure", "TierRange", "TierRatePercent"))
            key, rate = category(sub.one("TaxCategory"))
            if key in seen or key not in groups:
                raise InputError(f"{sub.path}: repeated or unused VAT breakdown {key[0]} {show(key[1])}%")
            seen.add(key)
            base, tax = sub.amount("TaxableAmount"), sub.amount("TaxAmount")
            terms = groups[key]
            rule = "BR-" + key[0] + "-08"
            self.check(rule, base, total(terms),
                       f"{key[0]} {show(key[1])}%: line amounts + document charges − document allowances",
                       terms)
            self.check("BR-CO-17", tax, cents(base.value * rate.value / 100),
                       "round2(taxable amount × VAT rate / 100)", [base, rate])
            sub_amounts.append(tax)
        if set(groups) != seen:
            missing = ", ".join(f"{c} {show(r)}%" for c, r in sorted(set(groups) - seen))
            raise InputError(f"{tax_total.path}: missing VAT breakdown for {missing}")
        vat = tax_total.amount("TaxAmount")
        self.check("BR-CO-14", vat, total(sub_amounts), "sum of VAT breakdown tax amounts", sub_amounts)
        mt = root.one("LegalMonetaryTotal")
        mt.exclude(basic=("WithholdingTaxTotalAmount", "PayableAlternativeAmount"))
        line_total = mt.amount("LineExtensionAmount")
        self.check("BR-CO-10", line_total, total(extensions), "sum of declared line amounts", extensions)
        ac_totals = []
        for flag, tag, rule in [(False, "AllowanceTotalAmount", "BR-CO-11"), (True, "ChargeTotalAmount", "BR-CO-12")]:
            fields = [a.amount for a in adjustments if flag == a.is_charge]
            declared = mt.amount(tag, optional=not fields)
            if declared is not None:
                self.check(rule, declared, total(fields), f"sum of document {tag}", fields)
            ac_totals.append(declared)
        allowance, charge = ac_totals
        exclusive, inclusive = mt.amount("TaxExclusiveAmount"), mt.amount("TaxInclusiveAmount")
        self.check("BR-CO-13", exclusive, line_total.value - value(allowance) + value(charge),
                   "line total − allowances + charges", [line_total, allowance, charge])
        self.check("BR-CO-15", inclusive, exclusive.value + vat.value,
                   "tax exclusive total + VAT total", [exclusive, vat])
        paid, rounding = mt.amount("PrepaidAmount", True), mt.amount("PayableRoundingAmount", True)
        payable = mt.amount("PayableAmount")
        self.check("BR-CO-16", payable, inclusive.value - value(paid) + value(rounding),
                   "tax inclusive total − prepaid + payable rounding", [inclusive, paid, rounding])
        return {"profile": PROFILE, "invoice": root.text("ID"), "currency": root.currency,
                "status": "pass" if all(c["pass"] for c in self.checks) else "mismatch",
                "checks": self.checks, "notes": self.notes}


def audit(data):
    if len(data) > LIMIT:
        raise InputError("input exceeds 8 MiB")
    element = ET.fromstring(data, parser=ET.XMLParser(target=PlainXML()))
    if element.tag != INV:
        raise InputError("expected UBL Invoice-2 document root")
    root = Node(element, "/Invoice", "")
    root.currency = root.text("DocumentCurrencyCode")
    if not re.fullmatch("[A-Z]{3}", root.currency):
        raise InputError("DocumentCurrencyCode must contain three uppercase letters")
    return Audit(root).run()


def render(report):
    yield f"{report['status'].upper()}  {report['invoice']}  {report['currency']}  [{PROFILE}]"
    for c in report["checks"]:
        mark = "OK" if c["pass"] else "DIFF"
        yield f"{mark:4} {c['rule']}  {c['path']}  declared {c['declared']}  expected {c['expected']}  delta {c['delta']}"
        yield "     " + c["formula"]
        if "reference_comparison" in c:
            other = c["reference_comparison"]
            verdict = "within" if other["within_tolerance"] else "outside"
            yield f"     Reference {verdict} ±0.02; unrounded target {other['unrounded_target']}, absolute gap {other['absolute_gap']}"
        for entry in c["inputs"]:
            detail = ""
            if "sign" in entry:
                detail = f"  × {entry['sign']:+d}  ({entry['role']})"
            yield f"     {entry['path']} = {entry['value']}{detail}"
            if "charge_indicator" in entry:
                flag = entry["charge_indicator"]
                yield f"       {flag['path']} = {flag['value']}"
    for note in report["notes"]:
        yield f"NOTE {note['path']}  {note['message']}"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("invoice", help="UBL XML file, or - for stdin")
    parser.add_argument("--json", action="store_true", help="machine-readable audit with original operand fields")
    args = parser.parse_args(argv)
    try:
        if args.invoice == "-":
            data = sys.stdin.buffer.read(LIMIT + 1)
        else:
            with Path(args.invoice).open("rb") as f:
                data = f.read(LIMIT + 1)
        report = audit(data)
    except (OSError, InputError, ET.ParseError, LookupError) as exc:
        if args.json:
            print(json.dumps({"status": "input-error", "profile": PROFILE, "message": str(exc)}))
        else:
            print("INPUT ERROR " + str(exc), file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, ensure_ascii=False) if args.json else "\n".join(render(report)))
    return int(report["status"] != "pass")


if __name__ == "__main__":
    sys.exit(main())
