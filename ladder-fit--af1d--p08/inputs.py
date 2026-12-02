"""Load validated design and inventory files with exact decimal quantities."""
import csv
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from fractions import Fraction
import json
import re

from circuit import Band, Part


def number(raw, name, *, zero=False):
    if isinstance(raw, bool) or not isinstance(raw, (Decimal, str, int)):
        raise ValueError(f"{name}: expected a decimal number")
    try:
        d = Decimal(raw)
    except InvalidOperation as error:
        raise ValueError(f"{name}: invalid decimal") from error
    if not d.is_finite() or d < 0 or (not zero and not d):
        raise ValueError(f"{name}: expected a {'nonnegative' if zero else 'positive'} finite number")
    if len(d.as_tuple().digits) > 32 or abs(d.as_tuple().exponent) > 80:
        raise ValueError(f"{name}: use at most 32 digits and decimal exponent +/-80")
    return Fraction(d)


def read_band(raw, name, allow_open=False):
    values = raw if isinstance(raw, list) else [raw] * 3
    if len(values) != 3:
        raise ValueError(f"{name}: expected a constant or [minimum, nominal, maximum]")
    values = [None if value is None and allow_open else number(value, name) for value in values]
    if any((a is None or a > b) for a, b in zip(values, values[1:]) if b is not None):
        raise ValueError(f"{name}: expected minimum <= nominal <= maximum (null is open)")
    return Band(*values)


@dataclass(frozen=True)
class Design:
    supply: Band
    load: Band
    target: Fraction
    error: Fraction
    budget_ma: Fraction


def unique_fields(pairs):
    fields = {}
    for key, value in pairs:
        if key in fields:
            raise ValueError(f"design: duplicate key {key}")
        fields[key] = value
    return fields


def read_design(path):
    with open(path, encoding="utf-8-sig") as handle:
        obj = json.load(handle, parse_int=Decimal, parse_float=Decimal,
                        parse_constant=Decimal, object_pairs_hook=unique_fields)
    required = {"vin_v", "load_ohm", "target_v", "max_error_v", "max_source_ma"}
    if not isinstance(obj, dict) or set(obj) != required:
        raise ValueError(f"design: expected fields {', '.join(sorted(required))}")
    return Design(read_band(obj["vin_v"], "vin_v"),
                  read_band(obj["load_ohm"], "load_ohm", allow_open=True),
                  number(obj["target_v"], "target_v"),
                  number(obj["max_error_v"], "max_error_v", zero=True),
                  number(obj["max_source_ma"], "max_source_ma", zero=True))


def read_stock(path):
    stock = {}
    with open(path, encoding="utf-8-sig", newline="") as handle:
        rows = csv.DictReader(handle, strict=True)
        header = rows.fieldnames or []
        base = {"sku", "ohm", "tol_pct", "qty"}
        if len(header) != len(set(header)) or set(header) not in (base, base | {"max_mw"}):
            raise ValueError("inventory: expected columns sku,ohm,tol_pct,qty and optional max_mw")
        for row in rows:
            where = f"inventory row {rows.line_num}"
            if None in row or None in row.values():
                raise ValueError(f"{where}: wrong column count")
            sku = row["sku"].strip()
            if not sku or not sku.isprintable() or sku in stock:
                raise ValueError(f"{where}: empty, non-printable or duplicate sku")
            qty = row["qty"].strip()
            if not re.fullmatch(r"[0-9]+", qty):
                raise ValueError(f"{where}: qty must be a nonnegative integer")
            tol = number(row["tol_pct"], f"{where} tol_pct", zero=True)
            if tol >= 100:
                raise ValueError(f"{where}: tol_pct must be below 100")
            cap = number(row["max_mw"], f"{where} max_mw") if "max_mw" in row else None
            stock[sku] = Part(sku, number(row["ohm"], f"{where} ohm"), tol, int(qty), cap)
    return list(stock.values())
